"""RT-20: mientras `HORMA_ENVIO_MODO` no valga `real`, solo existe el portal de mentira y solo sale correo a
la lista de pruebas. Todo canal y todo buzón pasan por aquí antes de tocar nada."""
from horma.config import ajustes

# `.prueba` no resuelve: aunque algo saltara el guardia, no saldría de la máquina.
PORTAL = "http://portal.prueba/_portal-prueba/"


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


def exigir_correo(direccion: str) -> None:
    a = ajustes()
    pruebas = {d.strip().casefold() for d in a.horma_correos_prueba.split(",") if d.strip()}
    if a.horma_envio_modo != "real" and direccion.strip().casefold() not in pruebas:
        raise EnvioBloqueado("En modo prueba solo se escribe a la lista de pruebas.")
