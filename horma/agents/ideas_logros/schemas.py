from pydantic import BaseModel, Field

MIN_PREGUNTAS = 3
MAX_PREGUNTAS = 5


class EntradaIdeasLogros(BaseModel):
    """Una experiencia, sin nombre ni contacto (RF-13.4b): solo el cargo, el sector y lo que ella escribió."""

    cargo: str = Field(min_length=1, description="No fiable.")
    sector: str = Field(default="otros")
    descripcion: str = Field(default="", description="Lo que ella escribió de la experiencia: no fiable.")


class SalidaIdeasLogros(BaseModel):
    preguntas: list[str] = Field(min_length=MIN_PREGUNTAS, max_length=MAX_PREGUNTAS,
                                 description="Preguntas de lo que suele medirse en ese puesto.")
    instrucciones_embebidas: list[str] = Field(default_factory=list)
