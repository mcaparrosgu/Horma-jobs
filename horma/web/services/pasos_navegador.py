"""Lo que la API le da y le recoge al contenedor `navegador-envio` (spec 011, RF-11.35d). El paso vive en la
fila del envío (D-004); aquí solo cambia de estado, una vez en cada sentido."""
import base64

from sqlalchemy import Engine

from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import envios as repo
from horma.web.services import aplicar


def reclamar(engine: Engine) -> dict | None:
    """El primer paso pedido, para quien llega primero. None: no hay nada que hacer."""
    with sesion_sistema(engine) as s:
        pedidos = repo.pasos_en_curso(s)
    for pedido in pedidos:
        with sesion_de(engine, pedido["usuaria_id"]) as s:
            envio = repo.envio(s, pedido["id"])   # fila bloqueada: dos peticiones no se lo llevan a la vez
            paso = envio and envio["paso"]
            if not paso or paso["estado"] != "pedido":
                continue
            repo.fijar_paso(s, envio["id"], {**paso, "estado": "reclamado"})
            trabajo = {"envio": envio["id"], "id": paso["id"], "tipo": paso["tipo"], "url": paso["url"]}
            if paso["tipo"] == "enviar":
                respuestas, ficheros = aplicar.para_enviar(s, envio)
                trabajo["respuestas"] = [{"campo": r.campo, "valor": r.valor} for r in respuestas]
                trabajo["ficheros"] = {k: base64.b64encode(v).decode() for k, v in ficheros.items()}
            return trabajo
    return None


def _buscar(s, envio_id: int, paso_id: str) -> dict | None:
    envio = repo.envio(s, envio_id)
    paso = envio and envio["paso"]
    return paso if paso and paso["id"] == paso_id else None


def _duena(engine: Engine, envio_id: int) -> int | None:
    with sesion_sistema(engine) as s:
        return repo.duena_del_paso(s, envio_id)


def cambiar(engine: Engine, envio_id: int, paso_id: str, desde: str, a: str,
            resultado: dict | None = None) -> bool:
    """False si el paso ya no está donde se esperaba (anulado, repetido o de otro intento)."""
    if (usuaria_id := _duena(engine, envio_id)) is None:
        return False
    with sesion_de(engine, usuaria_id) as s:
        paso = _buscar(s, envio_id, paso_id)
        if paso is None or paso["estado"] not in desde.split("|"):
            return False
        repo.fijar_paso(s, envio_id, {**paso, "estado": a,
                                      **({"resultado": resultado} if resultado is not None else {})})
    return True


def estado(engine: Engine, envio_id: int, paso_id: str) -> str:
    if (usuaria_id := _duena(engine, envio_id)) is None:
        return "anulado"
    with sesion_de(engine, usuaria_id) as s:
        paso = _buscar(s, envio_id, paso_id)
    return paso["estado"] if paso else "anulado"
