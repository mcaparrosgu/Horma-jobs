"""Buzón de pruebas (RF-11.20c): los `.eml` de una carpeta; las copias se escriben en `copias/`."""
import secrets
from pathlib import Path


class Local:
    def __init__(self, carpeta: str):
        self.carpeta = Path(carpeta)

    def claves(self) -> list[str]:
        return sorted(p.name for p in self.carpeta.glob("*.eml"))

    def leer(self, clave: str) -> bytes:
        return (self.carpeta / Path(clave).name).read_bytes()

    def copiar(self, mensaje: bytes, destino: str) -> None:
        salida = self.carpeta / "copias"
        salida.mkdir(exist_ok=True)
        (salida / f"{secrets.token_hex(8)}.eml").write_bytes(mensaje)
