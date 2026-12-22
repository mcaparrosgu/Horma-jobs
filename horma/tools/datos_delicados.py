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
from datetime import date

# Lo que dice de sí misma, sin etiqueta ni palabra clave (RF-15.44).
_CONDICION = (r"(?:celiac[oa]|celiaquia|tdah|tea|autis\w+|asperger|epileps\w+|diabet\w+|cancer|tumor"
              r"|esclerosis"
              r"|fibromialgia|vih|sida|ansiedad|depresion|trastorno\w*|bipolar\w*|esquizofrenia|asma|artritis"
              r"|lupus|crohn|dislexi\w+|sordera|sord[oa]|cieg[oa]|parkinson|alzheimer|migrana|endometriosis"
              r"|anorexia|bulimia|toc)\b")
_DIGO = r"\b(?:soy|tengo|padezco|sufro|vivo con|supere|he superado|me diagnosticaron|mi diagnostico es)"
_GENTILICIO = (r"(?:(?:espanol|ingles|frances|aleman|portugues|senegales|irlandes)a?"
               r"|(?:ecuatorian|colombian|venezolan|peruan|argentin|bolivian|chilen|cuban|dominican"
               r"|hondurenn?"
               r"|paraguay|uruguay|mexican|brasilen|argelin|nigerian|ruman|ucranian|italian|polac|bulgar"
               r"|britanic|rus)[oa]|chin[oa]|marroqui|estadounidense|paquistani)\b")
_PARTIDOS = (r"(?:podemos|psoe|pp|partido popular|partido socialista|vox|sumar|ciudadanos|esquerra|erc"
             r"|pnv|bildu"
             r"|junts|cup|izquierda unida)\b")
_CARGO = (r"\b(?:concejala?|diputad[oa]|alcaldes[a]?|alcalde|senadora?|portavoz"
          r"|secretari[oa] general|candidat[oa]"
          r"|militante|afiliad[oa]|simpatizante|miembro|voluntari[oa])")

