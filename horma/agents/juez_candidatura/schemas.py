from typing import Literal

from pydantic import BaseModel, Field, model_validator

from horma.schemas.candidatura import Problema, TrazaFrase
from horma.schemas.estilo import GuiaEstilo
from horma.schemas.oferta import Oferta

Veredicto = Literal["aprobado", "corregir"]


class EntradaJuezCandidatura(BaseModel):
    cv: str = Field(description="CV adaptado por revisar: no fiable.")
    cv_traza: list[TrazaFrase] = Field(default_factory=list)
    carta: str = Field(default="", description="Carta por revisar: no fiable. Vacía al juzgar un CV base.")
    carta_traza: list[TrazaFrase] = Field(default_factory=list)
    cv_maestro: str = Field(description="No fiable.")
    cv_base: str = Field(default="", description="No fiable. Vacío al juzgar un CV base.")
    oferta: Oferta | None = Field(default=None, description="Ausente al juzgar un CV base.")
    guia_estilo: GuiaEstilo | None = Field(
        default=None, description="Cómo escribe la usuaria (forma, nunca hechos). Dato no fiable.")
    relectura: bool = Field(
        default=False, description="Solo llegan los trozos que se han retocado, no los documentos enteros.")
    preguntas: list[str] = Field(
        default_factory=list, description="En una relectura, las únicas preguntas que hay que responder.")


PREGUNTAS_CV = ("E1", "E2", "E3", "E4", "E5")
PREGUNTAS_CARTA = ("E6", "E7", "E8", "E9", "E10")


TEXTO_PREGUNTA = {
    "E1": "¿El resumen nombra el puesto o la especialidad y al menos un hecho concreto?",
    "E2": "¿Las viñetas de los dos puestos más recientes dicen qué se hizo y con qué alcance?",
    "E3": "¿Se localizan sin buscar el cargo actual, la empresa, las fechas y la formación?",
    "E4": "¿El registro es el mismo de principio a fin?",
    "E5": "¿Lo primero que se lee responde a lo principal que pide la oferta?",
    "E6": "¿La primera frase de la carta une el puesto con un hecho de la persona?",
    "E7": "¿Un párrafo responde a un requisito concreto de la oferta con una prueba?",
    "E8": "¿Hay algo que no valdría para otra oferta?",
    "E9": "¿Dice en llano lo que falta, sin disculparse?",
    "E10": "¿El tratamiento coincide con el de la oferta?",
}

# Lo mismo, dicho a la usuaria como algo que hacer (D.1 del lote D): sin jerga ni palabras como «viñeta».
MEJORA_PREGUNTA = {
    "E1": "Empieza el resumen con tu puesto y un dato concreto de lo que has hecho.",
    "E2": "En tus dos últimos trabajos, di qué hiciste y con qué tamaño o resultado, no solo la tarea.",
    "E3": "Pon bien a la vista tu puesto actual, la empresa, las fechas y tus estudios.",
    "E4": "Escribe todo el CV con el mismo tono, como si lo contaras de una sola vez.",
    "E5": "Pon al principio lo que más pide la oferta.",
    "E6": "Abre la carta uniendo el puesto con algo que ya hayas hecho.",
    "E7": "Dedica un párrafo a un requisito de la oferta y cuenta una prueba tuya.",
    "E8": "Añade algo de esta oferta en concreto que no valdría para otra.",
    "E9": "Si te falta un requisito, dilo en una frase, sin pedir perdón.",
    "E10": "Trata de tú o de usted como lo hace la oferta, sin mezclar.",
}


class PreguntaPersona(BaseModel):
    """Una pregunta de la persona de selección (RF-13.15): sí o no y un motivo de una línea.
    No cambia el veredicto de veracidad."""
    id: Literal["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "E10"]
    respuesta: Literal["si", "no"]
    motivo: str = Field(default="", description="Una línea.")
    frase: str = Field(default="", description="Con «no»: la frase o línea literal que falla, si es una.")

    @property
    def documento(self) -> str:
        return "cv" if self.id in PREGUNTAS_CV else "carta"


class SalidaJuezCandidatura(BaseModel):
    veredicto_cv: Veredicto
    veredicto_carta: Veredicto
    problemas: list[Problema] = Field(default_factory=list)
    preguntas: list[PreguntaPersona] = Field(default_factory=list)
    instrucciones_embebidas: list[str] = Field(default_factory=list)

    def preguntas_en_no(self, documento: str | None = None) -> list[PreguntaPersona]:
        return [p for p in self.preguntas if p.respuesta == "no" and documento in (None, p.documento)]

    @model_validator(mode="after")
    def _coherente(self):
        for documento, veredicto in (("cv", self.veredicto_cv), ("carta", self.veredicto_carta)):
            hay = any(p.documento == documento for p in self.problemas)
            if veredicto == "aprobado" and hay:
                raise ValueError(f"un documento aprobado no puede traer problemas ({documento})")
            if veredicto == "corregir" and not hay:
                raise ValueError(f"«corregir» exige al menos un problema ({documento})")
        return self


def sin_carta(salida: SalidaJuezCandidatura) -> SalidaJuezCandidatura:
    """Al juzgar solo un CV (un CV base) no hay carta: su veredicto es «aprobado» y no trae problemas."""
    return SalidaJuezCandidatura(
        veredicto_cv=salida.veredicto_cv, veredicto_carta="aprobado",
        problemas=[p for p in salida.problemas if p.documento == "cv"],
        preguntas=[p for p in salida.preguntas if p.documento == "cv"],
        instrucciones_embebidas=salida.instrucciones_embebidas)
