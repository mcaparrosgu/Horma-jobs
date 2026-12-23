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


def cifrar_archivo(contenido: bytes) -> tuple[bytes, bytes]:
    """(archivo cifrado, su clave envuelta con la maestra). Una clave nueva por archivo (spec 015,
    RF-15.38)."""
    maestra = _fernet()
    clave = Fernet.generate_key()
    return Fernet(clave).encrypt(contenido), maestra.encrypt(clave)


def abrir_clave(clave_envuelta: bytes) -> bytes:
    return _fernet().decrypt(bytes(clave_envuelta))


def descifrar_archivo(cifrado: bytes, clave_envuelta: bytes) -> bytes:
    return Fernet(abrir_clave(clave_envuelta)).decrypt(cifrado)


def cifrar_bytes(contenido: bytes) -> bytes:
    return _fernet().encrypt(contenido)


def descifrar_bytes(cifrado_: bytes) -> bytes:
    return _fernet().decrypt(bytes(cifrado_))
