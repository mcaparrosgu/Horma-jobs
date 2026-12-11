"""Rúbrica de la carta en código (RF-13.8, RF-13.11; K1 a K12, S5 y S6). Código puro.
`comprobar_carta` devuelve los errores que van a la vuelta: longitud (120 a 250 palabras en 3 o 4
párrafos), párrafo de más de 90 palabras o frase media de 25 o más, nombre de la empresa y del puesto,
copia de 6 o más palabras de la oferta o de una línea del CV, tratamientos mezclados, todos los párrafos
empezando igual, un cierre con horarios, sueldo o condiciones, y una frase de la lista negra (fórmulas
rancias de los modelos en español)."""

import re

from horma.tools.rubrica_cv import COPIA_PALABRAS, _plano, copia_literal, palabras
from horma.tools.verificar_trazabilidad import FORMULAS_CORTESIA, _clave

PALABRAS_MIN, PALABRAS_MAX = 120, 250
PARRAFOS_MIN, PARRAFOS_MAX = 3, 4
PARRAFO_MAX = 90
FRASE_MEDIA_MAX = 25

# K12: fórmulas rancias y de autoalabanza. El prompt del redactor sale de aquí (D-331, F4).
LISTA_NEGRA: tuple[str, ...] = (
    "me dirijo a usted",
    "me dirijo a ustedes",
    "me es grato",
    "a la espera de sus noticias",
    "se despide atentamente",
    "quedo a su disposición",
    "quedo a tu disposición",
    "espero tener la oportunidad",
    "profesional proactiv",
    "empresa líder",
    "mi perfil encaja perfectamente",
    "mis habilidades encajarían",
    "pasión",
    "entusiasmo",
    "mi mejor carta de presentación",
)
_USTED = re.compile(r"\b(usted|ustedes|su disposicion|le agradezco|quedo a su)\b")
_TU = re.compile(r"\b(tu|tus|te|ti|vuestra|vuestro|vuestras|vuestros|vosotros|vosotras|os)\b")
_VOSOTROS = re.compile(r"\b(vuestra|vuestro|vuestras|vuestros|vosotros|vosotras)\b")
_USTEDES = re.compile(r"\b(ustedes|su equipo|sus instalaciones)\b")
_CONDICIONES = re.compile(
    r"\b(horario|horarios|sueldo|salario|euros|jornada|vacaciones|incorporacion inmediata)\b"
)
_FRASES = re.compile(r"(?<=[.!?])\s+")
_SEGMENTOS = re.compile(r"[·|—–]| - ")
_MAYUSCULA = r"[A-ZÁÉÍÓÚÜÑ][\wÁÉÍÓÚÜÑáéíóúüñ]*"
# Nombre propio: palabras con mayúscula que no abren línea ni frase.
_PROPIO = re.compile(rf"(?<=[\wáéíóúüñ,;] ){_MAYUSCULA}(?: {_MAYUSCULA})*")
_ANIO = re.compile(r"\b(?:19|20)\d{2}\b")


def datos_propios(cv: str) -> tuple[str, ...]:
    """Cargos, empresas, nombres propios y años del CV: nombrarlos no es copiarlo (D-331, F2)."""
    datos: list[str] = []
    for linea in cv.splitlines():
        texto = linea.replace("**", "").lstrip("#-*+• ").strip()
        if _SEGMENTOS.search(texto):
            datos += [x.strip() for x in _SEGMENTOS.split(texto)]
        datos += _PROPIO.findall(texto) + _ANIO.findall(texto)
    return tuple(dict.fromkeys(x for x in datos if x))


def partes_de_la_carta(contenido: str) -> tuple[str, list[str], str]:
    """(saludo, párrafos del cuerpo, despedida). El saludo es la primera línea; la despedida, la última si
    es una fórmula de cortesía o una línea muy corta."""
    lineas = [x.strip() for x in contenido.splitlines() if x.strip()]
    if not lineas:
        return "", [], ""
    saludo = (
        lineas[0]
        if lineas[0].endswith(":") or lineas[0].endswith(",") or len(palabras(lineas[0])) <= 8
        else ""
    )
    cuerpo = lineas[1:] if saludo else lineas
    despedida = ""
    if cuerpo and (
        _clave(cuerpo[-1]) in {_clave(f) for f in FORMULAS_CORTESIA} or len(palabras(cuerpo[-1])) <= 3
    ):
        despedida = cuerpo[-1]
        cuerpo = cuerpo[:-1]
    return saludo, cuerpo, despedida


