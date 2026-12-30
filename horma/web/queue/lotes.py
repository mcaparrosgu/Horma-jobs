"""Tarea del worker: el analizador de la ingesta por lotes, dentro del tope diario (RF-14.17, 14.18)."""
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from horma.agents.analizador_oferta.agent import AnalizadorOferta
from horma.agents.analizador_oferta.schemas import TextoOferta
from horma.agents.matcher.schemas import MAX_OFERTAS
from horma.config import ajustes
from horma.flows import procesar_oferta, recomendar
from horma.llm import contexto, lotes, metricas
from horma.llm.proveedor import Proveedor
from horma.logs import motivo_seguro
from horma.tools import dominio
from horma.web import alertas
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import lotes as repo
from horma.web.repositories import matches as repo_matches
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import perfiles as repo_perfiles
from horma.web.repositories import tareas as repo_tareas
from horma.web.services import contacto as servicio_contacto

log = logging.getLogger("horma.worker")
MAXIMO_POR_LOTE = 1000
HORAS_PARA_VOLVER = 24
HORAS_PARA_AVISAR = 24   # un lote que lleva tanto sin poder borrarse avisa (RF-17.45)
HORAS_DEL_BARRIDO = 1    # el barrido no toca lo que lleva menos de esto: puede estar enviándose
ALERTA_SIN_BORRAR = "ingesta_lote_sin_borrar"


def peticiones(engine: Engine, limite: int = MAXIMO_POR_LOTE) -> list[dict]:
    """Las peticiones de las ofertas del catálogo que esperan análisis, las más nuevas primero."""
    with sesion_sistema(engine) as s:
        filas = repo.pendientes(s, limite)
    return [lotes.peticion(AnalizadorOferta, TextoOferta(texto=f["texto"], fuente=f["fuente"], url=f["url"]),
                           str(f["id"])) for f in filas]


def _analizar(engine: Engine, oferta_id: int, respuesta, normal: Proveedor, resolver) -> bool:
    with sesion_sistema(engine) as s:
        entrada = repo_ofertas.para_procesar(s, oferta_id)
    estado, motivo = None, None
    with metricas.capturar() as llamadas:
        try:
            flujo = procesar_oferta.crear(proveedor=lotes.YaRespondida(respuesta, normal), resolver=resolver)
            estado = flujo.run(entrada)
        except Exception as e:  # noqa: BLE001
            motivo = motivo_seguro(e)
    with sesion_sistema(engine) as s:  # ya se pagó: las llamadas se registran pase lo que pase después
        repo_tareas.registrar_llamadas(s, None, llamadas)
    if not motivo:
        try:
            with sesion_sistema(engine) as s:
                repo_ofertas.guardar(s, oferta_id, procesar_oferta.Oferta.model_validate(estado["oferta"]),
                                     [tuple(o) for o in estado["origenes"]])
        except Exception as e:  # noqa: BLE001 - una oferta que no se guarda no bloquea su lote
            motivo = motivo_seguro(e)
            log.warning("oferta %s no guardada: %s", oferta_id, motivo)
    if motivo:
        with sesion_sistema(engine) as s:
            repo_ofertas.marcar_error(s, oferta_id, motivo)
    return not motivo


def avanzar(engine: Engine, cliente: lotes.ClienteLotes, *, proveedor: Proveedor | None = None,
            resolver=dominio.resuelve) -> dict:
    """Guarda lo que ha vuelto, devuelve a la cola lo que no vuelve y manda lo que cabe hoy. Un lote de más de
    24 horas se recoge igual: solo vuelve a la cola si aún no tiene respuestas."""
    cuenta = {"devueltas": 0, "analizadas": 0, "enviadas": 0}
    with sesion_sistema(engine) as s:
        viejos = repo.lotes_viejos(s, HORAS_PARA_VOLVER)
        en_camino = repo.en_camino(s)
    for lote_id, ids in en_camino.items():
        if (respuestas := cliente.recoger(lote_id)) is None:
            if lote_id in viejos:
                with sesion_sistema(engine) as s:
                    cuenta["devueltas"] += repo.devolver_lote(s, lote_id)
                    repo.anotar_por_borrar(s, lote_id, cancelar=True)   # sigue en marcha: se cancela
            continue
        for oferta_id in ids:
            if (r := respuestas.get(str(oferta_id))) is None:
                with sesion_sistema(engine) as s:
                    repo.devolver(s, oferta_id)
                cuenta["devueltas"] += 1
                continue
            normal = proveedor or _normal()
            cuenta["analizadas"] += _analizar(engine, oferta_id, r, normal, resolver)
        with sesion_sistema(engine) as s:   # todo guardado; si algo falló antes, no se anota (RF-17.45)
            repo.anotar_por_borrar(s, lote_id)

    with sesion_sistema(engine) as s:
        libre = repo_ingesta.ajuste(s, "tope_ingesta_usd") - repo.gasto_de_hoy(s)
        ocupado = repo.cuantas_en_camino(s)
    nuevas = peticiones(engine)
    if nuevas:
        libre -= ocupado * lotes.estimar(nuevas[0])  # lo que está en camino aún no se ha registrado
    caben: list[dict] = []
    for p in nuevas:
        libre -= lotes.estimar(p)
        if libre < 0:
            break
        caben.append(p)
    if caben:
        lote_id = cliente.enviar(caben)
        with sesion_sistema(engine) as s:
            repo.marcar_enviadas(s, [int(p["id"]) for p in caben], lote_id)
        cuenta["enviadas"] = len(caben)
        log.info("lote %s con %s ofertas", lote_id, len(caben))
    return cuenta


