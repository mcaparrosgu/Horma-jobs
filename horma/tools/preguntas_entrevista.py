"""Preguntas de la entrevista (spec 016, RF-16.5 a 16.10). Código puro: elige lo que le toca al agente,
escribe las preguntas de hueco y comprueba lo que devuelve el modelo, que solo propone números del
catálogo (RF-16.8)."""
import re
import unicodedata

from horma.tools.catalogo_entrevista import cargar
from horma.tools.detectar_huecos import _largo

INICIAL = (10, 12)        # preguntas de la entrevista inicial (RF-16.5)
SEGUIMIENTO = (3, 5)      # las de «Responder N preguntas más» (RF-16.10)
MAX_HUECOS = 3
MAX_DILEMAS = 1
MAX_INCOMODAS = 2
# Palabras del art. 9 del RGPD (y edad) que una pregunta del agente no puede llevar (RF-16.8).
_ART9 = re.compile(
    r"\b(?:edad|salud|enfermedad\w*|discapacidad|religi\w+|creencias?|sindic\w+|afiliaci\w+|ideolog\w+"
    r"|orientaci[oó]n sexual|embaraz\w+|hij[oa]s?|estado civil|nacionalidad|etnia|raza|origen [eé]tnico)\b",
    re.IGNORECASE)


