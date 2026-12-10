from horma.agents.base import Agente
from horma.agents.puntuador.schemas import EntradaPuntuador, SalidaPuntuador


class Puntuador(Agente[EntradaPuntuador, SalidaPuntuador]):
    nombre = "puntuador"
    modelo = "pequeno"
    entrada = EntradaPuntuador
    salida = SalidaPuntuador