def _recoger_peticion(engine: Engine, usuaria: int, tarea_id: int, lote: dict, orden: int, respuesta,
                      normal: Proveedor) -> int:
    """Guarda las notas de una petición que ha vuelto, con las mismas comprobaciones que en vivo (RF-17.42):
    con el perfil con el que se mandó, sin pisar una nota que ya exista. Devuelve cuántas guardó."""
    with sesion_de(engine, usuaria) as s:
        fila = repo_perfiles.por_version(s, lote["version"])
        if fila is None:
            return 0
        ya = set(repo_matches.puntuadas(s, lote["huella"])) | set(s.execute(text(
            "select oferta_id from matches where perfil_version = :v"), {"v": lote["version"]}).scalars())
        ids = [i for i in lote["ofertas"][orden] if i not in ya]
        ofertas = repo_ofertas.completas(s, ids)
        prefs = repo_perfiles.preferencias(s).model_copy(
            update={"rango_min": 40, "rango_max": 100, "orden": "compatibles"})
        perfil = repo_perfiles.perfil_modelo(fila)
        de_la_usuaria = servicio_contacto.para_el_modelo(s)
    candidatas = [{"oferta_id": i, "oferta": ofertas[i].model_dump(mode="json")} for i in ids if i in ofertas]
    if not candidatas:
        return 0
    estado = {"perfil": perfil.model_dump(mode="json"), "preferencias": prefs.model_dump(mode="json"),
              "candidatas": candidatas, "ya_puntuadas": []}
    with metricas.capturar() as llamadas, contexto.de_usuaria(de_la_usuaria):
        flujo = recomendar.crear(proveedor=lotes.YaRespondida(respuesta, normal), primera=MAX_OFERTAS)
        notas = flujo.run(estado)["recomendaciones"]
    with sesion_de(engine, usuaria) as s:   # ya se pagó: las llamadas se registran aunque no haya notas
        repo_matches.guardar(s, usuaria, lote["version"], notas, lote["huella"])
        repo_tareas.registrar_llamadas(s, tarea_id, llamadas)
        repo_tareas.sumar_coste(s, tarea_id, float(sum(ll.coste for ll in llamadas)))
        if notas:
            repo_tareas.marcar_primeras_notas(s, tarea_id)
    return len(notas)