_PATRONES: dict[str, str] = {
    "salud": r"\bestado de salud\b|\bproblemas? de salud\b|\benfermedad(?:es)?\s*(?::|cronic|que)|\bpadezc\w+"
             r"|\bdiagnostic(?:o|ad[oa])\b|\bbaja medica\b|\bcondicion medica\b|\bsalud mental\b"
             r"|" + _DIGO + r"(?: (?:un|una|el|la))?(?: grado de)? " + _CONDICION
             + r"|\ben tratamiento (?:oncologico|medico|psicologico|psiquiatrico)\b",
    "discapacidad": r"\b(?:tengo|con|grado de|certificado de|reconocimiento de|porcentaje de)\s+(?:una\s+)?"
                    r"(?:discapacidad|minusvalia)\b|\bdiscapacidad\s*:"
                    r"|\b\d{1,3}\s?% (?:de )?(?:discapacidad|minusvalia)\b"
                    r"|\bdiscapacidad(?: del)? \d{1,3}\s?%",
    "religion": r"\breligion\s*:|\bcreencias?\s+religios\w+|\bpracticante\b|\bcreyente\b"
                r"|\b(?:soy|de religion)\s+(?:catolic|musulman|cristian|judi|ateo|evangelic)\w*"
                r"|\bsoy testigo de jehova\b",
    "sindical": r"\bafiliad[oa]\b|\bafiliacion\b|\bmilitante\b|\bmiembro de (?:un )?(?:sindicato|partido)\b"
                r"|\bdelegad[oa] sindical\b|\brepresentante sindical\b|\bmiembro del comite de empresa\b",
    "politica": _CARGO + r" (?:de|del|en|a|por) (?:el |la )?" + _PARTIDOS,
    "origen": r"\bsoy (?:de etnia \w+|gitan[oa])\b|\b(?:lugar|pais) de nacimiento\b",
    "orientacion": r"\borientacion sexual\b|\bhomosexual|\bbisexual|\blgtb|\btransgenero|\btransexual"
                   r"|\b(?:gay|lesbiana?)\b",
    "estado civil": r"\bestado civil\b|\b(?:solter|casad|divorciad|viud)[oa]\b",
    "hijos": r"\b(?:tengo|con)\s+(?:\w+\s+)?hij[oa]s?\b|\bhij[oa]s?\s*:|\bnumero de hijos\b|\bmis hij[oa]s\b"
             r"|\bmi hij[oa]\b|\bmadre (?:soltera|de)\b|\bpadre de\b|\bfamilia numerosa\b|\bembaraz\w+"
             r"|\bbaja (?:por )?(?:maternidad|paternidad)\b",
    "fecha de nacimiento": r"\bfecha de nacimiento\b|\bnacid[oa] (?:el|en)\b|\bf\. ?nac\b|\bdate of birth\b"
                           r"|\bbirth ?date\b|\bplace of birth\b|\bdata de (?:naixement|nacemento)\b"
                           r"|\blloc de naixement\b|\bjaiotze[- ]?data\b",
    "edad": r"\b(?:tengo|cumplo) \d{2} anos\b"
            r"(?!\s+(?:de (?:experiencia|antiguedad|trayectoria)|como|en|trabajando|ejerciendo|dedicad))"
            r"|\b(?:edad|age)\s*:",
    "nacionalidad": r"\bnacionalidad\b|\b(?:nationality|nacionalitat|nacionalidade|nazionalitatea)\b"
                    r"|\bpermiso de (?:trabajo|residencia)\b|\bsoy " + _GENTILICIO,
    "civil": r"\b(?:marital|civil) status\b|\bestat civil\b|\begoera zibila\b",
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
    # «Tramitaba el permiso de residencia de clientes»: antes que los grupos, que se llevan «de personas».
    r"\b(?:tramit|gestion)(?:aba|aban|e|o|ar|ando|amos)\b (?:(?:el|los|la|las|un|unos) )?"
    r"(?:(?:nie|dni|pasaporte|permisos? de (?:trabajo|residencia))s?\b(?:,? (?:y |e )?)?)+"
    r"(?= (?:de|a|para) (?:\w+ )?(?:clientes?|usuari\w+|extranjer\w+|terceros|trabajador\w+|emplead\w+"
    r"|personas)\b)",
    # «Gestión de trámites: permiso de residencia y NIE de clientes».
    r"\b(?:tramit|gestion)\w*(?: de (?:tramite|documentacion|expediente)s?)? ?: ?"
    r"(?:(?:(?:nie|dni|pasaporte|permisos? de (?:trabajo|residencia))s?\b(?:,? (?:y |e )?)?)+)"
    r"(?= (?:de|a|para) (?:\w+ )?(?:clientes?|usuari\w+|extranjer\w+|terceros|trabajador\w+|emplead\w+"
    r"|personas)\b)",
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
    r"(?:(?:nie|dni|pasaporte|permisos? de (?:trabajo|residencia))s?\b(?:,? (?:y |e )?)?)+",
    r"\b(?:empresa|startup|marca|compania|proyecto|cooperativa|asociacion|iniciativa|firma) nacid[oa] en\b",
    r"\bedad media\b|\btercera edad\b|\bedades\b|\bpreparacion (?:al|para el) nacimiento\b|\bcasa viuda de\b",
))


def sin_lo_del_oficio(plano: str) -> str:
    """El texto (ya sin tildes ni mayúsculas) sin lo que habla del trabajo o de otras personas."""
    for patron in _DEL_OFICIO:
        plano = patron.sub(" ", plano)
    return plano


# Un tramo entero entre separadores: la palabra sola ya habla de ella; dentro de una frase, no.
_SEPARA = re.compile(r"\s*(?:[·|;,()]|\s[-–—]\s|\s{2,})\s*")
_TRAMO_SUYO = re.compile(
    r"(?:celiac[oa]|diabetic[oa]|epileptic[oa]|autista|asperger|tdah|sord[oa]|cieg[oa]|bipolar|gitan[oa]"
    r"|de etnia \w+|catolic[oa]|musulman[ae]?|cristian[oa]|judi[oa]|ate[oa]|evangelic[oa]|budista"
    r"|testigo de jehova|(?:nacid[oa] en|natural de|de origen|en tratamiento)\b.*)")


def _tramos(plano: str) -> list[str]:
    return [t for x in _SEPARA.split(plano) if (t := _VINETA.sub("", x).strip(" \t.\r\n"))]


