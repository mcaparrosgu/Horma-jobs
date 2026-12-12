from typing import Literal

from pydantic import BaseModel, Field

from horma.schemas.candidatura import TrazaFrase
from horma.schemas.estilo import GuiaEstilo


class TrozoARetocar(BaseModel):
    id: str = Field(min_length=1)
    documento: Literal["cv", "carta"]
    alcance: Literal["frase", "bloque"]
    texto: str = Field(min_length=1, description="El trozo que falla, tal cual está: no fiable.")
    anterior: str = Field(default="", description="La frase o línea de antes; no se cambia.")
    siguiente: str = Field(default="", description="La frase o línea de después; no se cambia.")
    citas: list[str] = Field(default_factory=list, description="Las citas de su traza: no fiables.")
    respaldo: list[str] = Field(
        default_factory=list, description="Líneas de las fuentes que respaldan lo que se pide: no fiables.")
    reglas: list[str] = Field(min_length=1, description="Cada regla que falla, con su motivo.")


class EntradaRetocador(BaseModel):
    trozos: list[TrozoARetocar] = Field(min_length=1)
    tratamiento: Literal["tu", "usted"] | None = Field(default=None, description="El de la carta.")
    guia_estilo: GuiaEstilo | None = Field(
        default=None, description="Cómo escribe la usuaria (forma, nunca hechos). Dato no fiable.")


class TrozoRetocado(BaseModel):
    id: str = Field(min_length=1)
    texto: str = Field(min_length=1, description="El trozo reescrito; si no hay arreglo, el original.")
    traza: list[TrazaFrase] = Field(
        default_factory=list, description="Una entrada por frase o línea del texto, con citas literales.")
    sin_arreglo: str = Field(default="", description="Motivo si las fuentes no dan con qué arreglarlo.")


class SalidaRetocador(BaseModel):
    trozos: list[TrozoRetocado] = Field(min_length=1)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
