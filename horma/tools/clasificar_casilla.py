"""Qué es una casilla de un formulario (spec 011, RF-11.8; F9-D2). Código puro, español e inglés.

Solo el «acuse» (confirmar que ha leído un aviso de privacidad) lo marca Horma. Ante la duda,
«consentimiento»: el envío se para y decide ella."""
import re
from typing import Literal

from horma.tools.preguntas_entrevista import _plano

Casilla = Literal["acuse", "consentimiento", "declaracion"]

_DECLARACION = re.compile(
    r"personalmente|\bdeclar[oa]\b|\bcertific[oa]\b|\bjuro\b|\bveraz|\bveracidad|informacion (?:es )?"
    r"(?:cierta|correcta)|\bhe revisado\b|inteligencia artificial|sin ayuda"
    r"|\bi (?:certify|declare|attest|affirm)\b|\bpersonally\b|true and (?:accurate|correct|complete)"
    r"|information .{0,40}(?:accurate|correct|true)|\bi have reviewed\b|artificial intelligence")
_CONSENTIMIENTO = re.compile(
    r"\bconsient|\bconsentimiento\b|\bautorizo\b|newsletter|boletin|comunicaciones|marketing|publicidad"
    r"|futur[oa]s|otras (?:ofertas|vacantes|oportunidades|empresas)|bolsa de|\bcesion\b|\bceder|terceros"
    r"|\bconserv|\bguarden?\b|whatsapp|\bsms\b|\bconsent\b|\bauthori[sz]e\b|future|talent (?:pool|community)"
    r"|other (?:roles|positions|opportunities|companies)|third part|\bshare\b|\bretain|\bsubscribe|\bkeep my")
_AVISO = re.compile(r"privacidad|proteccion de datos|privacy|data protection")
_LEIDO = re.compile(r"\bleido\b|\blei\b|\bacepto\b|enterad[oa]|\bconozco\b"
                    r"|\bread\b|acknowledge|\baccept\b|\bagree\b|understood")


def clasificar(etiqueta: str) -> Casilla:
    texto = _plano(etiqueta)
    if _DECLARACION.search(texto):
        return "declaracion"
    if _CONSENTIMIENTO.search(texto) or not (_AVISO.search(texto) and _LEIDO.search(texto)):
        return "consentimiento"
    return "acuse"


def es_declaracion(etiqueta: str) -> bool:
    """También en una pregunta de sí o no: Horma no declara nada por ella."""
    return bool(_DECLARACION.search(_plano(etiqueta)))