def categorias(plano: str) -> list[tuple[str, str]]:
    """Cada categoría delicada que aparece en una línea plana, con el texto que la delata."""
    pares = zip(_PATRONES, _COMPILADOS, strict=True)
    halladas = [(cat, m.group(0).strip()) for cat, p in pares if (m := p.search(plano))]
    return halladas + [("de ella", t) for t in _tramos(plano) if _TRAMO_SUYO.fullmatch(t)]


# Solo en la cabecera de un documento: un gentilicio, una edad o una fecha sueltos (RF-15.44).
_CABECERA_MAX = 15   # sin apartados, la cabecera son las primeras líneas
_OTRO_IDIOMA = re.compile(r"\b(?:ingles|frances|aleman|catalan|gallego|euskera|italiano|portugues|nativo"
                          r"|matern[oa]|[abc][12])\b")
_SUELTO = re.compile(_GENTILICIO + r"|\d{2} anos")
_FECHA_SUELTA = re.compile(r"\d{1,2}(?:[/.-]\d{1,2}[/.-]| de [a-z]+ de )(\d{4}|\d{2})")


def _es_dato_de_cabecera(plano: str) -> bool:
    for t in _tramos(plano):
        if _SUELTO.fullmatch(t) and not (t.startswith("espanol") and _OTRO_IDIOMA.search(plano)):
            return True
        if m := _FECHA_SUELTA.fullmatch(t):
            anio = int(m[1]) + (1900 if len(m[1]) == 2 else 0)
            if 1940 <= anio <= date.today().year - 14:
                return True
    return False


def _cabecera(lineas: list[str]) -> set[int]:
    """Las líneas hasta el primer apartado, y las que van bajo «Datos personales»."""
    dentro, vistas, salida = True, 0, set()
    for i, linea in enumerate(lineas):
        plano = _plano(linea)
        titulo = _VINETA.sub("", plano).rstrip(" :*\r\n")
        if titulo.startswith("datos personales"):
            dentro, vistas = True, 0
        elif _APARTADO_NO.match(titulo) or _APARTADO_SI.match(titulo) or plano.startswith("## "):
            dentro = False
        elif dentro and plano.strip():
            vistas += 1
            if vistas <= _CABECERA_MAX:
                salida.add(i)
    return salida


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
_FIN_MOTIVO = (r"(?<!\s)(?=\s*(?:[,;.:()\[\]|–—\-/\d]|$"
               r"|\b(?:en|desde|entre|durante|hasta|de (?=(?:\w+ de )?\d))\b))")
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


# --- Voluntariados (RF-15.47; D-387 y D-388): el nombre de una entidad que revela pasa a un texto neutro ---
NEUTRO = "una entidad social"
NUMERADA = re.compile(rf"(?i)\b({NEUTRO}) \((\d+)\)")   # con el número de su nombre con permiso


def sin_numeros(texto: str) -> str:
    return NUMERADA.sub(r"\1", texto) if texto else texto


# Nombres que revelan por sí solos, y sustantivos de entidad que piden una palabra que revele detrás.
_LGTB = r"(?:l[gq](?:tb|bt)\w*\+?)"
# Nombres propios que empiezan por la palabra que revela: solo con mayúsculas («Autismo Sevilla»).
_PROPIOS = ("autismo", "alzheimer", "parkinson", "fibromialgia")
_SOLOS = (r"parroquia|iglesia|mezquita|sinagoga|cofradia|hermandad|caritas|manos unidas|opus dei"
          r"|testigos de jehova|ccoo|comisiones obreras|ugt|cgt|csif|psoe|partido|sindicato|orgullo"
          r"|aecc|atelsam|(?<=en el )pp|(?<=en )vox|" + "|".join(_PROPIOS) + "|" + _LGTB)
_SUSTANTIVOS = (r"asociacion|asoc\.|colectivo|campana|fundacion|grupo|federacion|plataforma|agrupacion"
                r"|juventudes|entidad|organizacion|club|coordinadora|comunidad|asamblea|ong")
