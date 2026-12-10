"""Flujo `aplicar` (spec 011, RF-11.6b a 11.8): codigo → agente → completar. Sin base de datos ni disco: el
formulario y lo que se puede escribir en él llegan ya leídos. Es la única llamada a un agente del envío
(RT-12): lo que el código resuelve no llega al modelo, y del agente solo vale lo que trae una cita."""
from horma.agents.rellenador_formulario.agent import RellenadorFormulario
from horma.agents.rellenador_formulario.schemas import EntradaRellenador
from horma.flows.plain import PlainFlow
from horma.llm.proveedor import Proveedor
from horma.schemas.envio import Formulario
from horma.tools.responder_formulario import completar, responder
from horma.tools.verificar_formulario import guardadas_visibles, verificadas


def crear(proveedor: Proveedor | None = None) -> PlainFlow:
    """Estado de entrada: {"formulario": Formulario, "datos": Datos, "cv": str, "hechas": [Respuesta] (lo que
    ella ya contestó)}. Salida: además, «respuestas», «pausas» e «instrucciones_embebidas»."""

    def codigo(estado: dict) -> dict:
        formulario: Formulario = estado["formulario"]
        ya = {r.campo for r in estado["hechas"]}
        faltan = formulario.model_copy(update={"campos": [c for c in formulario.campos if c.id not in ya]})
        return {**estado, "resultado": responder(faltan, estado["datos"]), "propuestas": {},
                "instrucciones_embebidas": []}

    def agente(estado: dict) -> dict:
        datos = estado["datos"]
        vistas = guardadas_visibles(datos.guardadas, datos.reutilizar)
        entrada = EntradaRellenador(
            cv_completo=estado["cv"], respuestas=vistas,
            preguntas=[c.model_dump(include={"id", "etiqueta", "tipo", "obligatorio", "opciones"})
                       for c in estado["resultado"].pendientes])
        salida = RellenadorFormulario.run(entrada, proveedor=proveedor)
        propuestas = verificadas([p.model_dump() for p in salida.respuestas], estado["cv"], vistas)
        return {**estado, "propuestas": propuestas,
                "instrucciones_embebidas": salida.instrucciones_embebidas}

    def cerrar(estado: dict) -> dict:
        final = completar(estado["resultado"], estado["propuestas"])
        return {**estado, "respuestas": [*estado["hechas"], *final.respuestas], "pausas": final.pausas}

    return PlainFlow(
        "aplicar", inicio="codigo", finales={"completar"},
        pasos={"codigo": codigo, "agente": agente, "completar": cerrar},
        aristas={"codigo": lambda e: "agente" if e["resultado"].pendientes else "completar",
                 "agente": "completar"})
