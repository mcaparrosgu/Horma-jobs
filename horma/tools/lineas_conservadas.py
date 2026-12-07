"""¿Se conservaron las líneas de las descripciones? (spec 013, RF-13.33). Código puro, para el eval `perfil`.

Las viñetas de la sección de experiencia del CV tienen que estar enteras en alguna descripción del perfil;
el extractor no las recorta ni las resume."""
import re

_VIÑETA = re.compile(r"^\s*[-*•·▪–]\s+(.*\S)\s*$")
_CABECERA = re.compile(r"^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ /&·-]{3,}$")
_EXPERIENCIA = re.compile(r"experiencia|trayectoria|empleo", re.IGNORECASE)


def _plano(texto: str) -> str:
    return " ".join(texto.casefold().split())


def lineas_del_cv(texto: str) -> list[str]:
    """Las viñetas de la sección de experiencia: de su cabecera a la siguiente cabecera en mayúsculas."""
    dentro, salida = False, []
    for linea in texto.splitlines():
        if _CABECERA.match(linea.strip()):
            dentro = bool(_EXPERIENCIA.search(linea))
            continue
        m = _VIÑETA.match(linea)
        if dentro and m:
            salida.append(m.group(1))
    return salida


def lineas_perdidas(textos: list[str], perfil: dict) -> list[str]:
    """Las viñetas de los CV que no aparecen enteras en las descripciones del perfil."""
    descripciones = _plano(" ".join(x.get("descripcion") or "" for x in perfil.get("experiencias") or []))
    return [linea for t in textos for linea in lineas_del_cv(t) if _plano(linea) not in descripciones]
