"""Vigilancia de los portales de envío (spec 011, RF-11.23 y 11.23b): cada día, antes de la tanda, el
formulario tiene la forma que su adaptador espera; si no, o con dos envíos fallidos seguidos, el portal se
pausa solo y sus envíos pasan a «Envíala tú». Hay dos: el de mentira y la copia de Teamtailor (RF-11.41)."""
import logging
from datetime import UTC, datetime

from sqlalchemy import Engine

from horma.config import ajustes
from horma.schemas.envio import COPIAS
from horma.tools.resolver_destino import resolver_destino
from horma.web import alertas
from horma.web.canales.base import FalloDeRed
from horma.web.canales.guardia import PORTAL
from horma.web.canales.mentira import CanalDeMentira
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import envios as repo

log = logging.getLogger("horma.envios")
MENTIRA = "mentira"
TEAMTAILOR = "teamtailor"
FALLOS_PARA_PAUSAR = 2
EN_PAUSA = "El portal ha cambiado o no responde: este envío lo haces tú."
# Lo que el adaptador de cada portal da por hecho: sin esto no sabe rellenarlo.
FORMA = {MENTIRA: {"nombre": "texto", "correo": "correo", "cv": "archivo"},
         TEAMTAILOR: {"candidate[first_name]": "texto", "candidate[last_name]": "texto",
                      "candidate[email]": "correo", "candidate_resume_remote_url": "archivo"}}
VIGILADOS = (MENTIRA, TEAMTAILOR)   # los que la vigilancia comprueba cada día (RF-11.23)


def portal_de(url: str | None, conector: str | None = None) -> str:
    """El portal de una oferta (RF-11.41 y 11.41b): Teamtailor por su dirección o porque la ingesta la leyó
    de esa fuente, aunque use el dominio de la empresa; las demás, el portal de mentira. Sin red."""
    if conector == TEAMTAILOR or resolver_destino(url, seguir=lambda u: u).portal == "Teamtailor":
        return TEAMTAILOR
    return MENTIRA


def url_del(portal: str) -> str:
    """La dirección de prueba de cada portal; un portal sin copia no tiene (KeyError)."""
    return PORTAL + COPIAS[portal] + ajustes().horma_portal_prueba


def problema(portal: str) -> str | None:
    """Qué le pasa al formulario del portal, sin datos de nadie; None si está como se espera."""
    try:
        formulario = CanalDeMentira().leer_formulario(url_del(portal))
    except FalloDeRed:
        return "no responde"
    except Exception as e:  # noqa: BLE001 - una página que no se puede leer también es un cambio
        return f"no se puede leer ({type(e).__name__})"
    campos = {c.id: c.tipo for c in formulario.campos}
    faltan = sorted(k for k, tipo in FORMA[portal].items() if campos.get(k) != tipo)
    return f"el formulario ha cambiado: {', '.join(faltan)}" if faltan else None


def vigilar(engine: Engine, ahora: datetime) -> None:
    """Una vez al día y portal; cada uno se comprueba y se pausa por separado. En modo real todavía no hay
    ninguno admitido (RF-11.16b)."""
    if ajustes().horma_envio_modo != "prueba":
        return
    for portal in VIGILADOS:
        with sesion_sistema(engine) as s:
            fila = repo.portales(s).get(portal)
            vista = next((p["comprobado_en"] for p in repo.portales_completos(s)
                          if p["portal"] == portal), None)
        if (fila and fila["en_pausa"]) or (vista and vista.date() == ahora.date()):
            continue
        motivo = problema(portal)
        with sesion_sistema(engine) as s:
            repo.anotar_portal(s, portal, comprobado_en=ahora)
        if motivo:
            pausar(engine, portal, motivo, fallos=1)


def resultado(engine: Engine, portal: str, *, bien: bool) -> None:
    """Tras cada envío: los fallos solo cuentan seguidos."""
    with sesion_sistema(engine) as s:
        repo.anotar_portal(s, portal)
        antes = next(p["fallos_seguidos"] for p in repo.portales_completos(s) if p["portal"] == portal)
        fallos = 0 if bien else antes + 1
        repo.anotar_portal(s, portal, fallos_seguidos=fallos)
    if fallos >= FALLOS_PARA_PAUSAR:
        pausar(engine, portal, "dos envíos fallidos seguidos", fallos=fallos)


def pausar(engine: Engine, portal: str, motivo: str, *, fallos: int) -> None:
    with sesion_sistema(engine) as s:
        repo.anotar_portal(s, portal, en_pausa=True, ultimo_fallo=motivo)
        alertas.avisar_ingesta(s, "envio_pausa", portal, fallos, FALLOS_PARA_PAUSAR)
        filas = repo.por_avanzar(s)
    log.warning("portal de envío en pausa: %s (%s)", portal, motivo)
    for f in (f for f in filas if f["estado"] == "en_tanda"):
        with sesion_de(engine, f["usuaria_id"]) as s:
            envio = repo.envio(s, f["id"])
            if envio and envio["estado"] == "en_tanda" and envio["portal"] == portal:
                repo.actualizar(s, f["id"], estado="enviala_tu", motivo=EN_PAUSA)
                repo.borrar_datos_de(s, f["id"])


def reactivar(engine: Engine, portal: str) -> bool:
    """«Reactivar» de Admin: en marcha, sin fallos y se vuelve a comprobar antes de la siguiente tanda."""
    with sesion_sistema(engine) as s:
        if portal not in repo.portales(s):
            return False
        repo.anotar_portal(s, portal, en_pausa=False, fallos_seguidos=0, comprobado_en=None)
    return True


def estado(engine: Engine) -> dict:
    with sesion_sistema(engine) as s:
        return {"apagado": repo.apagado_general(s), "portales": repo.portales_completos(s)}


def apagar(engine: Engine, apagado: bool) -> None:
    """El apagado general (RF-11.22b): se mira antes de cada envío."""
    with sesion_sistema(engine) as s:
        repo.apagar_general(s, apagado)
    log.warning("apagado general del envío: %s (%s)", apagado, datetime.now(UTC).isoformat())
