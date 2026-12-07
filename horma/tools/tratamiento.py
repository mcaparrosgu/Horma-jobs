"""Tratamiento de la carta y si la oferta quiere carta (RF-13.9, RF-13.12; S6). Código puro."""

import re

from horma.tools.rubrica_cv import _plano

_TUTEA = re.compile(
    r"\b(te ofrecemos|unete|buscas|tu equipo|tu carrera|tu candidatura|tienes|eres|sabes|"
    r"te encantara|formaras parte)\b"
)
_USTED = re.compile(r"\b(le ofrecemos|usted|se incorporara|su candidatura|su curriculum|enviar su)\b")
_SIN_CARTA = re.compile(
    r"\b(sin carta de presentacion|no es necesaria carta|no se requiere carta|"
    r"no envies carta|no hace falta carta|no adjuntes carta|sin carta)\b"
)
_CON_CARTA = re.compile(
    r"\b(carta de presentacion obligatoria|adjunta (tu |una )?carta|envia (tu |una )?carta)\b"
)


def tratamiento(oferta: str, registro_sector: str = "usted") -> str:
    """«tu» si la oferta tutea; si usa «usted», «usted»; si no se nota, el registro del sector."""
    plano = _plano(oferta)
    tutea, usted = len(_TUTEA.findall(plano)), len(_USTED.findall(plano))
    if tutea > usted:
        return "tu"
    if usted > tutea:
        return "usted"
    return registro_sector


def pide_carta(oferta: str) -> bool:
    """Falso solo si la oferta dice que no la quiere (RF-13.12); si dice las dos cosas, gana pedirla."""
    plano = _plano(oferta)
    return bool(_CON_CARTA.search(plano)) or not _SIN_CARTA.search(plano)


_FORMALES = frozenset({"administracion_publica", "finanzas_seguros", "servicios_profesionales", "sanidad",
                       "educacion"})


def registro_del_sector(sector: str) -> str:
    """«usted» en los sectores formales (administración, finanzas, servicios profesionales…); «tu» en el resto."""
    return "usted" if sector in _FORMALES else "tu"


def tratamiento_de_la_carta(oferta: str, sector: str, registro_guia: str | None = None) -> str:
    """Lo decide el código (RF-13.9): la guía de estilo de la usuaria manda si es formal o cercana; si no, la
    oferta; y si la oferta no se nota, el sector."""
    if registro_guia == "formal":
        return "usted"
    if registro_guia == "cercano":
        return "tu"
    return tratamiento(oferta, registro_del_sector(sector))
