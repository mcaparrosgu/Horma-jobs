"""RT-20: mientras `HORMA_ENVIO_MODO` no valga `real`, solo existe el portal de mentira y solo sale correo a
la lista de pruebas. Todo canal y todo buzón pasan por aquí antes de tocar nada."""
from urllib.parse import urlsplit

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.config import ajustes
from horma.schemas.envio import PORTAL
from horma.web.repositories import contacto as repo_contacto

# RF-11.42: los portales reales a los que se puede escribir, por nombre de host. Vacía a propósito: ningún
# ajuste, variable, pantalla ni dato la amplía. Añadir un portal pide un PR con el «sí» del abogado (DEP-04)
# y el OK de Mar.
PORTALES_REALES: frozenset[str] = frozenset()


class EnvioBloqueado(Exception):
    """Se ha intentado escribir fuera de lo permitido en este modo."""


def exigir_destino(url: str) -> None:
    modo = ajustes().horma_envio_modo
    if url.startswith(PORTAL):
        if modo != "prueba":
            raise EnvioBloqueado("El portal de mentira solo existe en modo prueba.")
        return
    if modo != "real":
        raise EnvioBloqueado("En modo prueba no se escribe a ningún portal real.")
    if (urlsplit(url).hostname or "").casefold() not in PORTALES_REALES:
        raise EnvioBloqueado("Ese portal real no está admitido (RF-11.42).")


def _de_pruebas(direccion: str) -> bool:
    pruebas = {d.strip().casefold() for d in ajustes().horma_correos_prueba.split(",") if d.strip()}
    return direccion.strip().casefold() in pruebas


def exigir_correo(direccion: str) -> None:
    if ajustes().horma_envio_modo != "real" and not _de_pruebas(direccion):
        raise EnvioBloqueado("En modo prueba solo se escribe a la lista de pruebas.")


def exigir_correo_del_cobro(direccion: str) -> None:
    """RF-19.13 (matiza RT-20): con el cobro en `real`, a la dirección de la cuenta; si no, solo a la lista de
    pruebas, diga lo que diga `HORMA_ENVIO_MODO`."""
    if ajustes().horma_cobro_modo.strip().lower() != "real" and not _de_pruebas(direccion):
        raise EnvioBloqueado("Sin cobro real, solo se escribe a la lista de pruebas.")


def exigir_correo_de_ofertas(s: Session, direccion: str) -> None:
    """La excepción de RT-20 (spec 015, RF-15.34): el correo con tus ofertas sale aunque el envío esté en
    prueba, solo al correo de contacto de quien lo tiene consentido. La sesión es la suya."""
    contacto = repo_contacto.ver(s).correo
    consentido = s.execute(text("select 1 from consentimientos where tipo = 'correo_ofertas' "
                                "and retirado_en is null")).first()
    if not contacto or not consentido or direccion.strip().casefold() != contacto.casefold():
        raise EnvioBloqueado("El correo de ofertas solo va al correo de contacto de quien lo ha pedido.")
