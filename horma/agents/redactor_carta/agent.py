from horma.agents.base import Agente
from horma.agents.redactor_carta.schemas import EntradaRedactorCarta, SalidaRedactorCarta
from horma.tools.rubrica_carta import LISTA_NEGRA


class RedactorCarta(Agente[EntradaRedactorCarta, SalidaRedactorCarta]):
    nombre = "redactor-carta"
    modelo = "mayor"
    entrada = EntradaRedactorCarta
    salida = SalidaRedactorCarta

    @classmethod
    def prompt(cls) -> str:
        """La lista negra del prompt es la que comprueba el código (D-331, F4)."""
        return super().prompt().replace("{lista_negra}", ", ".join(f"«{x}»" for x in LISTA_NEGRA))
