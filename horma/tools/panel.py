"""Lo que el panel de tres lectores manda a la vuelta única (RF-13.16). Código puro.

Solo vuelve al redactor lo que las fuentes respaldan: un criterio que el `lector-ia` no ve en el CV pero
que el perfil sí tiene, y una pregunta de la persona de selección en «no». Un criterio que las fuentes no
respaldan es un hueco y NUNCA se pide añadirlo.
"""

import re

from horma.agents.juez_candidatura.schemas import TEXTO_PREGUNTA
from horma.tools.eliminatorios import consta, texto_del_perfil
from horma.tools.rubrica_cv import _plano


def criterios_con_respaldo(lectura: list[dict], fuentes: list[str]) -> list[dict]:
    """Los criterios que el CV no muestra y las fuentes sí respaldan."""
    texto = texto_del_perfil(None, " ".join(f for f in fuentes if f))
    return [c for c in lectura if not c["muestra"] and consta(c["criterio"], texto)]


# Números escritos que cuentan como cifra; «un» y «una» son artículos y no cuentan.
_NUMEROS = {palabra: str(n) for n, palabra in enumerate(
    "dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince".split(), start=2)}
_NUMEROS |= {"veinte": "20", "veinticinco": "25", "treinta": "30", "cuarenta": "40", "cincuenta": "50",
             "sesenta": "60", "setenta": "70", "ochenta": "80", "noventa": "90", "cien": "100",
             "doscientos": "200", "doscientas": "200", "quinientos": "500", "quinientas": "500",
             "mil": "1000"}


def _puestos(cv: str) -> list[tuple[set[str], str]]:
    """(partes de la cabecera, cuerpo) de cada puesto de la sección Experiencia."""
    puestos: list[tuple[set[str], list[str]]] = []
    dentro = False
    for linea in cv.splitlines():
        if linea.lstrip().startswith("##"):
            dentro = _plano(linea).strip("# ").startswith("experiencia")
        elif dentro and (" · " in linea or linea.lstrip().startswith("**")):
            partes = _plano(linea.replace("**", "")).split(" · ")
            puestos.append(({x.strip() for x in partes if x.strip() and not re.search(r"\d{4}", x)}, []))
        elif dentro and puestos:
            puestos[-1][1].append(linea)
    return [(partes, "\n".join(cuerpo)) for partes, cuerpo in puestos]


def _cifras(texto: str) -> set[str]:
    palabras = re.findall(r"\d+(?:[.,]\d+)*|[^\W\d_]+", _plano(texto))
    return {_NUMEROS.get(p, p) for p in palabras
            if (p[0].isdigit() and not re.fullmatch(r"(?:19|20)\d{2}", p)) or p in _NUMEROS}


def e2_con_cifra(cv: str, maestro: str) -> bool:
    """¿Tienen las fuentes de los dos puestos más recientes del CV una cifra que el CV no use? (RF-17.34)"""
    del_maestro = _puestos(maestro)
    for partes, cuerpo in _puestos(cv)[:2]:
        suyo = max(del_maestro, key=lambda m: len(m[0] & partes), default=None)
        if suyo and suyo[0] & partes and _cifras(suyo[1]) - _cifras(cuerpo):
            return True
    return False


def pistas(lectura: list[dict], preguntas: list[dict], fuentes: list[str], cv: str = "",
           maestro: str = "") -> dict[str, list[str]]:
    del_lector = [f"El lector automático no encuentra prueba de «{c['criterio']}» en el CV, "
                  "y tu perfil lo respalda: "
          "escríbelo con las mismas palabras de tu perfil." for c in criterios_con_respaldo(lectura, fuentes)]
    de = {"cv": [], "carta": []}
    for p in preguntas:
        if p["id"] == "E2" and not e2_con_cifra(cv, maestro):
            continue   # sin cifra que dar: se queda en «Cómo lo leerán», para que ella la añada
        if p["respuesta"] == "no":
            doc = "cv" if p["id"] in ("E1", "E2", "E3", "E4", "E5") else "carta"
            motivo = f" {p['motivo']}" if p.get("motivo") else ""
            de[doc].append(f"La persona que selecciona responde «no» a «{TEXTO_PREGUNTA[p['id']]}».{motivo} "
                           "Arréglalo solo con lo que dicen tus fuentes; si no hay de dónde sacarlo, déjalo.")
    return {"cv": [*del_lector, *de["cv"]], "carta": de["carta"]}