def recoger_de_usuarias(engine: Engine, cliente: lotes.ClienteLotes, *,
                        proveedor: Proveedor | None = None) -> dict:
    """Recoge los lotes de puntuar de las usuarias (RF-17.42, 17.44 y 17.46): lo que vuelve se guarda y la
    tarea pasa a «hecha» con lo real; lo que no vuelve en 24 h queda «sin puntuar», sin aviso, y se cancela;
    si la cuenta se cerró mientras, no se guarda nada. Cada lote queda anotado para borrarse."""
    cuenta = {"guardadas": 0, "sin_nota": 0, "caducadas": 0, "cerradas": 0}
    with sesion_sistema(engine) as s:
        tareas = repo_tareas.en_lote(s)
    for t in tareas:
        lote = t["lote"]
        try:
            if (respuestas := cliente.recoger(lote["id"])) is None:
                if t["horas"] >= HORAS_PARA_VOLVER:
                    with sesion_de(engine, t["usuaria_id"]) as s:   # la RLS de la tarea es de la usuaria
                        repo_tareas.cerrar_lote(s, t["id"], "hecha")
                    with sesion_sistema(engine) as s:
                        repo.anotar_por_borrar(s, lote["id"], cancelar=True)   # sigue en marcha: se cancela
                    cuenta["caducadas"] += 1
                continue
            with sesion_sistema(engine) as s:
                cerrada = s.execute(text("select cuenta_cerrada(:u)"), {"u": t["usuaria_id"]}).scalar_one()
            if cerrada:   # RF-17.46: con la baja pedida no se guarda nada suyo
                with sesion_de(engine, t["usuaria_id"]) as s:
                    repo_tareas.cerrar_lote(s, t["id"], "error", "cuenta cerrada")
                with sesion_sistema(engine) as s:
                    repo.anotar_por_borrar(s, lote["id"])
                cuenta["cerradas"] += 1
                continue
            normal = proveedor or _normal()
            for orden, ids in enumerate(lote["ofertas"]):
                if (r := respuestas.get(str(orden))) is None:   # vuelve sin nota: queda «sin puntuar»
                    cuenta["sin_nota"] += len(ids)
                    continue
                guardadas = _recoger_peticion(engine, t["usuaria_id"], t["id"], lote, orden, r, normal)
                cuenta["guardadas"] += guardadas
                cuenta["sin_nota"] += len(ids) - guardadas
            with sesion_de(engine, t["usuaria_id"]) as s:   # todo guardado; si algo falló antes, no se cierra
                repo_tareas.cerrar_lote(s, t["id"], "hecha")
            with sesion_sistema(engine) as s:
                repo.anotar_por_borrar(s, lote["id"])
        except Exception as e:  # noqa: BLE001 - un lote que falla no frena a los demás; se repite en la vuelta siguiente
            log.warning("lote de puntuar sin recoger: %s", motivo_seguro(e))
    return cuenta


def borrar_pendientes(engine: Engine, cliente: lotes.ClienteLotes) -> dict:
    """Cancela y borra de Anthropic los lotes anotados (RF-17.45). Lo que no se puede, se repite en la vuelta
    siguiente; si lleva 24 h, avisa por los canales de las alertas, sin identificadores."""
    cuenta = {"borrados": 0, "pendientes": 0}
    atrasados = 0
    with sesion_sistema(engine) as s:
        anotados = repo.por_borrar(s)
    for lote_id, cancelar, horas in anotados:
        try:
            if cancelar:
                cliente.cancelar(lote_id)
            hecho = cliente.borrar(lote_id)
        except Exception as e:  # noqa: BLE001 - un lote que falla no frena a los demás
            log.warning("lote por borrar: %s", motivo_seguro(e))
            hecho = False
        if hecho:
            with sesion_sistema(engine) as s:
                repo.quitar_por_borrar(s, lote_id)
            cuenta["borrados"] += 1
        else:
            cuenta["pendientes"] += 1
            atrasados += horas >= HORAS_PARA_AVISAR
    if atrasados:
        with sesion_sistema(engine) as s:
            alertas.avisar_ingesta(s, ALERTA_SIN_BORRAR, "lotes", atrasados, HORAS_PARA_AVISAR)
    return cuenta


def barrido(engine: Engine, cliente: lotes.ClienteLotes, ahora: datetime | None = None) -> int:
    """Una vez al día: los lotes del espacio de Anthropic que Horma no tiene anotados y llevan más de una
    hora, se anotan para cancelarlos y borrarlos (RF-17.45). Cuenta cuántos."""
    ahora = ahora or datetime.now(UTC)
    with sesion_sistema(engine) as s:
        conocidos = repo.conocidos(s)
    ajenos = [i for i, creado in cliente.listar()
              if i not in conocidos and creado <= ahora - timedelta(hours=HORAS_DEL_BARRIDO)]
    for lote_id in ajenos:
        with sesion_sistema(engine) as s:
            repo.anotar_por_borrar(s, lote_id, cancelar=True)
    return len(ajenos)


def _normal() -> Proveedor:
    from horma.llm.gateway import _proveedor_por_defecto

    return _proveedor_por_defecto()


def cliente_por_defecto() -> lotes.ClienteLotes | None:
    clave = ajustes().anthropic_api_key
    if not clave:
        return None
    from horma.llm.anthropic_proveedor import LotesAnthropic

    return LotesAnthropic(clave)
