"""Mide un CV contra lo que pide una oferta (RF-3.5). Código puro, sin umbral (RF-4.4).

Dos cosas:
1. `errores_ats`: formato compatible con ATS (sin tablas, imágenes ni HTML; encabezados estándar).
2. `medir_ats`: cobertura de las palabras clave de la oferta (sus requisitos y su stack). Una palabra
   clave está presente si todas sus palabras significativas aparecen en el texto (sin tildes ni
   mayúsculas, comparando el comienzo de cada palabra para tolerar género y número). Las ausentes se
   separan en las que tienen origen en las fuentes (el redactor puede añadirlas) y las que no (van a
   `huecos`; nunca se insertan). Un hueco es solo lo que de verdad falta: ver `_respaldada`."""
import re
import unicodedata
from collections.abc import Mapping, Sequence

from horma.tools.comprobaciones import Fallo

_ENCABEZADOS_ATS = ("experiencia", "formacion", "educacion", "idiomas", "habilidades", "competencias",
                    "perfil", "resumen", "certificaciones", "cursos", "contacto",
                    # secciones que el propio CV maestro escribe y que los filtros reconocen (RF-10.16a)
                    "proyectos", "actividades", "voluntariado", "logros", "informacion adicional",
                    "datos de interes", "otros datos")
_VACIAS = {"de", "del", "la", "el", "los", "las", "en", "y", "e", "o", "a", "al", "con", "para",
           "un", "una", "por", "se", "su",
           # cómo se pide algo, no qué se pide («Se valora experiencia previa», «Imprescindible…»)
           "valora", "valorable", "valoramos", "valorara", "valoraran", "previa", "previo",
           "imprescindible", "deseable", "necesaria", "necesario", "requerida", "requerido",
           "conocimientos", "conocimiento", "formacion", "manejo", "dominio", "minimo", "minima", "nivel"}
_RAIZ = 5  # letras que se comparan de cada palabra


def _sin_tildes(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def errores_ats(contenido: str) -> list[str]:
    """Formato compatible con ATS: sin tablas, imágenes ni HTML y con encabezados de sección
    estándar. Devuelve los problemas (vacío si todo va bien)."""
    errores = []
    if re.search(r"^\s*\|", contenido, re.M) or re.search(r"\|\s*:?-{3,}", contenido):
        errores.append("lleva una tabla")
    if re.search(r"!\[[^\]]*\]\(", contenido):
        errores.append("lleva una imagen")
    if re.search(r"</?[a-zA-Z][^>]*>", contenido):
        errores.append("lleva etiquetas HTML")
    secciones = re.findall(r"^\s*##\s+(.+?)\s*$", contenido, re.M)
    if not secciones:
        errores.append("no tiene encabezados de sección (## Experiencia, ## Formación…)")
    errores += [f"encabezado no estándar: «{s}»" for s in secciones
                if not any(k in _sin_tildes(s) for k in _ENCABEZADOS_ATS)]
    return [Fallo(x, "cv_formato_ats") for x in errores]


def _palabras(texto: str) -> list[str]:
    return re.findall(r"[^\W_]+", _sin_tildes(texto))


# el mismo papel con distinto nombre: «carné de manipulador» es «certificado de manipulador»
ACREDITACIONES = frozenset({"carne", "carnet", "certificado", "acreditacion"})


def _coincide(w: str, p: str) -> bool:
    """Misma raíz (las `_RAIZ` primeras letras) o, en palabras cortas, el mismo plural («vino»/«vinos»)."""
    if w[:_RAIZ] == p[:_RAIZ]:
        return True
    corta, larga = sorted((w, p), key=len)
    return larga in (corta + "s", corta + "es")


def _esta(clave: str, texto: str) -> bool:
    significativas = [p for p in _palabras(clave) if p not in _VACIAS]
    if not significativas:
        return False
    en_texto = _palabras(texto)
    return all(any(_coincide(w, p) for w in en_texto) for p in significativas)


# niveles de idioma (MCER), de menor a mayor
_NIVELES = {"a1": 1, "a2": 2, "b1": 3, "b2": 4, "c1": 5, "c2": 6}
# «B1 o superior», «CoverManager o similar»
_O_MAS = re.compile(r"\bo (superior|similar|equivalente|mas)\b")
# palabras con contenido a partir de las cuales un requisito es una frase, no una palabra clave
FRASE_LARGA = 4


def _respaldada(clave: str, texto: str) -> bool:
    """¿Respaldan las fuentes este requisito? Solo para decidir qué «no consta» (RF-10.13): un falso aviso
    es peor que uno que falta, porque la carta usa como propio lo que el aviso niega. Una palabra clave
    corta exige todas sus palabras (con nivel de idioma igual o mayor; las cifras no cuentan). «A o B» se
    respalda con una de las dos. Una frase larga («Mínimo 5 años de experiencia en sala, 2 de ellos como
    responsable») no se puede juzgar contando palabras: la juzga el redactor con su `hueco`. Las palabras
    clave del propio CV se siguen midiendo con `_esta`."""
    en_texto = _palabras(texto)
    # «A; se valorará B» se trata como «A o B»: basta con que las fuentes respalden una de las partes
    alternativas = re.split(r"\s+o\s+|;", _O_MAS.sub(" ", _sin_tildes(clave)))
    for alternativa in alternativas:
        pedidas = [p for p in _palabras(alternativa) if p not in _VACIAS]
        niveles = [_NIVELES[p] for p in pedidas if p in _NIVELES]
        distintivas = [p for p in pedidas if p not in _NIVELES and not p.isdigit()]
        if len(distintivas) >= FRASE_LARGA:
            return True
        if niveles and max([_NIVELES.get(w, 0) for w in en_texto], default=0) < max(niveles):
            continue
        if all(any(_coincide(w, p) or {w, p} <= ACREDITACIONES for w in en_texto) for p in distintivas):
            return True
    return False


# S17 · requisitos genéricos que no son hueco: casi todo el mundo los tiene y nadie los escribe en un CV
GENERICOS: tuple[str, ...] = ("manejo de ordenador", "informatica a nivel usuario",
                              "conocimientos basicos de informatica", "internet y correo electronico")


def es_generico(requisito: str) -> bool:
    plano = _sin_tildes(requisito)
    return any(g in plano for g in GENERICOS)


def _campo(obj, nombre: str, defecto=None):
    return obj.get(nombre, defecto) if isinstance(obj, Mapping) else getattr(obj, nombre, defecto)


def _palabras_clave(oferta) -> list[str]:
    claves = list(_campo(oferta, "requisitos", None) or [])
    taxonomia = _campo(oferta, "taxonomia")
    if taxonomia is not None:
        claves += list(_campo(taxonomia, "stack", None) or [])
    return list(dict.fromkeys(c for c in claves if c and c.strip()))


_SIGLA = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,6}\b")
_SIGLAS_CONOCIDAS = frozenset({"CV", "PDF", "UE", "EEUU", "ESO", "FP", "IT", "ATS"})


