from horma.agents.base import Agente
from horma.agents.ideas_logros.schemas import EntradaIdeasLogros, SalidaIdeasLogros


class IdeasLogros(Agente[EntradaIdeasLogros, SalidaIdeasLogros]):
    nombre = "ideas-logros"
    modelo = "pequeno"
    entrada = EntradaIdeasLogros
    salida = SalidaIdeasLogros
