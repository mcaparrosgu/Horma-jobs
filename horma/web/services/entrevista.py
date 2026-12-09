"""Respuestas de la entrevista (spec 016, RF-16.13 a 16.19). Lo delicado se quita antes de guardar (RF-15.5)
y las líneas quitadas se devuelven para enseñárselas, no se guardan. Sin modelo."""
from sqlalchemy import Engine

from horma.tools.datos_delicados import filtrar
from horma.tools.normalizar import normalizar_pregunta
from horma.web.db import sesion_de
from horma.web.repositories import entrevista as repo
from horma.web.repositories import perfiles

MAXIMO = 5000   # caracteres por respuesta (RF-16.13)


def estado(engine: Engine, usuaria_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        return {"entrevista": repo.ultima_entrevista(s), "respuestas": repo.respuestas(s)}


def _limpiar(texto: str) -> tuple[str, list[str]]:
    return filtrar(texto.strip())


def guardar(engine: Engine, usuaria_id: int, *, origen: str, clave: str | None, catalogo: int | None,
            pregunta: str, respuesta: str, prefiere_no: bool, hueco: dict | None) -> dict:
    texto, quitadas = ("", []) if prefiere_no else _limpiar(respuesta)
    with sesion_de(engine, usuaria_id) as s:
        fila = repo.guardar_respuesta(s, usuaria_id, origen=origen, clave=clave, catalogo=catalogo,
                                      pregunta=pregunta, normalizada=normalizar_pregunta(pregunta),
                                      respuesta=texto, prefiere_no=prefiere_no)
        if hueco:   # responder el hueco o no contarlo lo quita de «Por resolver» (RF-16.18)
            perfiles.marcar_visto(s, usuaria_id, hueco["clave"], hueco["huella"])
    return {**fila, "lineas_quitadas": quitadas}


def editar(engine: Engine, usuaria_id: int, respuesta_id: int, respuesta: str) -> dict | None:
    texto, quitadas = _limpiar(respuesta)
    with sesion_de(engine, usuaria_id) as s:
        fila = repo.editar_respuesta(s, respuesta_id, texto)
    return {**fila, "lineas_quitadas": quitadas} if fila else None


def borrar(engine: Engine, usuaria_id: int, respuesta_id: int) -> bool:
    with sesion_de(engine, usuaria_id) as s:
        return repo.borrar_respuesta(s, respuesta_id)