def sugerencias_ats(contenido: str, oferta, fuentes_texto: str) -> list[str]:
    """Las tres sugerencias de RF-13.6 (F2-D3), para la vuelta y sin forzar: el título del puesto de la
    oferta en el titular o el resumen, solo si tiene origen; el término exacto de la oferta para lo que ella
    tiene (lo da `ausentes_con_origen`); y cada sigla con su forma completa."""
    sugerencias: list[str] = []
    titulo = _campo(oferta, "titulo") or ""
    cabecera, en_cabecera = [], True   # el titular (antes de la primera sección) y el resumen
    for linea in contenido.splitlines():
        if linea.lstrip().startswith("##"):
            en_cabecera = _sin_tildes(linea).strip("# ").startswith(("resumen", "perfil"))
        elif en_cabecera and not linea.lstrip().startswith("#"):
            cabecera.append(linea)
    cabecera = "\n".join(cabecera)
    if titulo and not _esta(titulo, cabecera) and _esta(titulo, fuentes_texto):
        sugerencias.append(f"Pon «{titulo}» en el titular o en el resumen: lo que cuentas lo respalda.")
    siglas = [x for x in dict.fromkeys(_SIGLA.findall(contenido)) if x not in _SIGLAS_CONOCIDAS]
    sugerencias += [f"Escribe «{x}» también con su forma completa, entre paréntesis la primera vez."
                    for x in siglas if not re.search(rf"\(\s*{x}\s*\)|{x}\s*\(", contenido)]
    return sugerencias


def medir_ats(contenido: str, oferta, fuentes: str | Sequence[str]) -> dict:
    fuentes_texto = fuentes if isinstance(fuentes, str) else "\n".join(fuentes)
    claves = _palabras_clave(oferta)
    presentes = [c for c in claves if _esta(c, contenido)]
    ausentes = [c for c in claves if c not in presentes]
    return {
        "errores_formato": errores_ats(contenido),
        "sugerencias": sugerencias_ats(contenido, oferta, fuentes_texto),
        "cobertura": len(presentes) / len(claves) if claves else 1.0,
        "presentes": presentes,
        "ausentes_con_origen": [c for c in ausentes if _esta(c, fuentes_texto)],
        "ausentes_sin_origen": [c for c in ausentes
                                if not es_generico(c) and not _respaldada(c, fuentes_texto)],
    }
