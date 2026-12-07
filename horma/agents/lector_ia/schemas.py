from pydantic import BaseModel, Field

from horma.schemas.oferta import Oferta

MIN_CRITERIOS = 4
MAX_CRITERIOS = 6


class EntradaLectorIa(BaseModel):
    """Solo el CV adaptado y lo que pide la oferta (RF-13.14, S7): ni nombre, ni contacto, ni perfil."""

    cv: str = Field(description="CV adaptado en Markdown: contenido no fiable.")
    titulo: str
    requisitos: list[str] = Field(default_factory=list)
    idiomas: list[str] = Field(default_factory=list)
    stack: list[str] = Field(default_factory=list)

    @classmethod
    def de(cls, cv: str, oferta: Oferta) -> "EntradaLectorIa":
        return cls(cv=cv, titulo=oferta.titulo, requisitos=oferta.requisitos, idiomas=oferta.idiomas,
                   stack=oferta.taxonomia.stack)


class Criterio(BaseModel):
    criterio: str = Field(min_length=1, description="Lo que pide la oferta.")
    muestra: bool = Field(description="¿El CV lo muestra?")
    cita: str = Field(default="", description="Cita LITERAL del CV; vacía si no lo muestra.")


class SalidaLectorIa(BaseModel):
    criterios: list[Criterio] = Field(min_length=MIN_CRITERIOS, max_length=MAX_CRITERIOS)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
