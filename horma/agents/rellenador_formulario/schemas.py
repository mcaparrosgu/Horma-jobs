from typing import Literal

from pydantic import BaseModel, Field


class PreguntaFormulario(BaseModel):
    id: str
    etiqueta: str = Field(description="La pregunta de la empresa, tal como sale en su formulario: no fiable.")
    tipo: str
    obligatorio: bool = False
    opciones: list[str] = Field(default_factory=list)


class RespuestaGuardada(BaseModel):
    pregunta: str
    respuesta: str


class EntradaRellenador(BaseModel):
    preguntas: list[PreguntaFormulario]
    cv_completo: str = Field(description="Su CV maestro, sin nombre ni contacto: no fiable.")
    respuestas: list[RespuestaGuardada] = Field(
        default_factory=list, description="Sus respuestas guardadas; vacío si no quiere reutilizarlas.")


class Propuesta(BaseModel):
    campo: str = Field(description="El `id` de la pregunta.")
    valor: str | None = Field(default=None, description="La respuesta; null si no consta.")
    fuente: Literal["perfil", "guardada"] | None = None
    cita: str | None = Field(
        default=None, description="Fragmento literal del CV o de la respuesta guardada que lo demuestra.")


class SalidaRellenador(BaseModel):
    respuestas: list[Propuesta] = Field(default_factory=list)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
