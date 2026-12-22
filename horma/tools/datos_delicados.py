"""Quita de un texto las líneas con datos delicados de la usuaria (spec 015, RF-15.5). Código puro.

Se trabaja por líneas: la que tiene un dato delicado se quita entera, y se devuelve para enseñársela a ella.
Categorías: salud, discapacidad, religión, afiliación sindical o política, orientación sexual, estado civil,
hijos y embarazo, fecha de nacimiento, nacionalidad, DNI, NIE y pasaporte.

Es conservador con lo ambiguo: «5 años de experiencia», «Cruz Roja» o «Centro de Salud» no se quitan, y lo que
habla del oficio, de los estudios o de otras personas se aparta antes de buscar (RF-15.45).
Lo que se escapa, lo cubren
`rasgos_personales` en el flujo `perfilar` y los marcadores de la puerta única (RF-15.4)."""
import difflib
import re
import unicodedata

_PATRONES: dict[str, str] = {
    "salud": r"\bestado de salud\b|\bproblemas? de salud\b|\benfermedad(?:es)?\s*(?::|cronic|que)|\bpadezc\w+"
             r"|\bdiagnostic(?:o|ad[oa])\b|\bbaja medica\b|\bcondicion medica\b|\bsalud mental\b"
             r"|\b(?:soy|tengo) (?:celiac[oa]|celiaquia|tdah|diabet\w+|epileps\w+)\b",
    "discapacidad": r"\b(?:tengo|con|grado de|certificado de|reconocimiento de|porcentaje de)\s+(?:una\s+)?"
                    r"(?:discapacidad|minusvalia)\b|\bdiscapacidad\s*:",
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
# Solo para lo contado en la entrevista (RF-16.15): en un CV, «baja por…» la cambia antes `cubrir_bajas`.
_BAJA_CONTADA = re.compile(
    r"\bbaja (?:laboral )?(?:por|a causa de) (?:una? |la |el )?"
    r"(?:ansiedad|depresion|estres|enfermedad|salud|accidente|operacion|cirugia|incapacidad)")


# Lo que habla del oficio, de los estudios o de otras personas (RF-15.45): se aparta antes de buscar.
# Tras un grupo de personas, hasta ocho palabras, parando en la puntuación y en la primera persona.
_GRUPO = (r"\b(?:personas|pacientes|alumnado|alumnos|alumnas|ninos|ninas|menores|jovenes|mayores|adultos"
          r"|familias|poblacion|usuarios|usuarias|residentes|colectivos?)\b"
          r"(?:[ \t]+(?!(?:soy|tengo|padezco|sufro|estoy|me|mi|mis|yo)\b)[\w%]+){0,8}")
_CENTRO = r"\b(?:universidad|colegio|centro|instituto|escuela|fundacion|hospital|residencia)"
_DEL_OFICIO = tuple(re.compile(p) for p in (
    _GRUPO,
    r"\bimagen para el diagnostico\b",
    r"(?<!\bmi )(?<!\btengo )(?<!\btengo un )\bdiagnostico (?:de(?!\s*:)|por)\b",
    r"\bprofesora? de religion\b",
    _CENTRO + r"(?:es|s)?(?: \w+){0,3}? (?:catolic[oa]|religios[oa])s?\b",
    _CENTRO + r"(?: \w+){0,2}? madre de \w+|\bmadre de dios\b",
    r"\bpracticante (?:de|en) (?!(?:la )?(?:religion|fe|catolic|islam|judaism))\w+",
    r"\b(?:unidad|centro|servicio|area|departamento|equipo|enfermeria|planta|programa)"
    r" (?:de )?salud mental\b",
    r"\bafiliacion[^.;\n]{0,30}?seguridad social\b",
    r"\b(?:tramitacion|tramite|gestion|solicitud|renovacion|expedicion)(?:es)? de(?:l| los)? "
    r"(?:(?:nie|dni|pasaporte)s?\b(?:,? (?:y |e )?)?)+",
    r"\b(?:empresa|startup|marca|compania|proyecto|cooperativa|asociacion|iniciativa|firma) nacid[oa] en\b",
    r"\bedad media\b|\btercera edad\b|\bedades\b|\bpreparacion (?:al|para el) nacimiento\b|\bcasa viuda de\b",
))


def sin_lo_del_oficio(plano: str) -> str:
    """El texto (ya sin tildes ni mayúsculas) sin lo que habla del trabajo o de otras personas."""
    for patron in _DEL_OFICIO:
        plano = patron.sub(" ", plano)
    return plano


def categorias(plano: str) -> list[tuple[str, str]]:
    """Cada categoría delicada que aparece en una línea plana, con el texto que la delata."""
    pares = zip(_PATRONES, _COMPILADOS, strict=True)
    return [(cat, m.group(0).strip()) for cat, p in pares if (m := p.search(plano))]


# «Estar de baja» sin motivo (D-333). Entre el verbo y «de baja» solo caben expresiones de tiempo, para no
# tocar «estuve revisando las solicitudes de baja»; y «que estaba de baja» habla de otra persona.
_TIEMPO = (r"(?: (?:casi|algo|mas|más|de|un|una|unos|unas|varios|medio|dos|tres|cuatro|cinco|seis|\d+"
           r"|y|tiempo|año|años|ano|anos|mes|meses|semanas?|temporada)){0,4}?")
_NO_ES_BAJA = r"(?!\s+(?:temporada|calidad|tensi[oó]n|cota))"
_BAJA_SIN_MOTIVO = re.compile(
    r"\b(?:(?:estoy|estuve|estando|permaneci|sigo|segui|he estado|(?<!que )(?<!quien )(?:estaba|habia estado)"
    rf"|(?:tuve que|al|por|tras|despues de) estar){_TIEMPO} de baja"
    rf"|(?:cogi|pedi|tuve|he cogido|he pedido|he tenido){_TIEMPO} (?:la|una) baja"
    rf"|me dieron la baja|volvi de (?:la|una|mi) baja)\b{_NO_ES_BAJA}")


# «Baja por…» en un CV (RF-15.5, D-322): explica un periodo sin trabajar, así que se quita la expresión y se
# queda la línea. Al empezar una frase vale cualquier motivo; a media frase, solo los de salud, para no tocar
# funciones del puesto («gestión de bajas por…», «tasa de baja por impago»).
PERIODO_CUBIERTO = "Periodo cubierto"
_FIN_MOTIVO = r"(?=\s*(?:[,;.:()\[\]|–—\-/\d]|$|\b(?:en|desde|entre|durante|hasta|de (?=(?:\w+ de )?\d))\b))"
_SALUD = (r"(?:ansiedad|depresi[oó]n|estr[eé]s|enfermedad|salud|accidente|operaci[oó]n|cirug[ií]a|incapacidad"
          r"|c[aá]ncer|maternidad|paternidad|embarazo|lesi[oó]n|tratamiento)")
_ADJETIVOS = r"(?:\s+(?:laboral|m[eé]dica|temporal))*"
_BAJA_EN_CV = (
    # Primera persona, con o sin motivo (D-333).
    re.compile(
        r"(?P<antes>)\b(?:estuve|estoy|estando|he estado|permanec[ií]|cog[ií] la|tuve una)"
        rf"{_TIEMPO} (?:de )?baja(?:{_ADJETIVOS})\b{_NO_ES_BAJA}"
        rf"(?: (?:por|a causa de|debido a) [^\n,;.:()\[\]|–—\-/\d]+?{_FIN_MOTIVO})?",
        re.IGNORECASE | re.MULTILINE),
    # «De baja» o «Periodo de baja» abriendo una frase (D-333).
    re.compile(
        r"(?P<antes>(?:^|[,;:.(|•·*–—-])[ \t]*)(?:periodo )?de baja(?: laboral| temporal)?" + _FIN_MOTIVO,
        re.IGNORECASE | re.MULTILINE),
    re.compile(
        r"(?P<antes>(?:^|[,;:.(|•·*–—-])[ \t]*)"
        r"(?:(?:estuve|estado|estando|permanec[ií]) )?(?:(?:de|en) )?(?:periodo de )?"
        rf"\bbaja(?:(?:{_ADJETIVOS} (?:por|a causa de|debido a) [^\n,;.:()\[\]|–—\-/\d]+?)"
        rf"|(?: (?:de )?(?:maternidad|paternidad))|(?: (?:laboral )?m[eé]dica)){_FIN_MOTIVO}",
        re.IGNORECASE | re.MULTILINE),
    re.compile(
        r"(?P<antes>)"
        rf"\bbaja{_ADJETIVOS} (?:por|a causa de|debido a) (?:una? |la |el )?{_SALUD}"
        rf"(?: (?:de|en) (?:el |la )?[a-záéíóúñ]+)?{_FIN_MOTIVO}",
        re.IGNORECASE | re.MULTILINE),
)


# Un PDF parte las frases donde le cabe: el salto sigue siendo la misma frase si la línea siguiente empieza
# en minúscula o si la anterior acaba en «por», «de» o «debido a» («por\nCOVID»).
_CORTE = (r"[ \t]*\r?\n[ \t]*(?=[a-záéíóúñü])"
          r"|(?:(?<=\bpor)|(?<=\bde)|(?<=\bdebido a))[ \t]*\r?\n[ \t]*")
_HUECO = re.compile(rf"{_CORTE}|[ \t]+")


def _cubrir_unido(patron: re.Pattern, texto: str) -> str:
    """Busca el patrón con cada hueco (cortes de frase y espacios repetidos) como un solo espacio, y cambia
    el tramo correspondiente del texto original: lo demás queda como estaba."""
    unido, sitios, hasta = [], [], 0   # sitios[i]: dónde está en `texto` el carácter i de lo unido
    for hueco in _HUECO.finditer(texto):
        unido.append(texto[hasta:hueco.start()] + " ")
        sitios.extend(range(hasta, hueco.start() + 1))
        hasta = hueco.end()
    unido.append(texto[hasta:])
    sitios.extend(range(hasta, len(texto) + 1))
    for m in reversed(list(patron.finditer("".join(unido)))):
        desde = sitios[m.end("antes")]
        fin = sitios[m.end() - 1] + 1
        texto = texto[:desde] + PERIODO_CUBIERTO + texto[fin:]
    return texto


def cubrir_bajas(texto: str) -> str:
    """El texto de un CV con cada «baja por …» cambiada por «Periodo cubierto»: el motivo no sale de aquí."""
    for patron in _BAJA_EN_CV:   # primero las frases partidas: si no, se cubriría solo su primera mitad
        texto = _cubrir_unido(patron, texto)
    for patron in _BAJA_EN_CV:   # y las que empiezan línea en minúscula, que al unir pierden el principio
        texto = patron.sub(lambda m: m["antes"] + PERIODO_CUBIERTO, texto)
    return texto


def limpiar(texto: str) -> tuple[str, list[str]]:
    """El texto de un documento subido sin datos delicados, y las líneas, tal como estaban, que se han quitado
    o cambiado (RF-15.5 y 15.6). Esas líneas solo se le enseñan a ella: no se guardan.

    Las bajas se cubren sobre el texto entero, nunca línea a línea: un PDF parte el motivo en dos (T37)."""
    antes = texto.splitlines(keepends=True)
    despues = cubrir_bajas(texto).splitlines(keepends=True)
    quedan: list[str] = []
    tocadas: set[int] = set()   # posiciones en `antes`
    cambios = difflib.SequenceMatcher(None, antes, despues, autojunk=False).get_opcodes()
    for tipo, i1, i2, j1, j2 in cambios:
        if tipo != "equal":
            tocadas.update(range(i1, i2))
        for k, linea in enumerate(despues[j1:j2]):
            if not tiene_dato_delicado(linea):
                quedan.append(linea)
            elif tipo == "equal":
                tocadas.add(i1 + k)
    if not tocadas:
        return texto, []
    return "".join(quedan), [antes[i].strip() for i in sorted(tocadas) if antes[i].strip()]


def _plano(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def tiene_dato_delicado(linea: str, contado: bool = False) -> bool:
    plano = _plano(linea)
    return bool(categorias(sin_lo_del_oficio(plano))) or (
        contado and any(p.search(plano) for p in (_BAJA_CONTADA, _BAJA_SIN_MOTIVO)))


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
