from horma.agents.base import Agente
from horma.agents.lector_ia.schemas import EntradaLectorIa, SalidaLectorIa


class LectorIa(Agente[EntradaLectorIa, SalidaLectorIa]):
    nombre = "lector-ia"
    modelo = "pequeno"
    entrada = EntradaLectorIa
    salida = SalidaLectorIa
