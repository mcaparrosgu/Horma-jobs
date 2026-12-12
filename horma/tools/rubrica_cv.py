"""Rúbrica del CV en código (RF-13.5, RF-13.6; S3 y S4). Código puro.
`comprobar_cv` devuelve (errores, sugerencias). Los errores van a la vuelta única y se fuerzan: solo los
máximos y lo mecánico (resumen de más de 80 palabras, más de 5 viñetas en un puesto, viñeta de más de 30
palabras, un verbo inicial repetido más de 2 veces en un puesto y 6 o más palabras seguidas copiadas de
la oferta, sin contar el título del puesto ni el nombre de la empresa). Los mínimos (resumen de menos de
40 palabras, un puesto con menos de 2 viñetas) son sugerencias: forzarlos invita a rellenar o a inventar."""

import re
import unicodedata

from horma.tools.comprobaciones import Fallo

RESUMEN_MAX = 80
RESUMEN_MIN = 40
VINETAS_MAX = 5
VINETAS_MIN = 2
VINETA_PALABRAS_MAX = 30
VERBO_REPETIDO_MAX = 2
COPIA_PALABRAS = 6

_VINETA = re.compile(r"^\s*[-*+•]\s+(.*)$")
_TITULO = re.compile(r"^\s*#{1,6}\s+(.*)$")
_SECCIONES_RESUMEN = ("resumen", "perfil", "perfil profesional", "sobre mi")
_PALABRA = re.compile(r"[^\W_]+", re.UNICODE)


def _plano(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def palabras(texto: str) -> list[str]:
    return _PALABRA.findall(_plano(texto.replace("**", "")))


def copia_literal(
    texto: str, fuente: str, minimo: int = COPIA_PALABRAS, excluir: tuple[str, ...] = ()
) -> str | None:
    """La primera tanda de `minimo` o más palabras seguidas de `texto` que está igual en `fuente`.
    `excluir` son textos (título del puesto, nombre de la empresa) que no cuentan: se cortan de las
    dos partes."""

    def trocear(t: str) -> list[list[str]]:
        plano = _plano(t.replace("**", ""))
        for x in sorted((x for x in excluir if x and x.strip()), key=len, reverse=True):
            plano = re.sub(rf"(?<!\w){re.escape(_plano(x.strip()))}(?!\w)", " | ", plano)
        return [_PALABRA.findall(p) for p in plano.split("|")]

    en_fuente = set()
    for trozo in trocear(fuente):
        for i in range(len(trozo) - minimo + 1):
            en_fuente.add(tuple(trozo[i : i + minimo]))
    for trozo in trocear(texto):
        for i in range(len(trozo) - minimo + 1):
            if tuple(trozo[i : i + minimo]) in en_fuente:
                return " ".join(trozo[i : i + minimo])
    return None


def _es_cabecera(linea: str) -> bool:
    return not _VINETA.match(linea) and not _TITULO.match(linea) and bool(re.search(r"\*\*| · ", linea))


def partes_del_cv(contenido: str) -> tuple[str, list[tuple[str, list[str]]]]:
    """(texto del resumen, [(cabecera del puesto, viñetas)]). Solo se miran resumen y experiencia."""
    resumen: list[str] = []
    puestos: list[tuple[str, list[str]]] = []
    seccion = ""
    for linea in contenido.splitlines():
        if not linea.strip():
            continue
        if m := _TITULO.match(linea):
            seccion = _plano(m.group(1)).strip()
            continue
        if seccion in _SECCIONES_RESUMEN:
            resumen.append(_VINETA.sub(r"\1", linea).strip())
        elif seccion.startswith("experiencia"):
            if m := _VINETA.match(linea):
                if puestos:
                    puestos[-1][1].append(m.group(1).strip())
            elif _es_cabecera(linea):
                puestos.append((linea.strip(), []))
    return " ".join(resumen), puestos


def comprobar_cv(
    contenido: str, oferta: str, titulo: str = "", empresa: str = ""
) -> tuple[list[str], list[str]]:
    errores: list[str] = []
    sugerencias: list[str] = []
    resumen, puestos = partes_del_cv(contenido)
    n = len(palabras(resumen))
    if n > RESUMEN_MAX:
        errores.append(Fallo(f"El resumen tiene {n} palabras (máximo {RESUMEN_MAX}).", "cv_resumen_largo"))
    elif resumen and n < RESUMEN_MIN:
        sugerencias.append(
            f"El resumen tiene {n} palabras; lo normal son entre {RESUMEN_MIN} y {RESUMEN_MAX}."
        )
    for cabecera, vinetas in puestos:
        nombre = re.sub(r"\*\*", "", cabecera).split(" · ")[0].strip()
        if len(vinetas) > VINETAS_MAX:
            errores.append(Fallo(f"«{nombre}» tiene {len(vinetas)} líneas (máximo {VINETAS_MAX}).",
                                 "cv_puesto_lineas", cabecera))
        elif 0 < len(vinetas) < VINETAS_MIN:
            sugerencias.append(
                f"«{nombre}» tiene {len(vinetas)} línea; suelen ser entre {VINETAS_MIN} y {VINETAS_MAX}."
            )
        for v in vinetas:
            if (k := len(palabras(v))) > VINETA_PALABRAS_MAX:
                errores.append(Fallo(
                    f"Una línea de «{nombre}» tiene {k} palabras (máximo {VINETA_PALABRAS_MAX}): «{v[:50]}…»",
                    "cv_linea_larga", v))
        verbos: dict[str, int] = {}
        for v in vinetas:
            if p := palabras(v):
                verbos[p[0]] = verbos.get(p[0], 0) + 1
        errores += [
            Fallo(f"«{nombre}» empieza {c} líneas con «{w}» (máximo {VERBO_REPETIDO_MAX}); varía el verbo.",
                  "cv_verbo_repetido", cabecera)
            for w, c in verbos.items()
            if c > VERBO_REPETIDO_MAX
        ]
    cuerpo = "\n".join(x for x in contenido.splitlines() if not x.lstrip().startswith("#"))
    if copia := copia_literal(cuerpo, oferta, excluir=(titulo, empresa)):
        linea = next((x for x in cuerpo.splitlines()
                      if copia_literal(x, oferta, excluir=(titulo, empresa))), None)
        errores.append(Fallo(f"Copia palabras seguidas de la oferta: «{copia}». Cuéntalo con tus palabras.",
                             "cv_copia_oferta", linea and _VINETA.sub(r"\1", linea).strip()))
    return errores, sugerencias
