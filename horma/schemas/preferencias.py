"""Preferencias de búsqueda: los filtros de la usuaria (RF-2.8, RF-2.8b).

Puestos, países, idiomas y sector llegan marcados desde el CV; contrato, remoto, nivel, sueldo mínimo
y salario publicado los marca ella. Un grupo vacío no filtra (P1). `origen` dice, por grupo, quién lo
rellenó. El sueldo mínimo es en euros brutos al año (P17)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from horma.schemas.filtros import Contrato, Idioma, Jornada, Pais
from horma.schemas.taxonomia import Familia, Nivel, Sector
from horma.tools import lugar

MAX_TERMINOS = 50
MAX_LARGO_TERMINO = 80
MAX_LUGARES = 20
OrigenGrupo = Literal["cv", "usuaria"]
# Grupos de casillas y campos que cuentan como «escritos por ella» al cambiarlos.
GRUPOS_CON_ORIGEN = ("familias", "puestos", "sectores", "contratos", "jornadas", "solo_contrato_dicho",
                     "solo_jornada_dicha", "niveles", "paises",
                     "idiomas", "solo_remoto", "solo_salario", "sueldo_minimo", "lugares")


def _sin_duplicados(v: list) -> list:
    return list(dict.fromkeys(v))


class LugarPreferido(BaseModel):
    """Un lugar de «Qué buscas» (RF-14.31): el nombre que ve ella, su tipo y su código (INE o país)."""

    model_config = ConfigDict(extra="forbid")

    texto: str = Field(min_length=1, max_length=120)
    tipo: Literal["municipio", "comarca", "provincia", "comunidad", "pais", "remoto"]
    codigo: str | None = None

    @model_validator(mode="after")
    def _que_exista(self):
        if not lugar.es_valido(self.tipo, self.codigo):
            raise ValueError("lugar desconocido: elige uno de los que propone Horma")
        return self


class PuestoSugerido(BaseModel):
    """Un puesto propuesto desde el CV con el dato del perfil que lo justifica (RF-9.3)."""

    model_config = ConfigDict(extra="forbid")

    titulo: str = Field(min_length=1)
    dato: str = Field(min_length=1)
    # Spec 012 (RF-12.10): 1 «lo has sido», 2 «afín». Los guardados sin nivel son de nivel 2.
    nivel: Literal[1, 2] = 2
    tipo_dato: Literal["puesto", "titulacion", "certificacion"] | None = None
    marcado: bool = Field(default=False, description="Llega marcado en «Qué buscas» (RF-12.6, RF-12.7).")


class Preferencias(BaseModel):
    model_config = ConfigDict(extra="forbid")

    familias: list[Familia] = Field(default_factory=list, description="Puestos (familias de la taxonomía).")
    puestos: list[str] = Field(default_factory=list, description="Títulos de puesto marcados (RF-9.3b).")
    puestos_sugeridos: list[PuestoSugerido] = Field(default_factory=list)
    # Puesto → otras formas que dio el modelo (RF-12.4c); solo las escribe el worker.
    sinonimos: dict[str, list[str]] = Field(default_factory=dict)
    excluidos: list[str] = Field(default_factory=list, description="Términos que sacan una oferta.")
    sectores: list[Sector] = Field(default_factory=list)
    contratos: list[Contrato] = Field(default_factory=list)
    jornadas: list[Jornada] = Field(default_factory=list)
    niveles: list[Nivel] = Field(default_factory=list)
    paises: list[Pais] = Field(default_factory=list)
    idiomas: list[Idioma] = Field(default_factory=list)
    lugares: list[LugarPreferido] = Field(default_factory=list, max_length=MAX_LUGARES,
                                          description="Casa con cualquiera de ellos (RF-14.33).")
    solo_contrato_dicho: bool = Field(default=False, description="Solo las que lo dicen (RF-14.41).")
    solo_jornada_dicha: bool = False
    solo_remoto: bool = False
    solo_salario: bool = False
    sueldo_minimo: float | None = Field(default=None, ge=0, description="Euros brutos al año.")
    incluir_propias: bool = Field(default=True, description="Las que añade ella se ven siempre (RF-10.6g).")
    orden: Literal["recientes", "compatibles"] = "compatibles"
    rango_min: int = Field(default=40, ge=0, le=100)
    rango_max: int = Field(default=100, ge=0, le=100)
    origen: dict[str, OrigenGrupo] = Field(default_factory=dict)

    @field_validator("puestos", "excluidos")
    @classmethod
    def _terminos(cls, v: list[str]) -> list[str]:
        limpios = list(dict.fromkeys(" ".join(t.split()) for t in v if t and t.strip()))
        if len(limpios) > MAX_TERMINOS or any(len(t) > MAX_LARGO_TERMINO for t in limpios):
            raise ValueError(f"como mucho {MAX_TERMINOS} términos de {MAX_LARGO_TERMINO} caracteres")
        return limpios

    @field_validator("familias", "puestos", "excluidos", "sectores", "contratos", "jornadas", "niveles",
                     "paises", "idiomas")
    @classmethod
    def _unicos(cls, v: list) -> list:
        return _sin_duplicados(v)

    @field_validator("lugares")
    @classmethod
    def _lugares_unicos(cls, v: list[LugarPreferido]) -> list[LugarPreferido]:
        vistos, unicos = set(), []
        for sitio in v:
            if (sitio.tipo, sitio.codigo) not in vistos:
                vistos.add((sitio.tipo, sitio.codigo))
                unicos.append(sitio)
        return unicos

    @model_validator(mode="after")
    def _rango_coherente(self):
        if self.rango_min > self.rango_max:
            raise ValueError("el rango mínimo no puede superar al máximo")
        return self
