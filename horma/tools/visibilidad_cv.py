"""Normaliza un texto para comparar (sin tildes, mayúsculas ni espacios de más). Código puro.

Antes llevaba también la visibilidad de las experiencias de un CV base (RF-5.1g, borrada con el CV base)."""
import re
import unicodedata


def normalizar(texto: str | None) -> str:
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip().casefold()
