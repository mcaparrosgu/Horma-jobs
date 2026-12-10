"""Quita de lo que ella lee la palabra «viñeta», que no entiende (RF-13.19b). Código puro."""
import re

_VINETA = re.compile(r"viñeta(s?)", re.IGNORECASE)


def sin_jerga(texto: str) -> str:
    def linea(m: re.Match) -> str:
        palabra = "línea" + m.group(1).lower()
        return palabra.capitalize() if m.group(0)[0].isupper() else palabra
    return _VINETA.sub(linea, texto)


def hay_jerga(texto: str) -> bool:
    return bool(_VINETA.search(texto))
