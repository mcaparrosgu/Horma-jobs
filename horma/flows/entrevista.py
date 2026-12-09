"""Flujo entrevista (spec 016, RF-16.5 a 16.12): preparar → elegir → comprobar. Sin base de datos.

Estado de entrada:
  `tipo`: «inicial» o «seguimiento»; `cv_completo` (el CV maestro, sin nombre ni contacto);
  `experiencias`: `{clave, puesto, empresa, sin_cifras}`; `huecos`: `{clave, inicio, fin}` (AAAA-MM) sin
  dar por vistos; `respondidas`: números del catálogo respondidos o declinados; `incomodas`: el ajuste
  «Incluir preguntas difíciles»; `ya_preguntado`: `{huecos, experiencias, sin_cifras}` de las entrevistas
  anteriores (solo en el seguimiento).
Estado de salida: `preguntas` (hueco, agente o literal del catálogo, ordenadas por partes), `preguntado` (lo
que queda preguntado tras esta entrevista) e `instrucciones_embebidas`. Sin novedades en un seguimiento no
hay preguntas y no se llama al modelo (RF-16.10). Las instrucciones del CV se registran y no tienen efecto
(RF-16.12)."""
from horma.agents.entrevistador.agent import Entrevistador
from horma.agents.entrevistador.schemas import (
    CandidataEntrevista,
    EntradaEntrevistador,
    ExperienciaEntrevista,
)
from horma.flows.plain import PlainFlow
from horma.llm.proveedor import Proveedor
from horma.tools import preguntas_entrevista as pe

CAMPOS = ("n", "texto", "tipos", "etiquetas", "parte")


def crear(proveedor: Proveedor | None = None) -> PlainFlow:

    def preparar(e: dict) -> dict:
        seguimiento = e["tipo"] == "seguimiento"
        minimo, maximo = pe.SEGUIMIENTO if seguimiento else pe.INICIAL
        nuevo = {"huecos": e["huecos"], "experiencias": e["experiencias"]}
        if seguimiento:
            nuevo = pe.novedades(e["huecos"], e["experiencias"], e.get("ya_preguntado") or {})
        e["de_hueco"] = pe.preguntas_de_hueco(nuevo["huecos"], set())
        e["para_agente"] = nuevo["experiencias"]
        e["candidatas"] = pe.candidatas(set(e["respondidas"]), e["incomodas"])
        e["minimo"], e["maximo"] = minimo, maximo
        e["cuantas"] = maximo - len(e["de_hueco"])
        # El seguimiento solo pregunta lo nuevo; sin novedades no se ofrece ni se llama (RF-16.10).
        e["llamar"] = not seguimiento or bool(nuevo["experiencias"])
        e["hay_preguntas"] = e["llamar"] or bool(e["de_hueco"])
        e["instrucciones_embebidas"] = []
        return e

    def elegir(e: dict) -> dict:
        e["elegidas"] = []
        if not e["llamar"] or e["cuantas"] < 1 or not e["candidatas"]:
            return e
        experiencias = [ExperienciaEntrevista(indice=i, puesto=x["puesto"], empresa=x.get("empresa"),
                                              sin_cifras=bool(x.get("sin_cifras")))
                        for i, x in enumerate(e["para_agente"])]
        r = Entrevistador.run(EntradaEntrevistador(
            cv_completo=e["cv_completo"], experiencias=experiencias,
            candidatas=[CandidataEntrevista(**{k: p[k] for k in CAMPOS}) for p in e["candidatas"]],
            cuantas=e["cuantas"]), proveedor=proveedor)
        e["elegidas"] = r.preguntas
        e["instrucciones_embebidas"] = r.instrucciones_embebidas
        return e

    def comprobar(e: dict) -> dict:
        seguimiento = e["tipo"] == "seguimiento"
        if not e["hay_preguntas"]:
            e["preguntas"] = []
        else:
            propias = pe.comprobar(e["elegidas"], e["candidatas"], e["cv_completo"], e["para_agente"])
            todas = [*e["de_hueco"], *propias]
            if not seguimiento:   # en el seguimiento no se rellena con preguntas que no son de lo nuevo
                todas = pe.completar(todas, e["candidatas"], e["minimo"], partes=True)
            e["preguntas"] = pe.ordenar(pe.recortar(todas, e["maximo"]))
        ya = e.get("ya_preguntado") or {}
        e["preguntado"] = {
            "huecos": sorted({*ya.get("huecos", []), *(p["clave"] for p in e["preguntas"] if p["clave"])}),
            "experiencias": sorted({*ya.get("experiencias", []), *(x["clave"] for x in e["experiencias"])}),
            "sin_cifras": sorted({*ya.get("sin_cifras", []),
                                  *(x["clave"] for x in e["experiencias"] if x.get("sin_cifras"))})}
        for clave in ("elegidas", "para_agente", "de_hueco", "candidatas"):
            e.pop(clave, None)
        return e

    return PlainFlow("entrevista", pasos={"preparar": preparar, "elegir": elegir, "comprobar": comprobar},
                     aristas={"preparar": "elegir", "elegir": "comprobar"}, inicio="preparar",
                     finales={"comprobar"})
