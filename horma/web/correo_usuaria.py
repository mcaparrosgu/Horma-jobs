"""El correo de Horma a la usuaria (spec 011, RF-11.21b). En modo prueba solo sale a la lista de pruebas
(RT-20). Hoy va por el SMTP de las alertas; con el bloque G pasa a SES desde el dominio de Horma."""
import logging
from collections.abc import Callable

from horma.config import Ajustes, ajustes
from horma.web import alertas
from horma.web.canales.guardia import EnvioBloqueado, exigir_correo

log = logging.getLogger("horma.envios")


def enviar(destino: str, asunto: str, cuerpo: str, a: Ajustes | None = None,
           entregar: Callable | None = None) -> bool:
    """Devuelve si salió. Un fallo se registra sin la dirección ni el texto."""
    a = a or ajustes()
    try:
        exigir_correo(destino)
    except EnvioBloqueado:
        return False
    if entregar is None and not a.smtp_host:
        return False
    try:
        (entregar or alertas.enviar_a)(destino, asunto, cuerpo, a)
    except Exception as e:  # noqa: BLE001 - el aviso sigue en pantalla
        log.error("no se pudo enviar el aviso (%s)", type(e).__name__)
        return False
    return True
