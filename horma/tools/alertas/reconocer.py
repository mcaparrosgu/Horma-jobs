"""Reconocer una alerta de empleo por código (spec 011, RF-11.36): el dominio del remitente es el de un
portal con lector activo y SES da su DMARC por bueno (DKIM o SPF alineados con ese dominio). Sin red, base
ni modelo.

Solo vale el primer `Authentication-Results`, el que SES antepone: lo que traiga el correo detrás lo puede
escribir cualquiera."""
import re

from horma.tools.alertas import LECTORES

DOMINIOS = {"indeed": "indeed.com", "infojobs": "infojobs.net", "linkedin": "linkedin.com"}
_DMARC = re.compile(r"\bdmarc=pass\b", re.I)
_DE = re.compile(r"\bheader\.from=([^\s;]+)", re.I)


def _es_de(dominio: str, base: str) -> bool:
    dominio = dominio.casefold()
    return dominio == base or dominio.endswith("." + base)


def reconocer(remitente: str, autenticacion: str, activos=None) -> str | None:
    """El portal de la alerta, o None si no lo es (entonces sigue RF-11.19)."""
    activos = LECTORES if activos is None else activos
    if "@" not in remitente or not autenticacion.casefold().startswith("amazonses.com"):
        return None
    dominio = remitente.rsplit("@", 1)[1].strip(" >")
    firma = _DE.search(autenticacion)
    if not _DMARC.search(autenticacion) or not firma:
        return None
    for portal, base in DOMINIOS.items():
        if portal in activos and _es_de(dominio, base) and _es_de(firma.group(1), base):
            return portal
    return None
