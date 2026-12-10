"""Quita de un texto las líneas con datos delicados de la usuaria (spec 015, RF-15.5). Código puro.

Se trabaja por líneas: la que tiene un dato delicado se quita entera, y se devuelve para enseñársela a ella.
Categorías: salud, discapacidad, religión, afiliación sindical o política, orientación sexual, estado civil,
hijos y embarazo, fecha de nacimiento, nacionalidad, DNI, NIE y pasaporte.

Es conservador con lo ambiguo: «5 años de experiencia», «Cruz Roja», «Centro de Salud», «personas con
discapacidad» (el trabajo, no la persona) o «Profesora de Religión» no se quitan. Lo que se escapa, lo cubren
`rasgos_personales` en el flujo `perfilar` y los marcadores de la puerta única (RF-15.4)."""
import re
import unicodedata

_PATRONES: dict[str, str] = {
    "salud": r"\bestado de salud\b|\bproblemas? de salud\b|\benfermedad(?:es)?\s*(?::|cronic|que)|\bpadezc\w+"
             r"|\bdiagnostic(?:o|ad[oa])\b|\bbaja medica\b|\bcondicion medica\b|\bsalud mental\b",
    "discapacidad": r"\b(?:tengo|con|grado de|certificado de|reconocimiento de|porcentaje de)\s+(?:una\s+)?"
                    r"(?:discapacidad|minusvalia)\b(?<!personas con discapacidad)(?<!personas con minusvalia)"
                    r"(?<!usuarios con discapacidad)(?<!alumnos con discapacidad)(?<!ninos con discapacidad)"
                    r"(?<!adultos con discapacidad)(?<!colectivos con discapacidad)|\bdiscapacidad\s*:",
    "religion": r"\breligion\s*:|\bcreencias?\s+religios\w+|\bpracticante\b|\bcreyente\b"
                r"|\b(?:soy|de religion)\s+(?:catolic|musulman|cristian|judi|ateo|evangelic)\w*",
    "sindical": r"\bafiliad[oa]\b|\bafiliacion\b|\bmilitante\b|\bmiembro de (?:un )?(?:sindicato|partido)\b",
    "orientacion": r"\borientacion sexual\b|\bhomosexual|\bbisexual|\blgtb|\btransgenero|\btransexual"
                   r"|\b(?:gay|lesbiana?)\b",
    "estado civil": r"\bestado civil\b|\b(?:solter|casad|divorciad|viud)[oa]\b",
    "hijos": r"\b(?:tengo|con)\s+(?:\w+\s+)?hij[oa]s?\b|\bhij[oa]s?\s*:|\bnumero de hijos\b|\bmis hij[oa]s\b"
             r"|\bmi hij[oa]\b|\bmadre (?:soltera|de)\b|\bpadre de\b|\bfamilia numerosa\b|\bembaraz\w+"
             r"|\bbaja (?:por )?(?:maternidad|paternidad)\b",
    "fecha de nacimiento": r"\bfecha de nacimiento\b|\bnacid[oa] (?:el|en)\b|\bf\. ?nac\b",
    "nacionalidad": r"\bnacionalidad\b",
    "dni": r"\bdni\b|\b\d{8}\s?-?\s?[a-z]\b",
    "nie": r"\bnie\b|\b[xyz]\s?-?\s?\d{7}\s?-?\s?[a-z]\b",
    "pasaporte": r"\bpasaporte\b",
}
_COMPILADOS = [re.compile(p) for p in _PATRONES.values()]
# Solo para lo contado en la entrevista (RF-16.15): en un CV, «baja por…» sigue como estaba, porque explica
# un periodo sin trabajar.
_BAJA_CONTADA = re.compile(
    r"\bbaja (?:laboral )?(?:por|a causa de) (?:una? |la |el )?"
    r"(?:ansiedad|depresion|estres|enfermedad|salud|accidente|operacion|cirugia|incapacidad)")


def _plano(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def tiene_dato_delicado(linea: str, contado: bool = False) -> bool:
    plano = _plano(linea)
    return any(p.search(plano) for p in _COMPILADOS) or (contado and bool(_BAJA_CONTADA.search(plano)))


def filtrar(texto: str, contado: bool = False) -> tuple[str, list[str]]:
    """El texto sin las líneas con datos delicados y esas líneas (sin espacios en los bordes)."""
    quedan: list[str] = []
    quitadas: list[str] = []
    for linea in texto.splitlines(keepends=True):
        if tiene_dato_delicado(linea, contado):
            quitadas.append(linea.strip())
        else:
            quedan.append(linea)
    return ("".join(quedan) if quitadas else texto), quitadas
