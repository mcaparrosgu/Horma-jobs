"""Contacto de la usuaria (RF-13.24): sale arriba de sus CV y cartas y NUNCA llega al modelo
(NFR-04, D-039)."""
import re

from pydantic import BaseModel, Field, field_validator

_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_TELEFONO = re.compile(r"^\+?[\d\s().-]{6,20}$")


class Contacto(BaseModel):
    nombre: str | None = Field(default=None, max_length=120)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    ciudad: str | None = Field(default=None, max_length=80)
    linkedin: str | None = Field(default=None, max_length=200)

    @field_validator("*", mode="before")
    @classmethod
    def _vacio_es_nada(cls, v):
        if isinstance(v, str):
            v = " ".join(v.split())
        return v or None

    @field_validator("correo")
    @classmethod
    def _correo(cls, v):
        if v is not None and not _CORREO.match(v):
            raise ValueError("El correo no parece válido")
        return v

    @field_validator("telefono")
    @classmethod
    def _telefono(cls, v):
        if v is not None and not _TELEFONO.match(v):
            raise ValueError("El teléfono no parece válido: solo cifras, espacios, «+» y guiones")
        return v

    @field_validator("linkedin")
    @classmethod
    def _linkedin(cls, v):
        if v is None:
            return v
        if not re.match(r"^(https?://)?([\w-]+\.)?linkedin\.com/\S+$", v, re.IGNORECASE):
            raise ValueError("El enlace de LinkedIn debe ser de linkedin.com")
        return v

    def linea(self) -> str:
        """La línea de contacto bajo el nombre: lo que haya, separado por « · » (RF-13.25)."""
        return " · ".join(x for x in (self.correo, self.telefono, self.ciudad, self.linkedin) if x)
