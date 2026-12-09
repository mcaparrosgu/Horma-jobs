from horma.agents.base import Agente
from horma.agents.orientador_respuesta.schemas import EntradaOrientador, SalidaOrientador


class OrientadorRespuesta(Agente[EntradaOrientador, SalidaOrientador]):
    nombre = "orientador-respuesta"
    modelo = "pequeno"
    entrada = EntradaOrientador
    salida = SalidaOrientador
