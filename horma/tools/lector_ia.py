"""Lo que cuenta de la lectura del `lector-ia` (RF-13.14). Código puro: la cita tiene que existir en el CV; si no,
el criterio cuenta como «no lo muestra». La lectura no da nota."""

from horma.agents.lector_ia.schemas import SalidaLectorIa


def _plano(texto: str) -> str:
    return " ".join(texto.replace("**", "").casefold().split()).strip(" «»\"'“”.,;:…-•*")


def cita_existe(cita: str, cv: str) -> bool:
    c = _plano(cita.lstrip("-*+• "))
    return bool(c) and c in _plano(cv)


def criterios_comprobados(salida: SalidaLectorIa, cv: str) -> list[dict]:
    """Cada criterio con `muestra` ya comprobada: sin cita que exista en el CV, no lo muestra."""
    return [{"criterio": c.criterio, "muestra": bool(c.muestra and cita_existe(c.cita, cv)),
             "cita": c.cita if c.muestra and cita_existe(c.cita, cv) else ""} for c in salida.criterios]


def resumen(criterios: list[dict]) -> str:
    con = sum(1 for c in criterios if c["muestra"])
    return f"{con} de {len(criterios)} requisitos con prueba en tu CV"