def _clave_saludo(texto: str) -> str:
    return " ".join(_plano(texto).replace(",", " ").replace(":", " ").split())


def comprobar_carta(
    contenido: str,
    oferta: str,
    titulo: str = "",
    empresa: str = "",
    lineas_del_cv: tuple[str, ...] = (),
    saludo_esperado: str | None = None,
    datos_del_cv: tuple[str, ...] = (),
) -> list[str]:
    errores: list[str] = []
    saludo, parrafos, despedida = partes_de_la_carta(contenido)
    if saludo_esperado and _clave_saludo(saludo) != _clave_saludo(saludo_esperado):
        errores.append(f"El saludo debe ser «{saludo_esperado}», con el nombre tal cual está en la oferta.")
    n = sum(len(palabras(p)) for p in parrafos)
    if n < PALABRAS_MIN or n > PALABRAS_MAX:
        errores.append(f"La carta tiene {n} palabras (entre {PALABRAS_MIN} y {PALABRAS_MAX}).")
    if not PARRAFOS_MIN <= len(parrafos) <= PARRAFOS_MAX:
        errores.append(f"La carta tiene {len(parrafos)} párrafos (entre {PARRAFOS_MIN} y {PARRAFOS_MAX}).")
    for p in parrafos:
        if (k := len(palabras(p))) > PARRAFO_MAX:
            errores.append(f"Un párrafo tiene {k} palabras (máximo {PARRAFO_MAX}): «{p[:40]}…»")
    frases = [f for p in parrafos for f in _FRASES.split(p) if palabras(f)]
    if frases and (media := n / len(frases)) >= FRASE_MEDIA_MAX:
        errores.append(f"Las frases son largas (media de {media:.0f} palabras): usa frases más cortas.")
    plano = _plano(contenido)
    if empresa and _plano(empresa) not in plano:
        errores.append(f"La carta no nombra la empresa «{empresa}».")
    if titulo and _plano(titulo) not in plano:
        errores.append(f"La carta no nombra el puesto «{titulo}».")
    cuerpo = "\n".join(parrafos)
    propios = (titulo, empresa, *datos_del_cv)
    if copia := copia_literal(cuerpo, "\n".join([oferta, *lineas_del_cv]), COPIA_PALABRAS, propios):
        errores.append(f"Copia palabras seguidas de la oferta o del CV: «{copia}».")
    errores += tratamientos_mezclados(contenido)
    inicios = [palabras(p)[:2] for p in parrafos if palabras(p)]
    if len(inicios) >= 3 and all(i == inicios[0] for i in inicios):
        errores.append("Todos los párrafos empiezan igual.")
    if (
        despedida
        and _CONDICIONES.search(_plano(despedida))
        or (parrafos and _CONDICIONES.search(_plano(parrafos[-1])))
    ):
        errores.append("El cierre habla de horarios, sueldo o condiciones: pide solo la entrevista.")
    errores += [f"Frase de la lista negra: «{x}»." for x in LISTA_NEGRA if _plano(x) in plano]
    return errores


def tratamientos_mezclados(contenido: str) -> list[str]:
    """«Vosotros» y «ustedes» no se mezclan; tampoco «tú» y «usted» (S6)."""
    plano = _plano(contenido)
    if _VOSOTROS.search(plano) and _USTEDES.search(plano):
        return ["La carta mezcla «vosotros» y «ustedes»."]
    if re.search(r"\b(usted|ustedes)\b", plano) and re.search(
        r"\b(tu|tus|te|ti|contigo|vuestra|vuestro|vuestras|vuestros)\b", plano
    ):
        return ["La carta mezcla el tuteo y el trato de usted."]
    return []