_REVELA = (_LGTB + r"|gay\w*|lesbian\w*|trans|transexual\w*|bisexual\w*|vih|sida|cancer|esclerosis|autis\w+"
           r"|sindrome de down|alzheimer|parkinson|fibromialgia|diabet\w+|celiac\w+|salud mental|discapacidad"
           r"|catolic\w+|cristian\w+|islam\w*|musulman\w+|judi[oa]s?|evangelic\w+|religios\w+"
           r"|socialista|comunista|partido|sindicato|gitan\w+|inmigrantes?|ecuatorian\w+|colombian\w+|marroqui\w*|venezolan\w+"
           r"|senegales\w+|rumanas?|sord[oa]s|cieg[oa]s|enfermedad(?:es)?|neuromuscular\w*"
           r"|(?<=de )(?:pp|vox)|(?<=del )(?:pp|vox)")
_ARTICULO = r"(?:(?:del|al|la|el|las|los|una|un|mi|nuestra|nuestro) )?"
_COLECTIVOS = r"(?:gays|gais|lesbianas|transexuales|transgeneros?|trans|bisexuales|intersexuales|queer)(?!\w)"
_FIN_NOMBRE = (rf"(?=,(?!\s*{_COLECTIVOS})"
               r"|[;:()|·•–—]|\.(?:\s|$)|\s-\s|(?<!\s)\s*$|\s(?:19|20)\d\d\b|\s\d{1,2}/"
               r"|\s(?:desde|entre|durante|como|donde|hasta)\b|\s\w+(?:ando|iendo|yendo)\b)")
_EMPIEZA = (rf"(?<!\w)(?P<art>{_ARTICULO})(?P<nombre>(?P<cabeza>(?:{_SOLOS})(?!\w)"
            rf"|(?:{_SUSTANTIVOS})(?!\w)[^,;:()|·\n]{{0,120}}?(?<!\w)(?:{_REVELA})(?!\w))")
_CABEZA = re.compile(_EMPIEZA + ")")
_ENTIDAD = re.compile(rf"{_EMPIEZA}.*?){_FIN_NOMBRE}(?:\s*\([a-z0-9+]{{2,10}}\))?")
_UN_SOLO = re.compile(_SOLOS)
_ENTIDAD_LGTB = re.compile(rf"(?:{_SUSTANTIVOS})[^,;:()|·\n]*?{_LGTB}")   # cambia también en un empleo
_LO_DICE = r"\bvoluntari[oa]s?\b|\bvoluntariado\b|\bcatequ(?:es|is)\w*"
_VOLUNTARIADO = re.compile(_LO_DICE + r"|\bcolabor\w* (?:con|en)\b")
_DICE_VOLUNTARIA = re.compile(_LO_DICE)
_FIN_DE_FRASE = re.compile(r"(?<!\basoc)\.\s|;")
# Donde el nombre ya ha terminado aunque no haya puntuación: lo que ella hizo, otro puesto o cuánto tiempo.
# Se busca en el texto original: un verbo va en minúscula y un nombre propio, no («San José»).
_SIGUE_OTRA_COSA = re.compile(
    r"(?<!\s)(?<!\bsan)(?<!\bsanto)(?<!\bsanta)(?<!\bde)\s+"
    r"(?=(?:he|hice|estuve|fui|di|que|para|cada|[a-zñ]+(?:é|í|aba|ábamos))\b"
    r"|(?:\d+|un|una|dos|tres|cuatro|cinco|varios|varias)\s+(?:horas?|años?|mes(?:es)?|d[ií]as?|semanas?"
    r"|veces)\b)"
    r"|(?<!\s)\s+[ye]\s+(?=(?!(?:de|del|la|las|los)\b)(?P<sigue>[a-záéíóúñ]+))"
    r"|(?<!\s)\s+(?=(?:los|las|todos los|todas las|por las) "
    r"(?:lunes|martes|miércoles|jueves|viernes|sábados?|domingos?|fines|tardes|mañanas)\b)"
    r"|(?<!\s)\s+[ye]\s+(?=(?:la |el )?(?i:cruz roja|banco de alimentos|protección civil)\b)")
# Tras un nombre que se basta solo, también acaba donde empieza un lugar («en Getafe»); tras una marca
# entera, con cualquier «y» («Cáritas y Cruz Roja», pero no «San Juan y San Pablo»).
_LUGAR = re.compile(r"(?<!\s)\s+(?=en\s+(?:[A-ZÁÉÍÓÚÑ]|(?:el|la|los|las|un|una|mi)\b))")
_Y_OTRA = re.compile(r"(?<!\s)\s+[ye]\s+")
_MARCAS = frozenset(("caritas", "manos unidas", "opus dei", "testigos de jehova", "ccoo",
                     "comisiones obreras",
                     "ugt", "cgt", "csif", "psoe", "aecc", "atelsam"))
