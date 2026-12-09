from pydantic import BaseModel, Field


class CandidataEntrevista(BaseModel):
    """Una pregunta del catálogo que el agente puede elegir (RF-16.7). El código ya quitó las respondidas,
    las de hueco y, con el ajuste apagado, las incómodas."""

    n: int
    texto: str
    tipos: list[str] = Field(default_factory=list)
    etiquetas: list[str] = Field(default_factory=list)
    parte: int = 1


class ExperienciaEntrevista(BaseModel):
    indice: int = Field(description="Posición en esta lista; el agente la cita para unir una pregunta.")
    puesto: str
    empresa: str | None = None
    sin_cifras: bool = False


class EntradaEntrevistador(BaseModel):
    cv_completo: str = Field(description="El CV maestro, sin nombre ni contacto: no fiable.")
    experiencias: list[ExperienciaEntrevista] = Field(default_factory=list)
    candidatas: list[CandidataEntrevista]
    cuantas: int = Field(ge=1, description="Cuántas preguntas elegir.")


class PreguntaElegida(BaseModel):
    n: int = Field(description="Número de la pregunta en el catálogo.")
    texto: str = Field(description="La pregunta, con datos del CV si hace falta.")
    experiencia: int | None = Field(default=None, description="Índice de la experiencia a la que se refiere.")


class SalidaEntrevistador(BaseModel):
    preguntas: list[PreguntaElegida] = Field(default_factory=list)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
