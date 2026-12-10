"""Cifrado de los datos que no pueden leerse en la base (spec 011, RF-11.9): Fernet con `HORMA_CLAVE_DATOS`.

Sin clave no se guarda nada: se avisa, nunca se escribe en claro."""
from cryptography.fernet import Fernet

from horma.config import ajustes


class SinClave(RuntimeError):
    pass


def _fernet() -> Fernet:
    clave = ajustes().horma_clave_datos
    if not clave:
        raise SinClave("Falta HORMA_CLAVE_DATOS en .env")
    return Fernet(clave.encode())


def cifrar(valor: str) -> bytes:
    return _fernet().encrypt(valor.encode())


def descifrar(valor: bytes) -> str:
    return _fernet().decrypt(bytes(valor)).decode()
