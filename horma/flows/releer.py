"""Flujo releer (D-314): repite la lectura de la IA y de la persona de selección sobre el texto que ella ha
editado. No reescribe nada ni cambia los avisos. Sin acceso a la base de datos.

Estado de entrada: {oferta, cv_contenido, cv_traza, carta_contenido, carta_traza, cv_maestro,
cv_base_contenido, guia_estilo}. Estado de salida: además, "lectura_ia" y "preguntas_persona"."""
from horma.agents.juez_candidatura.agent import JuezCandidatura
from horma.agents.juez_candidatura.schemas import EntradaJuezCandidatura
from horma.agents.lector_ia.agent import LectorIa
from horma.agents.lector_ia.schemas import EntradaLectorIa
from horma.flows.plain import PlainFlow
from horma.llm.proveedor import Proveedor
from horma.schemas.estilo import GuiaEstilo
from horma.schemas.oferta import Oferta
from horma.tools.lector_ia import criterios_comprobados


def crear(proveedor: Proveedor | None = None) -> PlainFlow:

    def leer(e: dict) -> dict:
        r = LectorIa.run(EntradaLectorIa.de(e["cv_contenido"], Oferta.model_validate(e["oferta"])),
                         proveedor=proveedor)
        e["lectura_ia"] = criterios_comprobados(r, e["cv_contenido"])
        return e

    def juzgar(e: dict) -> dict:
        r = JuezCandidatura.run(EntradaJuezCandidatura(
            cv=e["cv_contenido"], cv_traza=e["cv_traza"], carta=e["carta_contenido"],
            carta_traza=e["carta_traza"], cv_maestro=e["cv_maestro"], cv_base=e["cv_base_contenido"],
            oferta=Oferta.model_validate(e["oferta"]),
            guia_estilo=GuiaEstilo.model_validate(e["guia_estilo"]) if e["guia_estilo"] else None),
            proveedor=proveedor)
        e["preguntas_persona"] = [p.model_dump(mode="json") for p in r.preguntas]
        return e

    return PlainFlow("releer", pasos={"leer": leer, "juzgar": juzgar}, aristas={"leer": "juzgar"},
                     inicio="leer", finales={"juzgar"})
