"""Huella blanda de una oferta (RF-14.13, D-247): empresa + título + municipio, normalizados. Sin red ni
modelo. Dos ofertas con la misma huella son probablemente la misma vacante publicada en dos sitios."""
import hashlib
import re
import unicodedata

# Quién manda cuando dos ofertas coinciden: la fuente directa, luego el portal y al final el agregador.
RANGO = {"directa": 0, "portal": 1, "agregador": 2}
_FORMA_JURIDICA = re.compile(r"\s(?:s l u|s l|s a u|s a|s l l|slu|sau|sll|sl|sa)$")


def _normal(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _titulo(texto: str) -> str:
    t = re.sub(r"\([^)]*\)", " ", texto)          # «(H/M)», «(Madrid)»
    t = re.sub(r"(?<=\w)/\w{1,2}\b", "", t)       # «Dependiente/a»
    return _normal(t)


def _empresa(texto: str) -> str:
    e = _normal(texto)
    while (nuevo := _FORMA_JURIDICA.sub("", e)) != e:
        e = nuevo
    return e


def clave(texto: str, municipio_ine: str | None) -> str | None:
    """None si falta la empresa, el título o el municipio: entonces no se aplica (RF-14.13)."""
    cabecera = texto.partition("\n\n")[0].split("\n")
    titulo = _titulo(cabecera[0])
    empresa = next((_empresa(ln[len("Empresa: "):]) for ln in cabecera[1:] if ln.startswith("Empresa: ")), "")
    if not (titulo and empresa and municipio_ine):
        return None
    return hashlib.sha256(f"{empresa}|{titulo}|{municipio_ine}".encode()).hexdigest()