def _plano(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").casefold().split())


def _preguntas() -> list[dict]:
    return cargar()["preguntas"]


def _es_de_hueco(p: dict) -> bool:
    return "{desde}" in p["texto"]


def candidatas(respondidas: set[int], incomodas: bool) -> list[dict]:
    """Lo que el agente puede elegir: sin las respondidas o declinadas (RF-16.9), sin las de hueco (las
    escribe el código) y, con «Incluir preguntas difíciles» apagado, sin las incómodas (RF-16.7b)."""
    return [p for p in _preguntas() if p["n"] not in respondidas and not _es_de_hueco(p)
            and (incomodas or "incómoda" not in p["tipos"])]


def preguntas_de_hueco(huecos: list[dict], ya_preguntados: set[str]) -> list[dict]:
    """Una pregunta por hueco (los tres más recientes que no se preguntaron), cada una con una redacción
    distinta del catálogo y con sus fechas (RF-16.6). `huecos`: `{clave, inicio, fin}` con fechas AAAA-MM."""
    plantillas = [p for p in _preguntas() if _es_de_hueco(p)]
    nuevos = sorted((h for h in huecos if h["clave"] not in ya_preguntados),
                    key=lambda h: h["fin"], reverse=True)
    salida = []
    for hueco, p in zip(nuevos[:MAX_HUECOS], plantillas, strict=False):
        texto = (p["texto"].replace("{desde}", _largo(hueco["inicio"]))
                 .replace("{hasta}", _largo(hueco["fin"])))
        salida.append(_pregunta(p, texto, "hueco", clave=hueco["clave"]))
    return salida


def _pregunta(p: dict, texto: str, origen: str, clave: str | None = None,
              experiencia: str | None = None) -> dict:
    return {"n": p["n"], "texto": texto, "parte": p["parte"], "origen": origen, "clave": clave,
            "experiencia": experiencia, "tipos": list(p["tipos"])}


def _fallan_los_datos(texto: str, original: str, cv: str) -> bool:
    """¿Lleva palabras del art. 9, o una cifra o un nombre propio que no están en el CV ni en la original?"""
    if _ART9.search(_plano(texto)) and not _ART9.search(_plano(original)):
        return True
    conocido = _plano(f"{cv}\n{original}")
    if any(n not in conocido for n in re.findall(r"\d+", texto)):
        return True
    for frase in re.split(r"[¿?.!¡:]\s*", texto):
        palabras = frase.split()
        for palabra in palabras[1:]:   # la primera de cada frase va con mayúscula sin ser un nombre
            limpia = palabra.strip("«»\"'“”,;()")
            if limpia[:1].isupper() and _plano(limpia) not in conocido:
                return True
    return False


def comprobar(elegidas: list, candidatas_: list[dict], cv: str, experiencias: list[dict]) -> list[dict]:
    """Lo que el agente propuso, comprobado (RF-16.8): un número que no se puede elegir se quita; el texto que
    repite otro o lleva datos de más se cambia por el literal del catálogo; los dilemas pasan de uno y las
    incómodas de dos, se quitan. `experiencias`: `{clave, ...}` en el orden que vio el agente."""
    por_n = {p["n"]: p for p in candidatas_}
    vistas: set[int] = set()
    textos: set[str] = set()
    salida: list[dict] = []
    for e in elegidas:
        p = por_n.get(e.n)
        if p is None or e.n in vistas:
            continue
        propio = " ".join(e.texto.split())
        texto = propio if propio and not _fallan_los_datos(propio, p["texto"], cv) else p["texto"]
        if _plano(texto) in textos:
            texto = p["texto"]
        if _plano(texto) in textos:
            continue
        i = e.experiencia
        clave = experiencias[i]["clave"] if i is not None and 0 <= i < len(experiencias) else None
        vistas.add(e.n)
        textos.add(_plano(texto))
        salida.append(_pregunta(p, texto, "agente" if texto != p["texto"] else "catalogo", experiencia=clave))
    return _limitar(salida)


def _limitar(preguntas: list[dict]) -> list[dict]:
    dilemas = incomodas = 0
    salida = []
    for p in preguntas:
        if "dilema" in p["tipos"]:
            dilemas += 1
            if dilemas > MAX_DILEMAS:
                continue
        if "incómoda" in p["tipos"]:
            incomodas += 1
            if incomodas > MAX_INCOMODAS:
                continue
        salida.append(p)
    return salida


def completar(preguntas: list[dict], candidatas_: list[dict], minimo: int, partes: bool) -> list[dict]:
    """Si el agente se quedó corto, el código completa con el literal del catálogo (ni dilemas ni incómodas):
    primero una de cada parte que falte (solo en la inicial) y luego por orden, hasta el mínimo."""
    hechas = {p["n"] for p in preguntas}
    libres = sorted((p for p in candidatas_ if p["n"] not in hechas and "dilema" not in p["tipos"]
                     and "incómoda" not in p["tipos"]), key=lambda p: (p["parte"], p["n"]))
    salida = list(preguntas)
    if partes:
        for parte in (1, 2, 3):
            if not any(p["parte"] == parte for p in salida):
                elegida = next((p for p in libres if p["parte"] == parte), None)
                if elegida:
                    salida.append(_pregunta(elegida, elegida["texto"], "catalogo"))
                    libres.remove(elegida)
    while len(salida) < minimo and libres:
        elegida = libres.pop(0)
        salida.append(_pregunta(elegida, elegida["texto"], "catalogo"))
    return salida


def recortar(preguntas: list[dict], maximo: int) -> list[dict]:
    """Hasta `maximo`: las de hueco no se tocan; se quitan las últimas de la parte con más preguntas."""
    salida = list(preguntas)
    while len(salida) > maximo:
        cuentas: dict[int, int] = {}
        for p in salida:
            if p["origen"] != "hueco":
                cuentas[p["parte"]] = cuentas.get(p["parte"], 0) + 1
        if not cuentas:
            break
        parte = max(cuentas, key=lambda k: (cuentas[k], k))
        i = max(i for i, p in enumerate(salida) if p["parte"] == parte and p["origen"] != "hueco")
        del salida[i]
    return salida


def ordenar(preguntas: list[dict]) -> list[dict]:
    """Por partes; dentro de cada una, primero las de hueco y luego en el orden en que llegaron."""
    return sorted(preguntas, key=lambda p: (p["parte"], p["origen"] != "hueco"))


def novedades(huecos: list[dict], experiencias: list[dict], ya: dict) -> dict:
    """Lo que ninguna entrevista ha preguntado todavía (RF-16.10): huecos, experiencias y experiencias sin
    cifras. `ya`: `{huecos, experiencias, sin_cifras}` con las claves de lo preguntado."""
    return {
        "huecos": [h for h in huecos if h["clave"] not in set(ya.get("huecos", []))],
        "experiencias": [x for x in experiencias if x["clave"] not in set(ya.get("experiencias", []))
                         or (x.get("sin_cifras") and x["clave"] not in set(ya.get("sin_cifras", [])))]}
