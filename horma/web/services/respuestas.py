"""Seguir las respuestas (spec 011, bloque G2: RF-11.19b, 11.19c y 11.20). Apagado de fábrica
(`HORMA_LEER_RESPUESTAS`): la política de privacidad vigente dice que ningún modelo lee esos correos."""
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine

from horma.config import ajustes
from horma.flows import clasificar_respuesta
from horma.llm.proveedor import Proveedor
from horma.schemas.envio import transicion_envio
from horma.tools.respuesta_correo import efecto
from horma.web import correo_usuaria
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import candidaturas as repo_candidaturas
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import correo as repo
from horma.web.repositories import envios as repo_envios
from horma.web.services import presupuesto

log = logging.getLogger("horma.correo")
MAX_TEXTO = 20_000  # caracteres del correo que llegan al modelo
ESPERA_CONFIRMACION = timedelta(hours=24)
DESHECHO = "Deshecho: la respuesta de la empresa"


class NoExiste(Exception):
    """Ese correo no es suyo."""


class NoPideInformacion(Exception):
    """El correo no pide información, o se deshizo."""


class NoSeDeshace(Exception):
    """No movió nada, ya está deshecho o ella lo cambió después."""


def encolar(s, usuaria_id: int, correo_id: int) -> None:
    """Sin margen hoy, el correo queda sin etiqueta: su copia ya le ha llegado."""
    a = ajustes()
    if not a.horma_leer_respuestas:
        return
    try:
        presupuesto.encolar(s, usuaria_id, "etiquetar_correo", correo_id, a.tope_coste_etiqueta,
                            a.tope_reintentos_tarea)
    except presupuesto.SinPresupuesto:
        pass


def cargar(s, correo_id: int) -> dict:
    f = repo.entrante(s, correo_id)
    if f is None or f["etiqueta"] or not f["cuerpo"] or not ajustes().horma_leer_respuestas:
        return {"omitir": True}
    return {"omitir": False, "correo_id": correo_id, "estado_actual": f["candidatura_estado"],
            "texto": f"{f['asunto'] or ''}\n\n{f['cuerpo']}"[:MAX_TEXTO]}


def clasificar(estado: dict, proveedor: Proveedor | None) -> dict:
    """RF-11.19c: el correo se clasifica y nada más; no se abren sus enlaces ni sus adjuntos."""
    if estado["omitir"]:
        return estado
    r = clasificar_respuesta.crear(proveedor=proveedor).run(
        {"texto": estado["texto"], "estado_actual": estado["estado_actual"]})
    return {**estado, "etiqueta": r["etiqueta"], "con_ordenes": bool(r["instrucciones_embebidas"])}


def aplicar(s, usuaria_id: int, estado: dict) -> None:
    if estado["omitir"]:
        return
    f = repo.entrante(s, estado["correo_id"])
    if f is None or f["etiqueta"]:
        return
    e = efecto(estado["etiqueta"], con_ordenes=estado["con_ordenes"], modo=f["modo"],
               envio_estado=f["envio_estado"], candidatura_estado=f["candidatura_estado"])
    antes, cambio = f["candidatura_estado"], {}
    if e.envio_a:
        transicion_envio(f["envio_estado"], e.envio_a)
        repo_envios.actualizar(s, f["envio_id"], estado=e.envio_a, motivo=None)
        cambio["envio"] = f["envio_estado"]
    if e.candidatura_a:
        repo_candidaturas.cambiar_estado(s, f["candidatura_id"], e.candidatura_a, e.motivo_cierre)
        repo_candidaturas.registrar_evento(s, usuaria_id, f["candidatura_id"], de=antes, a=e.candidatura_a,
                                           motivo=e.motivo_cierre, origen="correo")
        cambio["candidatura"] = {"de": antes, "a": e.candidatura_a, "motivo_cierre": f["motivo_cierre"]}
    if e.nota:
        ahora = e.candidatura_a or antes
        repo_candidaturas.registrar_evento(s, usuaria_id, f["candidatura_id"], tipo="nota", origen="correo",
                                           de=ahora, a=ahora, motivo=e.nota)
    repo.etiquetar(s, estado["correo_id"], e.etiqueta, cambio)


def deshacer(engine: Engine, usuaria_id: int, correo_id: int) -> None:
    with sesion_de(engine, usuaria_id) as s:
        f = repo.entrante(s, correo_id)
        if f is None:
            raise NoExiste
        if f["deshecho_en"] or f["etiqueta"] in (None, "otro"):
            raise NoSeDeshace
        cambio, estado = f["cambio"] or {}, f["candidatura_estado"]
        if antes := cambio.get("candidatura"):
            if estado != antes["a"]:  # ella ya la movió: no se pisa
                raise NoSeDeshace
            repo_candidaturas.cambiar_estado(s, f["candidatura_id"], antes["de"], antes["motivo_cierre"])
            repo_candidaturas.registrar_evento(s, usuaria_id, f["candidatura_id"], de=estado, a=antes["de"],
                                               motivo=DESHECHO)
        else:
            repo_candidaturas.registrar_evento(s, usuaria_id, f["candidatura_id"], tipo="nota", de=estado,
                                               a=estado, motivo=DESHECHO)
        if cambio.get("envio") and f["envio_estado"] == "enviada":
            repo_envios.actualizar(s, f["envio_id"], estado=cambio["envio"])
        repo.deshacer(s, correo_id, datetime.now(UTC))


def contestada(engine: Engine, usuaria_id: int, correo_id: int) -> None:
    """D-443: ya ha contestado; el aviso sale de «Te toca» y la etiqueta se queda."""
    with sesion_de(engine, usuaria_id) as s:
        f = repo.entrante(s, correo_id)
        if f is None:
            raise NoExiste
        if f["deshecho_en"] or f["etiqueta"] != "piden_informacion":
            raise NoPideInformacion
        repo.contestado(s, correo_id, datetime.now(UTC))


def texto_sin_confirmar(envio: dict) -> tuple[str, str]:
    donde = f"{envio['titulo'] or 'Oferta sin título'} · {envio['empresa'] or 'Empresa sin indicar'}"
    lineas = [f"Hace más de 24 horas que Horma envió tu candidatura ({donde}) y la empresa no lo confirma.",
              "", f"Compruébalo aquí: {envio['url']}" if envio["url"] else "Compruébalo con la empresa."]
    if envio["modo"] != "real":
        lineas.append("Modo de prueba: no se envía nada a ninguna empresa.")
    return "Comprueba si tu candidatura ha llegado", "\n".join(lineas)


def avisar_sin_confirmar(engine: Engine, ahora: datetime | None = None) -> int:
    """RF-11.20: una vez por envío. Sin leer los correos no se avisa: saltaría siempre (D-355)."""
    if not ajustes().horma_leer_respuestas:
        return 0
    ahora, hechos = ahora or datetime.now(UTC), 0
    with sesion_sistema(engine) as s:
        filas = repo.sin_confirmar(s, ahora - ESPERA_CONFIRMACION)
    for f in filas:
        with sesion_de(engine, f["usuaria_id"]) as s:
            envio = repo.marcar_avisado(s, f["id"], ahora)
            destino = repo_contacto.ver(s).correo
        if envio and destino:
            try:
                correo_usuaria.enviar(destino, *texto_sin_confirmar(envio))
                hechos += 1
            except Exception as e:  # noqa: BLE001 - uno que falla no para a los demás
                log.error("aviso de 24 h no enviado (%s)", type(e).__name__)
    return hechos
