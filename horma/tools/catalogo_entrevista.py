"""Catálogo de preguntas de la entrevista (spec 016, `assets/catalogo_entrevista.json`). Código puro."""
import json
from functools import lru_cache
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent / "assets" / "catalogo_entrevista.json"


@lru_cache(maxsize=1)
def cargar() -> dict:
    return json.loads(RUTA.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _por_numero() -> dict[int, dict]:
    return {p["n"]: p for p in cargar()["preguntas"]}


def es_situacional(numero: int | None) -> bool:
    """¿La pregunta del catálogo es situacional (lo que haría, no lo que hizo)? Las de fuera, no."""
    pregunta = _por_numero().get(numero) if numero is not None else None
    return bool(pregunta and "situacional" in pregunta["tipos"])
