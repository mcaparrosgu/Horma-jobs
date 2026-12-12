"""Los originales que ella pide guardar (spec 015, RF-15.37 a 15.41): cifrados en disco y en claro solo
en memoria. Aparte de los servicios, que lo usan los dos (CV y cuenta)."""
from pathlib import Path

from cryptography.fernet import InvalidToken

from horma.config import ajustes
from horma.web import cifrado

_NO_ABRE = (cifrado.SinClave, InvalidToken, ValueError, OSError)


def carpeta() -> Path:
    return Path(ajustes().ruta_archivos)


def legible(clave_envuelta: bytes | None) -> bool:
    """Si la clave maestra de hoy abre la del archivo (RF-15.38)."""
    if clave_envuelta is None:
        return False
    try:
        cifrado.abrir_clave(clave_envuelta)
    except _NO_ABRE:
        return False
    return True


def leer(ruta: str, clave_envuelta: bytes | None) -> bytes | None:
    """El original descifrado, o None si no lo guardamos, falta el archivo o la clave no abre."""
    if clave_envuelta is None:
        return None
    try:
        return cifrado.descifrar_archivo((carpeta() / ruta).read_bytes(), clave_envuelta)
    except _NO_ABRE:
        return None


def borrar_archivos(rutas: list[str]) -> None:
    for ruta in rutas:
        (carpeta() / ruta).unlink(missing_ok=True)
