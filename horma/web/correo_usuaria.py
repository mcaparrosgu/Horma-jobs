"""El correo de Horma a la usuaria (spec 011, RF-11.21b). En modo prueba solo sale a la lista de pruebas
(RT-20). Con `HORMA_BUZON=ses` sale por SES desde el dominio de Horma;
si no, por el SMTP de las alertas."""
import logging
from collections.abc import Callable
from email.message import EmailMessage

from sqlalchemy import Engine

from horma.config import Ajustes, ajustes
from horma.web import alertas
from horma.web.buzon.ses import Ses
from horma.web.canales.guardia import EnvioBloqueado, exigir_correo, exigir_correo_de_ofertas
from horma.web.db import sesion_de

log = logging.getLogger("horma.envios")


def _por_ses(destino: str, asunto: str, cuerpo: str, a: Ajustes) -> None:
    Ses.de_ajustes(a).enviar(f"Horma <avisos@{a.horma_dominio_correo}>", destino, asunto, cuerpo)


def enviar(destino: str, asunto: str, cuerpo: str, a: Ajustes | None = None,
           entregar: Callable | None = None) -> bool:
    """Devuelve si salió. Un fallo se registra sin la dirección ni el texto."""
    a = a or ajustes()
    try:
        exigir_correo(destino)
    except EnvioBloqueado:
        return False
    return _entregar(destino, asunto, cuerpo, a, entregar)


def enviar_de_avisame(destino: str, asunto: str, cuerpo: str, a: Ajustes) -> bool:
    """La excepción de RT-20 (spec 021, RF-21.57): solo los dos correos de «Avísame», que compone
    `services/avisame.py`, y solo con «Avísame» encendido. Nada más puede usarla."""
    return a.horma_avisame and _entregar(destino, asunto, cuerpo, a, None)


def enviar_de_ofertas(engine: Engine, usuaria_id: int, mensaje: EmailMessage, a: Ajustes) -> bool:
    """La otra excepción de RT-20 (spec 015, RF-15.34): solo el correo con tus ofertas, que compone
    `services/correo_ofertas.py`. Devuelve si salió."""
    try:
        with sesion_de(engine, usuaria_id) as s:
            exigir_correo_de_ofertas(s, str(mensaje["To"]))
    except EnvioBloqueado:
        return False
    try:
        if a.horma_buzon == "ses":
            Ses.de_ajustes(a).copiar(mensaje.as_bytes(), str(mensaje["To"]))
        elif a.smtp_host:
            alertas.mandar(mensaje, a)
        else:
            return False
    except Exception as e:  # noqa: BLE001 - se reintenta en el siguiente turno
        log.error("no se pudo enviar el correo de ofertas (%s)", type(e).__name__)
        return False
    return True


def _entregar(destino: str, asunto: str, cuerpo: str, a: Ajustes, entregar: Callable | None) -> bool:
    if entregar is None and a.horma_buzon == "ses":
        entregar = _por_ses
    if entregar is None and not a.smtp_host:
        return False
    try:
        (entregar or alertas.enviar_a)(destino, asunto, cuerpo, a)
    except Exception as e:  # noqa: BLE001 - el aviso sigue en pantalla
        log.error("no se pudo enviar el aviso (%s)", type(e).__name__)
        return False
    return True
