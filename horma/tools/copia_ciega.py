"""Construye la copia ciega de un perfil (spec 012, RF-12.30; D-043 a D-051). Código puro, sin modelo.

En todo texto se borran los correos, las URL y los teléfonos (el nombre ya no está en el perfil: lo tapa la
puerta única, spec 015), y las palabras del
léxico pasan a la forma de la copia. Las fechas no cambian (D-044) y el perfil no se toca."""
import re

from horma.schemas.perfil import Perfil
from horma.schemas.perfil_ciego import PerfilCiego
from horma.tools.datos_delicados import sin_numeros
from horma.tools.lexico_genero import a_copia

_CONTACTO = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"                                  # correo
    r"|\b(?:https?://|www\.)[^\s,;)]+"                               # URL
    r"|\b(?:[\w-]+\.)+[a-z]{2,}/[^\s,;)]*"                           # dominio con ruta
    r"|\b(?:[a-z0-9-]+\.)+(?:com|es|org|cat|eu)\b"                   # dominio suelto
    r"|(?<![\w.,-])(?:\+\d{1,3}[\s.-]?\d(?:[\s.-]?\d){7,11}"         # teléfono con prefijo
    r"|[6789]\d{2}(?:[\s.-]?\d){6})(?![\w-])")                       # teléfono de nueve cifras
# (sección, campo) → es un oficio o un estudio: cuenta la primera palabra.
_TITULOS = {("experiencias", "puesto"), ("formacion", "titulo"), ("certificaciones", "nombre")}
_SIN_TOCAR = {"inicio", "fin", "fecha", "idioma"}


def _texto(valor: str, titulo: bool) -> str:
    limpio = _CONTACTO.sub("", valor)
    if limpio != valor:  # lo borrado no deja huecos que distingan a dos gemelas
        limpio = re.sub(r"\(\s*[,;\s]*\)", "", limpio)
        limpio = re.sub(r"\s+([,;:.)])", r"\1", re.sub(r"\s{2,}", " ", limpio))
        limpio = re.sub(r"^[\s,;:.-]+", "", limpio).strip()
    return a_copia(sin_numeros(limpio), titulo=titulo)   # el número del nombre con permiso no dice nada


def copia_ciega(perfil: Perfil, *, con_taxonomia: bool = False) -> PerfilCiego:
    datos = perfil.model_dump(mode="json")
    copia: dict = {}
    for seccion, definicion in PerfilCiego.model_fields.items():
        if seccion == "taxonomia":
            continue
        modelo = definicion.annotation.__args__[0]
        copia[seccion] = [{
            campo: x[campo] if x[campo] is None or campo in _SIN_TOCAR
            else _texto(x[campo], (seccion, campo) in _TITULOS)
            for campo in modelo.model_fields
        } for x in datos[seccion]]
    if con_taxonomia:
        copia["taxonomia"] = datos["taxonomia"]
    return PerfilCiego.model_validate(copia)