_SOCIEDAD = re.compile(r"[^;:()|·\n]{0,60}?\bS\.?[LA]\.?U?\.?(?!\w)")
_APARTADO_SI = re.compile(r"(?:voluntariado|otras actividades|actividades|colaboraciones)\b[^,.]{0,30}$")
_APARTADO_NO = re.compile(
    r"(?:experiencia|formacion|educacion|estudios|idiomas|habilidades|competencias|aptitudes|otros datos"
    r"|datos|perfil|certificaciones|cursos|proyectos|resumen|sobre mi)\b[^,.]{0,30}$")
# Apartados que también cierran el de voluntariado; no cuentan para la cabecera de un documento.
_CIERRA = re.compile(
    r"(?:trayectoria|historial|vida laboral|empleos?|carrera profesional|practicas|publicaciones|referencias"
    r"|premios|conocimientos|informacion adicional)\b[^,.]{0,30}$")
_AUN_REVELA = re.compile(
    rf"(?<!\w)(?:cateques?is\w*|vih|{_LGTB}|lesbian\w*|personas trans|catolic\w+|cristian\w+"
    r"|islam\w*|parroquia\w*|iglesia|catequistas?)(?!\w)")
_SOLO_REVELA = re.compile(_REVELA)
# Los espacios de delante, solo desde donde empiezan: sin eso, un hueco largo tarda al cuadrado.
_TRAMO = re.compile(r"((?:(?<!\s)\s+)?(?:[,;|·•]|\s[-–—]\s)\s*)")
_VINETA = re.compile(r"^[\s#*•·>\-–—]*")


