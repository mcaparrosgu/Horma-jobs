from horma.agents.base import Agente
from horma.agents.entrevistador.schemas import EntradaEntrevistador, SalidaEntrevistador


class Entrevistador(Agente[EntradaEntrevistador, SalidaEntrevistador]):
    nombre = "entrevistador"
    modelo = "pequeno"
    entrada = EntradaEntrevistador
    salida = SalidaEntrevistador
