from horma.agents.base import Agente
from horma.agents.rellenador_formulario.schemas import EntradaRellenador, SalidaRellenador


class RellenadorFormulario(Agente[EntradaRellenador, SalidaRellenador]):
    nombre = "rellenador-formulario"
    modelo = "pequeno"
    entrada = EntradaRellenador
    salida = SalidaRellenador
