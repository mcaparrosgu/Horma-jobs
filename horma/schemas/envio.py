"""El formulario de un portal y lo que Horma pone en él (spec 011, RF-11.6 a 11.9)."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# El portal de mentira. `.prueba` no resuelve: aunque algo saltara el guardia, no saldría de la máquina.
PORTAL = "http://portal.prueba/_portal-prueba/"
# Dónde vive la copia de cada portal dentro del portal de prueba (RF-11.38); la variante va detrás.
COPIAS = {"mentira": "", "teamtailor": "teamtailor/"}


def portal_de_url(url: str) -> str:
    """De qué portal es una dirección del portal de prueba."""
    return "teamtailor" if url.startswith(PORTAL + COPIAS["teamtailor"]) else "mentira"


TipoCampo = Literal["texto", "texto_largo", "correo", "telefono", "fecha", "seleccion", "si_no", "casilla",
                    "archivo"]
# Un campo que el adaptador reconoce por su nombre interno, sin mirar la etiqueta (RF-11.39).
Fijo = Literal["nombre_pila", "apellidos", "correo", "telefono", "ciudad", "cv", "carta", "carta_texto"]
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
    fijo: Fijo | None = None


class Formulario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portal: str
    campos: list[Campo]
    captcha: bool = False
    sin_soporte: bool = Field(default=False, description="Pide algo obligatorio que Horma no sabe rellenar.")


class Respuesta(BaseModel):
    """Un campo resuelto. `valor` None: se deja en blanco."""
    model_config = ConfigDict(extra="forbid")

    campo: str
    etiqueta: str | None = Field(default=None, description="La pregunta, para el registro (RF-11.13).")
    valor: str | None = None
    origen: Origen | None = None
    enlace: str | None = None
    dato: str | None = Field(default=None, description="Cuál de los de RF-11.9, si el origen es «datos».")


class Pausa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campo: str
    etiqueta: str
    motivo: Motivo
    tipo: TipoCampo = "texto"
    opciones: list[str] = Field(default_factory=list)
    enlace: str | None = None


# El estado de un envío (D-004) y sus pasos legales. Desde `enviando` no se vuelve atrás: nunca dos veces.
_ANTES = {"cancelada", "enviala_tu"}
TRANSICIONES: dict[str, set[str]] = {
    "preparando": {"pendiente_de_ti", "en_tanda", *_ANTES},
    "pendiente_de_ti": {"preparando", "en_tanda", *_ANTES},
    "en_tanda": {"preparando", "pendiente_de_ti", "enviando", *_ANTES},
    "enviando": {"enviada", "sin_confirmar", "fallida"},
    "sin_confirmar": {"enviada"},
    "enviada": set(), "fallida": set(), "cancelada": set(), "enviala_tu": set(),
}


class EnvioIlegal(Exception):
    """Ese cambio de estado no existe."""


def transicion_envio(de: str, a: str) -> str:
    if a not in TRANSICIONES.get(de, set()):
        raise EnvioIlegal(f"No se puede pasar de «{de}» a «{a}»")
    return a
