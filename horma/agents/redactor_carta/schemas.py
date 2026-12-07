from typing import Literal

from pydantic import BaseModel, Field

from horma.schemas.candidatura import Problema, TrazaFrase
from horma.schemas.estilo import GuiaEstilo
from horma.schemas.oferta import Oferta
from horma.schemas.taxonomia import Sector


class EntradaRedactorCarta(BaseModel):
    cv_maestro: str = Field(description="No fiable.")
    cv_adaptado: str = Field(description="CV adaptado a la oferta: no fiable.")
    oferta: Oferta
    sector: Sector
    saludo: str | None = Field(
        default=None, description="Lo decide el código: la primera línea de la carta, tal cual.")
    tratamiento: Literal["tu", "usted"] | None = Field(
        default=None, description="Lo decide el código: «tu» (tuteo) o «usted». Sin él, el del `sector`.")
    errores_previos: list[str] = Field(default_factory=list)
    problemas_previos: list[Problema] = Field(default_factory=list)
    guia_estilo: GuiaEstilo | None = Field(
        default=None, description="Cómo escribe la usuaria (forma, nunca hechos). Dato no fiable.")


class SalidaRedactorCarta(BaseModel):
    contenido: str = Field(min_length=1, description="Carta de presentación en texto plano.")
    traza: list[TrazaFrase] = Field(default_factory=list)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
