"""Variaciones de un agente solo para una medición (spec 017, T25, RF-17.50): otro modelo, otro esfuerzo o sin
pensar, sin tocar el código del agente. Valen mientras dura el bloque `aplicar` y nunca llegan a producción:
solo las usa la consola de evals (`--agente`)."""
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

MODELOS = ("pequeno", "mayor")
ESFUERZOS = ("low", "medium", "high", "xhigh", "max")


@dataclass(frozen=True)
class Variacion:
    modelo: str | None = None      # «pequeno» o «mayor»; la puerta lo traduce al modelo real
    esfuerzo: str | None = None    # `output_config.effort` de la API
    pensar: bool | None = None     # `False`: sin pensamiento previo

    def vacia(self) -> bool:
        return self.modelo is None and self.esfuerzo is None and self.pensar is None

    def como_dict(self) -> dict:
        campos = (("modelo", self.modelo), ("esfuerzo", self.esfuerzo), ("pensar", self.pensar))
        return {k: v for k, v in campos if v is not None}


_ACTUALES: ContextVar[dict[str, Variacion] | None] = ContextVar("variaciones_de_agentes", default=None)


def de(agente: str) -> Variacion | None:
    """La variación en curso de ese agente, o `None` si corre como en producción."""
    return (_ACTUALES.get() or {}).get(agente)


@contextmanager
def aplicar(variaciones: dict[str, Variacion] | None) -> Iterator[None]:
    token = _ACTUALES.set(dict(variaciones or {}))
    try:
        yield
    finally:
        _ACTUALES.reset(token)


def parsear(texto: str, agentes: set[str] | frozenset[str]) -> tuple[str, Variacion]:
    """`agente:clave=valor,clave=valor`, con `modelo` (pequeno|mayor), `esfuerzo` (low…max) y
    `pensar` (si|no). Por ejemplo `analizador-oferta:pensar=no` o `matcher:modelo=pequeno,esfuerzo=high`."""
    nombre, _, resto = texto.partition(":")
    if nombre not in agentes:
        raise ValueError(f"Agente desconocido: «{nombre}».")
    valores: dict = {}
    for par in filter(None, resto.split(",")):
        clave, _, valor = par.partition("=")
        if clave == "modelo" and valor in MODELOS:
            valores["modelo"] = valor
        elif clave == "esfuerzo" and valor in ESFUERZOS:
            valores["esfuerzo"] = valor
        elif clave == "pensar" and valor in ("si", "no"):
            valores["pensar"] = valor == "si"
        else:
            raise ValueError(f"No vale «{par}» (modelo=pequeno|mayor, esfuerzo=low|medium|high|xhigh|max, "
                             "pensar=si|no).")
    variacion = Variacion(**valores)
    if variacion.vacia():
        raise ValueError(f"«{texto}» no cambia nada: falta `modelo`, `esfuerzo` o `pensar`.")
    if variacion.pensar is False and variacion.esfuerzo in ("xhigh", "max"):
        raise ValueError("Sin pensar solo vale con esfuerzo de low a high.")
    return nombre, variacion
