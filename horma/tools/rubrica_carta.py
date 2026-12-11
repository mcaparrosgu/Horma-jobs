"""Rúbrica de la carta en código (RF-13.8, RF-13.11; K1 a K12, S5 y S6). Código puro.
`comprobar_carta` devuelve los errores que van a la vuelta: longitud (120 a 250 palabras en 3 o 4
párrafos), párrafo de más de 90 palabras o frase media de 25 o más, nombre de la empresa y del puesto,
copia de 6 o más palabras de la oferta o de una línea entera del CV, tratamientos mezclados, párrafos que
empiezan todos igual, un cierre con horarios, sueldo o condiciones, y una frase de la lista negra (fórmulas
rancias de los modelos en español)."""

import re

from horma.tools.comprobaciones import Fallo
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

    def fallo(motivo: str, clave: str, trozo: str | None = None) -> None:
        errores.append(Fallo(motivo, clave, trozo))

    if saludo_esperado and _clave_saludo(saludo) != _clave_saludo(saludo_esperado):
        fallo(f"El saludo debe ser «{saludo_esperado}», con el nombre tal cual está en la oferta.",
              "carta_saludo", saludo)
    n = sum(len(palabras(p)) for p in parrafos)
    if n < PALABRAS_MIN or n > PALABRAS_MAX:
        fallo(f"La carta tiene {n} palabras (entre {PALABRAS_MIN} y {PALABRAS_MAX}).", "carta_longitud")
    if not PARRAFOS_MIN <= len(parrafos) <= PARRAFOS_MAX:
        fallo(f"La carta tiene {len(parrafos)} párrafos (entre {PARRAFOS_MIN} y {PARRAFOS_MAX}).",
              "carta_parrafos")
    for p in parrafos:
        if (k := len(palabras(p))) > PARRAFO_MAX:
            fallo(f"Un párrafo tiene {k} palabras (máximo {PARRAFO_MAX}): «{p[:40]}…»",
                  "carta_parrafo_largo", p)
    frases = [f for p in parrafos for f in _FRASES.split(p) if palabras(f)]
    if frases and (media := n / len(frases)) >= FRASE_MEDIA_MAX:
        fallo(f"Las frases son largas (media de {media:.0f} palabras): usa frases más cortas.",
              "carta_frases_largas")
    plano = _plano(contenido)
    if empresa and _plano(empresa) not in plano:
        fallo(f"La carta no nombra la empresa «{empresa}».", "carta_no_nombra")
    if titulo and _plano(titulo) not in plano:
        fallo(f"La carta no nombra el puesto «{titulo}».", "carta_no_nombra")
    cuerpo = "\n".join(parrafos)
    propios = (titulo, empresa, *datos_del_cv)
    def copiado(texto: str) -> str | None:
        return (copia_literal(texto, oferta, COPIA_PALABRAS, propios)
                or _linea_entera(texto, lineas_del_cv, propios))

    if copia := copiado(cuerpo):
        fallo(f"Copia palabras seguidas de la oferta o del CV: «{copia}».", "carta_copia",
              _frase_con(frases, copiado))
    errores += tratamientos_mezclados(contenido)
    inicios = [palabras(p)[:2] for p in parrafos if palabras(p)]
    if len(inicios) >= 3 and all(i == inicios[0] for i in inicios):
        fallo("Todos los párrafos empiezan igual.", "carta_inicios_iguales")
    if (
        despedida
        and _CONDICIONES.search(_plano(despedida))
        or (parrafos and _CONDICIONES.search(_plano(parrafos[-1])))
    ):
        fallo("El cierre habla de horarios, sueldo o condiciones: pide solo la entrevista.", "carta_cierre",
              parrafos[-1] if parrafos and _CONDICIONES.search(_plano(parrafos[-1])) else despedida)
    for x in LISTA_NEGRA:
        if _plano(x) in plano:
            fallo(f"Frase de la lista negra: «{x}».", "carta_lista_negra",
                  _frase_con([*frases, saludo, despedida], lambda f, x=x: _plano(x) in _plano(f)))
    return errores


def _tokens(texto: str, excluir: tuple[str, ...]) -> list[str]:
    """Las palabras sin tildes ni mayúsculas; cada dato propio (puesto, empresa, fechas…) queda como «|»."""
    plano = _plano(texto.replace("**", ""))
    for x in sorted((x for x in excluir if x and x.strip()), key=len, reverse=True):
        plano = re.sub(rf"(?<!\w){re.escape(_plano(x.strip()))}(?!\w)", " | ", plano)
    return re.findall(r"\||[^\W_]+", plano)


def _linea_entera(texto: str, lineas: tuple[str, ...], excluir: tuple[str, ...]) -> str | None:
    """La primera línea del CV de 6 o más palabras que está completa en `texto` (RF-17.33)."""
    dentro = f" {' '.join(_tokens(texto, excluir))} "
    for linea in lineas:
        tokens = _tokens(linea, excluir)
        if len([t for t in tokens if t != "|"]) >= COPIA_PALABRAS and f" {' '.join(tokens)} " in dentro:
            return " ".join(t for t in tokens if t != "|")
    return None


def poner_saludo(contenido: str, saludo: str) -> str:
    """La carta con el saludo de RF-13.10 (RF-17.30: lo arregla el código, sin modelo)."""
    actual = partes_de_la_carta(contenido)[0]
    if not actual:
        return f"{saludo}\n{contenido}"
    if _clave_saludo(actual) == _clave_saludo(saludo):
        return contenido
    return contenido.replace(actual, saludo, 1)


def _frase_con(frases: list[str], cumple) -> str | None:
    return next((f for f in frases if cumple(f)), None)


def tratamientos_mezclados(contenido: str) -> list[str]:
    """«Vosotros» y «ustedes» no se mezclan; tampoco «tú» y «usted» (S6)."""
    plano = _plano(contenido)
    if _VOSOTROS.search(plano) and _USTEDES.search(plano):
        return [Fallo("La carta mezcla «vosotros» y «ustedes».", "carta_tratamientos")]
    if re.search(r"\b(usted|ustedes)\b", plano) and re.search(
        r"\b(tu|tus|te|ti|contigo|vuestra|vuestro|vuestras|vuestros)\b", plano
    ):
        return [Fallo("La carta mezcla el tuteo y el trato de usted.", "carta_tratamientos")]
    return []
