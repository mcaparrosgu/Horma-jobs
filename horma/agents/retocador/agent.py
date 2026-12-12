from horma.agents.base import Agente
from horma.agents.retocador.schemas import EntradaRetocador, SalidaRetocador
from horma.tools.rubrica_carta import LISTA_NEGRA


class Retocador(Agente[EntradaRetocador, SalidaRetocador]):
    """Reescribe solo las frases que fallan de un CV o una carta (017, RF-17.31; D-337)."""

    nombre = "retocador"
    modelo = "mayor"
    entrada = EntradaRetocador
    salida = SalidaRetocador

    @classmethod
    def prompt(cls) -> str:
        return super().prompt().replace("{lista_negra}", ", ".join(f"«{x}»" for x in LISTA_NEGRA))