def _mismo_largo(texto: str) -> str:
    """Sin tildes ni mayúsculas y con una letra por letra, para cortar el original por las posiciones."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[0] for c in texto)


def _primer_corte(patron: re.Pattern, linea: str, desde: int) -> int:
    for corte in patron.finditer(linea, desde):
        sigue = corte.groupdict().get("sigue")
        if not (sigue and _SOLO_REVELA.fullmatch(_mismo_largo(sigue))):   # «de gays y lesbianas», no
            return corte.start()
    return len(linea)


def _entidades(linea: str, plano: str) -> list[tuple[int, int, re.Match]]:
    """Cada nombre de entidad de la línea: dónde empieza (con su artículo), dónde acaba y lo hallado.
    Cada corte se busca una vez y el nombre no se mira más allá: sin eso, una línea larga tarda al
    cuadrado."""
    halladas, desde, siguiente = [], 0, {}
    while m := _CABEZA.search(plano, desde):   # tras cortar un nombre, lo que sigue se vuelve a mirar
        cabeza, palabra = m.end("cabeza"), linea[m.start("nombre"):m.end("cabeza")]
        cortes = [_SIGUE_OTRA_COSA]
        if _UN_SOLO.fullmatch(m["cabeza"]):
            cortes.append(_LUGAR)
        if m["cabeza"] in _MARCAS:
            cortes.append(_Y_OTRA)
        for patron in cortes:
            if siguiente.get(patron, -1) < cabeza:
                siguiente[patron] = _primer_corte(patron, linea, cabeza)
        m = _ENTIDAD.match(plano, m.start(), min(siguiente[p] for p in cortes))
        inicio, desde = m.start("nombre"), max(m.end(), cabeza)
        if m["cabeza"] == "orgullo" and not palabra[0].isupper():
            continue   # «con orgullo» no es el Orgullo
        if m["cabeza"] in _PROPIOS and not (
                palabra[0].isupper() and linea[cabeza:].lstrip()[:1].isupper()):
            continue   # «niños con autismo» habla de a quién ayudaba
        if not _ENTIDAD_LGTB.search(m["nombre"]) and _SOCIEDAD.match(linea, inicio):
            continue   # «Partido Doble SL» es una empresa
        halladas.append((m.start(), m.end(), m))
    return halladas


def _es_voluntariado(plano: str) -> bool:
    """La línea lo dice. «Colaboré con» solo cuenta si lo que sigue en la frase es la entidad: en «Abogada en
    UGT. Colaboré con el área jurídica», UGT es un empleo (D-388)."""
    if _DICE_VOLUNTARIA.search(plano):
        return True
    for m in re.finditer(r"\bcolabor\w*", plano):
        frase = _FIN_DE_FRASE.split(plano[m.start():m.start() + 200])[0]
        for n in re.finditer(r"\b(?:con|en)\s+", frase):
            if _ENTIDAD.match(frase, n.end()) or _AUN_REVELA.search(frase[n.end():]):
                return True
    return False


def _continua(linea: str, siguiente: str) -> bool:
    """Si la siguiente puede ser la misma frase partida, como la parte un PDF."""
    titulo = _VINETA.sub("", _plano(linea)).rstrip(" :*")
    if linea.lstrip().startswith("#") or _APARTADO_SI.match(titulo) or _APARTADO_NO.match(titulo):
        return False
    resto = siguiente.strip()
    if resto[:1].islower():
        return True
    return resto[:1].isalnum() and bool(
        re.search(r"\b(?:de|del|la|las|los|el|y|e|en|contra|san|santa|santo|con|para|a|al|por|un|una)\s*$",
                  _mismo_largo(linea)))


def _frases(cuerpos: list[str]) -> list[list[int]]:
    """Las líneas de cada frase: se juntan solo si el nombre de una entidad cruza el salto o lo sigue."""
    frases, i = [], 0
    while i < len(cuerpos):
        hasta, unida = i, cuerpos[i].rstrip()
        candidata = unida
        for j in range(i + 1, min(i + 4, len(cuerpos))):
            if not _continua(cuerpos[j - 1], cuerpos[j]):
                break
            salto = len(candidata)
            candidata = f"{candidata} {cuerpos[j].strip()}"
            plano = _mismo_largo(candidata)
            # cruza el salto, o empieza justo en la línea siguiente de una frase sin acabar
            if any(a < salto < b or a == salto + 1 for a, b, _ in _entidades(candidata, plano)):
                hasta, unida = j, candidata
        frases.append(list(range(i, hasta + 1)) if unida else [i])
        i = hasta + 1
    return frases


def _solo_dice_voluntaria(plano: str) -> bool:
    """La línea de al lado de la entidad: dice que era un voluntariado y no nombra otro sitio."""
    sitio = _ENTIDAD.search(plano) or re.search(r"\ben\b", plano)
    return bool(_VOLUNTARIADO.search(plano)) and not sitio


def _cambiar_entidades(linea: str, voluntariado: bool) -> str:
    for inicio, fin, m in reversed(_entidades(linea, _mismo_largo(linea))):
        if not (voluntariado or _ENTIDAD_LGTB.search(m["nombre"])):
            continue
        previo = {"del ": "de ", "al ": "a "}.get(m["art"], "")
        nuevo = previo + NEUTRO
        if _VINETA.fullmatch(linea, 0, inicio):
            nuevo = nuevo[0].upper() + nuevo[1:]
        linea = linea[:inicio] + nuevo + linea[fin:]
    return linea


# «Catequista» ya revela la religión: su papel pasa a «Voluntariado» (RF-15.47).
_CATEQUISTA = re.compile(
    r"(?:(?P<sido>\b(?:fui|he sido|era|soy) )|(?P<como> como | de (?=catequista\b))"
    r"|(?P<voluntaria>(?<=\bvoluntari[oa]) )"
    r"|(?P<inicio>^[\s#*•·>\-–—]*|[,;:|·•(–—]\s*|\s[ye] ))"
    r"catequistas?\b(?P<grado> de (?:primera )?(?:(?:pos)?comunion|confirmacion))?")


def _cambiar_catequista(linea: str, suplir: bool) -> str:
    """Con `suplir`, si la línea no nombraba una entidad, queda dicho que fue en una."""
    for m in reversed(list(_CATEQUISTA.finditer(_mismo_largo(linea)))):
        if m["sido"]:
            nuevo = "hago voluntariado" if m["sido"] == "soy " else "hice voluntariado"
            if linea[m.start()].isupper():
                nuevo = nuevo[0].upper() + nuevo[1:]
        elif m["inicio"] is not None:
            resto = linea[m.start():m.end("inicio")]
            nuevo = resto + ("Voluntariado" if linea[m.end("inicio")].isupper() else "voluntariado")
        else:   # «voluntaria catequista», «como catequista»: sobra
            nuevo = ""
        despues = linea[m.end():]
        if suplir and NEUTRO not in _mismo_largo(linea) and not despues.startswith(" en "):
            nuevo += f" en {NEUTRO}"
        linea = linea[:m.start()] + nuevo + despues
    return linea


# Solo donde decía «catequista»: en un empleo, «confirmación de pedidos» no revela nada.
_SACRAMENTO = re.compile(
    r"\b(?:(?:pos)?comunion(?:es)?|confirmacion(?:es)?|(?:pre)?bautism\w+|sacrament\w+)\b")
_HASTA_ELLA = re.compile(rf"^(?:.*\b{NEUTRO}|.*?\bvoluntari\w+)\b")
_FECHA_AL_FINAL = re.compile(r"(?: (?:desde|en|de))? (?:19|20)\d\d(?: ?[-–] ?(?:19|20)?\d\d)?\.?$")


def _quitar_sacramentos(linea: str) -> str:
    """El tramo que nombra un sacramento se quita; si es el que dice lo que hizo,
    queda solo eso y su fecha."""
    partes = _TRAMO.split(linea)
    for i in range(len(partes) - 1, -1, -2):
        plano = _mismo_largo(partes[i])
        if not _SACRAMENTO.search(plano):
            continue
        hasta = _HASTA_ELLA.match(plano)
        if not hasta and i:
            del partes[i - 1:i + 1]
            continue
        dicho = partes[i][:hasta.end()] if hasta else ""
        if not dicho or _SACRAMENTO.search(_mismo_largo(dicho)):
            dicho = f"Voluntariado en {NEUTRO}"
        fecha = _FECHA_AL_FINAL.search(plano)
        partes[i] = dicho + (partes[i][fecha.start():] if fecha else "")
    return "".join(partes)


def _quitar_lo_que_sigue_revelando(linea: str) -> str:
    """Por tramos entre separadores; si el tramo que revela es el que dice lo que hizo, se va la línea."""
    neutra = NEUTRO in _mismo_largo(linea)

    def revela(plano: str) -> bool:   # junto a la entidad, también un tramo que solo dice «salud mental»
        return bool(_AUN_REVELA.search(plano) or (neutra and _SOLO_REVELA.fullmatch(plano.strip(" ."))))

    partes = _TRAMO.split(linea)
    if not any(revela(_mismo_largo(x)) for x in partes[::2]):
        return linea
    for i in range(len(partes) - 1, -1, -2):
        plano = _mismo_largo(partes[i])
        if not revela(plano):
            continue
        # sin el primer tramo quedaría un resto suelto («, 2017»)
        if not i or NEUTRO in plano or re.search(r"\bvoluntari|\bcolabor", plano):
            return ""
        del partes[max(i - 1, 0):i + 1]
    return "".join(partes)


def neutralizar(texto: str, voluntariado: bool = False, suplir: bool = True,
                catequista: bool = False) -> tuple[str, list[str]]:
    """El texto con «una entidad social» donde un voluntariado nombraba una entidad que puede revelar un dato
    delicado, y las líneas, tal como estaban, que ha cambiado o quitado. Una entidad LGTBI cambia siempre
    (D-388). Con `voluntariado`, todo el texto lo es (una actividad del perfil). Sin `suplir`, «catequista» no
    añade la entidad: ya la nombra otro campo del mismo dato. Con `catequista`, lo dice otro campo."""
    lineas = texto.splitlines(keepends=True)
    cuerpos = [unicodedata.normalize("NFC", x.rstrip("\r\n")) for x in lineas]
    frases = _frases(cuerpos)
    unidas = [" ".join([cuerpos[f[0]].rstrip(), *(cuerpos[i].strip() for i in f[1:])]) if f[1:]
              else cuerpos[f[0]] for f in frases]
    planos = [_mismo_largo(x) for x in unidas]
    llenas = [i for i, p in enumerate(planos) if p.strip()]
    salida, cambiadas, apartado = list(lineas), [], False
    for n, i in enumerate(llenas):
        titulo = _VINETA.sub("", planos[i]).rstrip(" :*")
        if _APARTADO_SI.match(titulo):
            apartado = True
        elif _APARTADO_NO.match(titulo) or _CIERRA.match(titulo) or unidas[i].startswith("# "):
            apartado = False
        es = voluntariado or apartado or _es_voluntariado(planos[i])
        if not es:
            m = _ENTIDAD.search(planos[i])
            al_lado = llenas[max(n - 1, 0):n] + llenas[n + 1:n + 2]
            es = bool(m) and not _VINETA.sub("", planos[i][:m.start()]) and any(
                _solo_dice_voluntaria(planos[j]) for j in al_lado)
        nueva = _cambiar_entidades(unidas[i], es)
        if es:
            nueva = _cambiar_catequista(nueva, suplir)
            if catequista or "catequist" in planos[i]:
                nueva = _quitar_sacramentos(nueva)
            nueva = _quitar_lo_que_sigue_revelando(nueva)
        if nueva != unidas[i]:
            primera, ultima = frases[i][0], frases[i][-1]
            fin = lineas[ultima][len(lineas[ultima].rstrip("\r\n")):]
            for k in frases[i]:
                salida[k] = ""
                cambiadas.append(lineas[k].strip())
            salida[primera] = nueva + fin if nueva else ""
    return ("".join(salida) if cambiadas else texto), cambiadas


def neutralizar_dato(dato: dict, actividad: bool = False) -> tuple[dict, bool]:
    """Un dato del perfil (puesto, empresa, descripción y su cita) con la entidad neutra, y si ha cambiado.
    Lo que dice un campo («Voluntaria») vale para los demás."""
    textos = [v for k, v in dato.items() if k != "origen" and isinstance(v, str)]
    es = actividad or any(_es_voluntariado(_mismo_largo(v)) for v in textos)
    suplir = not any(NEUTRO in p or _entidades(v, p) for v in textos for p in (_mismo_largo(v),))
    catequista = any("catequist" in _mismo_largo(v) for v in textos)
    nuevo = {k: (neutralizar(v, es, suplir, catequista)[0] or (NEUTRO if v else v)
                 if k != "origen" and isinstance(v, str) else v)
             for k, v in dato.items()}
    origen = dato.get("origen")
    if isinstance(origen, dict) and isinstance(origen.get("fragmento"), str):
        fragmento = neutralizar(origen["fragmento"], es, catequista=catequista)[0]
        nuevo["origen"] = {**origen, "fragmento": fragmento or NEUTRO}
    return nuevo, nuevo != dato


def limpiar(texto: str) -> tuple[str, list[str]]:
    """El texto de un documento subido sin datos delicados, y las líneas, tal como estaban, que se han quitado
    o cambiado (RF-15.5 y 15.6). Esas líneas solo se le enseñan a ella: no se guardan.

    Las bajas se cubren sobre el texto entero, nunca línea a línea: un PDF parte el motivo en dos (T37)."""
    texto = neutralizar(texto)[0]   # RF-15.47: antes que lo demás
    antes = texto.splitlines(keepends=True)
    despues = cubrir_bajas(texto).splitlines(keepends=True)
    cabecera = {i for i in _cabecera(despues) if _es_dato_de_cabecera(_plano(despues[i]))}
    quedan: list[str] = []
    tocadas: set[int] = set()   # posiciones en `antes`
    if antes == despues:   # sin bajas que cubrir: comparar miles de líneas iguales tarda al cuadrado
        cambios = [("equal", 0, len(antes), 0, len(despues))]
    else:
        cambios = difflib.SequenceMatcher(None, antes, despues, autojunk=False).get_opcodes()
    for tipo, i1, i2, j1, j2 in cambios:
        if tipo != "equal":
            tocadas.update(range(i1, i2))
        for k, linea in enumerate(despues[j1:j2]):
            if not (j1 + k in cabecera or tiene_dato_delicado(linea)):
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
    texto = neutralizar(texto)[0]
    quedan: list[str] = []
    quitadas: list[str] = []
    for linea in texto.splitlines(keepends=True):
        if tiene_dato_delicado(linea, contado):
            quitadas.append(linea.strip())
        else:
            quedan.append(linea)
    return ("".join(quedan) if quitadas else texto), quitadas
