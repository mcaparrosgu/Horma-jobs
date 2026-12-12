"""Spec 016, RF-16.24b: comprueba que puntuar un dictado no cambia ninguna palabra (D-319)."""

SIGNOS = "¿?¡!.,;:…\"'«»“”()—–-"


def _palabras(texto: str) -> list[str]:
    """Las palabras sin los signos de los extremos y en minúsculas; las tildes y «3,5» cuentan."""
    return [p for p in (t.strip(SIGNOS).casefold() for t in texto.split()) if p]


def mismas_palabras(antes: str, despues: str) -> bool:
    return _palabras(antes) == _palabras(despues)
