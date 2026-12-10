"""RT-19: correos, teléfonos y nombres de personas fuera antes de `POST /ofertas`."""
import re
from dataclasses import replace

from horma.tools import normalizar

# Campos de una fuente que son de una persona: se quitan antes de montar el texto.
CAMPOS_PERSONALES = {"nombre del consultor", "consultor", "consultant", "contacto", "contact", "recruiter",
                     "persona_contacto", "nombre_contacto", "contact_name", "contact_email",
                     "contact_phone", "telefono", "teléfono", "email", "correo"}

_URL = re.compile(r"(https?://\S+)")
_CORREO = re.compile(r"[\w.+-]+\s?(?:@|\(at\)|\[at\])\s?[\w-]+(?:\.[\w-]+)+", re.I)
_ENLACE_TELEFONO = re.compile(
    r"(?:https?://)?(?:wa\.me/|api\.whatsapp\.com/send\?phone=)\+?\d{9,15}\S*|\btel:\+?\d[\d.-]{7,16}", re.I)
_ESPANOL = re.compile(r"(?<![\w/=#.,-])(?:\(?(?:\+|00)34\)?[\s.-]?)?"
                      r"[6789]\d{1,2}(?:[\s.-]?\d{2,3}){2,3}(?![\w/]|[.,-]\d)")
_EXTRANJERO = re.compile(r"(?<![\w/=#])\+(?!34)\d{1,3}(?:[\s.-]?\d){7,12}(?![\w/])")
_IDENTIFICADOR = re.compile(
    r"\b(?:ref(?:erencia)?|id|c[oó]d(?:igo)?|exp(?:ediente)?|convocatoria|n[ºo°]|oferta)\.?\s*[:#]?\s*$",
    re.I)
_IMPORTE = re.compile(r"\s*(?:€|\$|eur\b|euros\b|usd\b)", re.I)

_NOMBRE = r"[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ'-]+"
_PERSONA = (rf"(?:(?:Sra?|Dña|D)\.\s*)?{_NOMBRE}"
            rf"(?:[ \t]+(?:(?:de|del|la)[ \t]+)?{_NOMBRE}){{0,3}}")
_NOMBRES = [re.compile(patron) for patron in (
    # Etiqueta y, en la misma línea o en la siguiente, el nombre.
    rf"((?i:nombre del consultor|persona de contacto|consultora? responsable)[ \t]*[:\n-]\s*){_PERSONA}",
    rf"((?i:\bcontacto)[ \t]*:[ \t]*){_PERSONA}",
    rf"((?i:preguntar por|contactar con|a la atenci[oó]n de|\batt\.)[ \t]*:?[ \t]*){_PERSONA}",
)]


def _telefono(m: re.Match) -> str:
    cifras = re.sub(r"\D", "", re.sub(r"^\(?(?:\+|00)34", "", m.group()))
    antes, despues = m.string[max(0, m.start() - 20):m.start()], m.string[m.end():]
    if len(cifras) != 9 or _IDENTIFICADOR.search(antes) or _IMPORTE.match(despues):
        return m.group()
    return "[teléfono]"


def limpiar(texto: str) -> str:
    texto = _ENLACE_TELEFONO.sub("[teléfono]", _CORREO.sub("[correo]", texto))
    trozos = _URL.split(texto)  # las URL (posiciones impares) no se tocan: llevan identificadores
    for i in range(0, len(trozos), 2):
        trozos[i] = _EXTRANJERO.sub("[teléfono]", _ESPANOL.sub(_telefono, trozos[i]))
    texto = "".join(trozos)
    for patron in _NOMBRES:
        texto = patron.sub(r"\1[nombre]", texto)
    return texto


def _sin_campos_personales(valor):
    if isinstance(valor, dict):
        return {k: _sin_campos_personales(v) for k, v in valor.items()
                if str(k).casefold() not in CAMPOS_PERSONALES}
    if isinstance(valor, list):
        return [_sin_campos_personales(v) for v in valor]
    return valor


MAX_EXTRACTO = 500


def _extracto(item: dict, mapeo: dict[str, str]) -> dict:
    """Las fuentes de extracto nunca guardan el texto entero (RF-14.16)."""
    descripcion = normalizar.obtener(item, mapeo.get("descripcion")) if "descripcion" in mapeo else None
    if not isinstance(descripcion, str):
        return item
    texto = " ".join(normalizar.html_a_texto(descripcion).split())
    if len(texto) > MAX_EXTRACTO:
        texto = texto[:MAX_EXTRACTO].rsplit(" ", 1)[0] + "…"
    return {**item, "_extracto": texto}


def oferta_limpia(item: dict, mapeo: dict[str, str], *,
                  extracto: bool = False) -> normalizar.OfertaNormalizada:
    """La oferta normalizada, ya sin datos personales. Sin id propio, el id es la huella del texto limpio."""
    item = _sin_campos_personales(item)
    if extracto and "descripcion" in mapeo:
        item = _extracto(item, mapeo)
        mapeo = {**mapeo, "descripcion": "_extracto"}
    o = normalizar.oferta_a_texto(item, mapeo)
    texto = limpiar(o.texto)[:normalizar.MAX_TEXTO]  # «[teléfono]» o «[correo]» pueden alargarlo
    propio = normalizar.obtener(item, mapeo["id"]) if "id" in mapeo else None
    return replace(o, texto=texto, id_externo=o.id_externo if propio else normalizar.huella(texto))
