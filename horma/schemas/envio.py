"""El formulario de un portal y lo que Horma pone en él (spec 011, RF-11.6 a 11.9)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TipoCampo = Literal["texto", "texto_largo", "correo", "telefono", "fecha", "seleccion", "si_no", "casilla",
                    "archivo"]
# De dónde sale cada valor: sin origen no se escribe nada.
Origen = Literal["contacto", "direccion", "documento", "regla", "permiso", "datos", "guardada", "perfil",
                 "tuya"]
# Por qué se para el envío; cada una es una fila de «Pendientes de ti».
Motivo = Literal["pregunta", "declaracion", "consentimiento", "delicada", "dato", "eliminatorio", "captcha",
                 "portal", "aviso"]


class Campo(BaseModel):
    """Lo que devuelve el adaptador de un portal (RF-11.6). La etiqueta es contenido no fiable (RT-07)."""
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=120)
    etiqueta: str = Field(max_length=1000)
    tipo: TipoCampo
    obligatorio: bool = False
    opciones: list[str] = Field(default_factory=list)
    enlace: str | None = Field(default=None, description="La política que enlaza una casilla.")


class Formulario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portal: str
    campos: list[Campo]


class Respuesta(BaseModel):
    """Un campo resuelto. `valor` None: se deja en blanco."""
    model_config = ConfigDict(extra="forbid")

    campo: str
    valor: str | None = None
    origen: Origen | None = None
    enlace: str | None = None


class Pausa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campo: str
    etiqueta: str
    motivo: Motivo
    tipo: TipoCampo = "texto"
    opciones: list[str] = Field(default_factory=list)
    enlace: str | None = None
