"""Normaliza la respuesta de una fuente a ofertas en texto crudo (RF-1.2) y calcula huellas."""
import hashlib
import html
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from html.parser import HTMLParser

MAX_TEXTO = 20000
# (campo del mapeo, etiqueta en el texto). El título va solo en la primera línea.
_CAMPOS = [("empresa", "Empresa"), ("ubicacion", "Ubicación"), ("contrato", "Contrato"),
           ("remoto", "Remoto"), ("salario", "Salario"), ("fecha", "Publicada"), ("url", "URL")]
_BLOQUES = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section",
            "article", "header", "footer", "table"}


class _Texto(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self._ignorar = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "template"):
            self._ignorar += 1
        elif tag in _BLOQUES:
            self.partes.append("\n")
        if tag == "li":
            self.partes.append("- ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template"):
            self._ignorar = max(0, self._ignorar - 1)
        elif tag in _BLOQUES:
            self.partes.append("\n")

    def handle_data(self, data):
        if not self._ignorar:
            self.partes.append(data)


def html_a_texto(contenido: str) -> str:
    p = _Texto()
    p.feed(contenido)
    p.close()
    lineas = (re.sub(r"[ \t\r\f\v]+", " ", ln).strip() for ln in "".join(p.partes).split("\n"))
    return "\n".join(ln for ln in lineas if ln)


def huella(texto: str) -> str:
    """Igual para dos textos que solo difieren en mayúsculas o espacios."""
    normal = re.sub(r"\s+", " ", texto.casefold()).strip()
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


def huella_analisis(texto: str) -> str:
    """La huella sin la fecha de publicación ni la URL de la cabecera: si no cambia, no hace falta reanalizar
    (D-174)."""
    cabecera, separador, resto = texto.partition("\n\n")
    fijas = [x for x in cabecera.split("\n") if not x.startswith(("Publicada: ", "URL: "))]
    return huella("\n".join(fijas) + separador + resto)


def fecha_publicada(texto: str) -> date | None:
    """El día de la línea «Publicada: …» de la cabecera del texto; None si falta o no es una fecha ISO."""
    cabecera = texto.partition("\n\n")[0]
    if not (m := re.search(r"^Publicada: (\d{4}-\d{2}-\d{2})", cabecera, re.MULTILINE)):
        return None
    try:
        return date.fromisoformat(m.group(1))
    except ValueError:
        return None


def obtener(datos, ruta: str | None):
    """Valor en la ruta `a.b.0.c`; None si no existe."""
    if not ruta or ruta == "$":  # «$» = la raíz (la respuesta es la propia lista)
        return datos
    actual = datos
    for parte in ruta.split("."):
        if isinstance(actual, dict):
            actual = actual.get(parte)
        elif isinstance(actual, list) and parte.isdigit() and int(parte) < len(actual):
            actual = actual[int(parte)]
        else:
            return None
    return actual


def items(respuesta, mapeo: dict[str, str]) -> list[dict]:
    lista = obtener(respuesta, mapeo.get("lista"))
    return [x for x in lista if isinstance(x, dict)] if isinstance(lista, list) else []


def _valor(item: dict, ruta: str):
    """Valor de un campo del mapeo: «=texto» es un texto fijo (p. ej. la empresa de Greenhouse)."""
    return ruta[1:] if ruta.startswith("=") else obtener(item, ruta)


def _como_texto(campo: str, valor) -> str | None:
    if valor is None or valor == "" or valor == []:
        return None
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if campo == "fecha" and isinstance(valor, int | float):
        return datetime.fromtimestamp(valor, tz=UTC).date().isoformat()
    if isinstance(valor, list):
        return ", ".join(str(x) for x in valor if x not in (None, ""))
    if isinstance(valor, dict):
        return None
    return html.unescape(str(valor)).strip()


def a_fecha_hora(valor) -> datetime | None:
    """Instante a partir de un epoch o un texto ISO (sin zona = UTC); None si no se entiende."""
    try:
        if isinstance(valor, int | float) and not isinstance(valor, bool):
            return datetime.fromtimestamp(valor, tz=UTC)
        if isinstance(valor, str) and valor.strip():
            d = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=UTC)
    except (ValueError, OverflowError, OSError):
        pass
    return None


@dataclass(frozen=True)
class OfertaNormalizada:
    texto: str
    id_externo: str
    url: str | None
    caduca: datetime | None = None
    # Lo que el filtro y el lugar miran sin releer el texto (RF-14.12, RF-14.14).
    datos: dict = field(default_factory=dict, compare=False)


def _ubicacion(item: dict, mapeo: dict[str, str]) -> str | None:
    """La ubicación de la oferta. Un código numérico no es un lugar (ECyL): se cuenta como ausente, y la
    fuente puede dar su lugar por defecto en `ubicacion_defecto` («=Castilla y León, España»)."""
    valor = _como_texto("ubicacion", _valor(item, mapeo["ubicacion"])) if "ubicacion" in mapeo else None
    if valor and valor.replace(" ", "").isdigit():
        valor = None
    if not valor and "ubicacion_defecto" in mapeo:
        valor = _como_texto("ubicacion", _valor(item, mapeo["ubicacion_defecto"]))
    return valor


def oferta_a_texto(item: dict, mapeo: dict[str, str]) -> OfertaNormalizada:
    titulo = _como_texto("titulo", obtener(item, mapeo.get("titulo"))) or "Oferta sin título"
    lineas = [titulo]
    for campo, etiqueta in _CAMPOS:
        valor = _ubicacion(item, mapeo) if campo == "ubicacion" else (
            _como_texto(campo, _valor(item, mapeo[campo])) if campo in mapeo else None)
        if valor:
            lineas.append(f"{etiqueta}: {valor}")
    descripcion = obtener(item, mapeo.get("descripcion")) if "descripcion" in mapeo else None
    if isinstance(descripcion, str) and descripcion.strip():
        if "&lt;" in descripcion or "&#60;" in descripcion:  # Greenhouse y Adecco lo escapan
            descripcion = html.unescape(descripcion)
        lineas += ["", html_a_texto(descripcion)]
    texto = "\n".join(lineas)[:MAX_TEXTO]
    id_bruto = obtener(item, mapeo["id"]) if "id" in mapeo else None
    url = _como_texto("url", obtener(item, mapeo["url"])) if "url" in mapeo else None
    caduca = a_fecha_hora(obtener(item, mapeo["caduca"])) if "caduca" in mapeo else None
    datos = {campo: _como_texto(campo, _valor(item, mapeo[campo]))
             for campo in ("titulo", "pais", "url_candidatura") if campo in mapeo}
    if "ubicacion" in mapeo or "ubicacion_defecto" in mapeo:
        datos["ubicacion"] = _ubicacion(item, mapeo)
    datos["fecha"] = _valor(item, mapeo["fecha"]) if "fecha" in mapeo else None
    datos["remoto"] = _valor(item, mapeo["remoto"]) if "remoto" in mapeo else None
    datos["descripcion"] = isinstance(descripcion, str) and bool(html_a_texto(descripcion))
    return OfertaNormalizada(texto=texto, id_externo=str(id_bruto) if id_bruto else huella(texto),
                             url=url, caduca=caduca, datos=datos)


def normalizar_pregunta(texto: str) -> str:
    """La pregunta sin tildes, signos ni mayúsculas y con espacios juntos: «¿Dónde?» y «donde» coinciden."""
    plano = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", plano.casefold())).strip()
