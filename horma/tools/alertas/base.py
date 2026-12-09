"""Lo común de los lectores de alertas (RF-11.36b): código puro, sin red, base ni modelo. Del correo solo
salen los campos de `OfertaAlerta`: ni sus enlaces, ni el saludo, ni correos o teléfonos."""
import re
from dataclasses import dataclass
from email.message import EmailMessage
from html.parser import HTMLParser

LARGO_EXTRACTO = 500

_ENLACE = re.compile(r"(?:https?://|www\.)\S+", re.I)
_CORREO = re.compile(r"[^\s<>()]+@[^\s<>()]+\.\w+")
_TELEFONO = re.compile(r"(?<![\d.,])(?:\+\d{1,3}[\s.-]?)?[6789](?:[\s.-]?\d){8}(?![.,]?\d)")
_MILES = re.compile(r"\d\.\d{3}(?!\d)")  # «60.000-70.000» es un sueldo, no un teléfono


@dataclass(frozen=True)
class OfertaAlerta:
    portal: str
    titulo: str
    empresa: str = ""
    lugar: str = ""
    salario: str = ""
    extracto: str = ""
    id_externo: str = ""
    enlace: str = ""  # construido desde el id, nunca el del correo (RF-11.36c)


def limpiar(texto: str) -> str:
    t = _CORREO.sub(" ", _ENLACE.sub(" ", texto))
    t = _TELEFONO.sub(lambda m: m[0] if _MILES.search(m[0]) else " ", t)
    return " ".join(t.split())


def cuerpo(mensaje: EmailMessage, tipo: str) -> str:
    parte = mensaje.get_body((tipo,))
    if parte is None or parte.get_content_subtype() != tipo:
        return ""
    return parte.get_content().replace("\r\n", "\n")


class _Eventos(HTMLParser):
    """El HTML como una lista de enlaces `("a", destino, texto)` y textos sueltos `("t", "", texto)`."""

    def __init__(self):
        super().__init__()
        self.eventos: list[tuple[str, str, str]] = []
        self._enlace: list[str] | None = None
        self._saltar = 0

    def handle_starttag(self, etiqueta, atributos):
        if etiqueta in ("style", "script", "title"):
            self._saltar += 1
        elif etiqueta == "a":
            self._enlace = [dict(atributos).get("href") or "", ""]

    def handle_endtag(self, etiqueta):
        if etiqueta in ("style", "script", "title"):
            self._saltar -= 1
        elif etiqueta == "a" and self._enlace:
            self.eventos.append(("a", self._enlace[0], " ".join(self._enlace[1].split())))
            self._enlace = None

    def handle_data(self, datos):
        if self._saltar or not datos.strip():
            return
        if self._enlace:
            self._enlace[1] += datos
        else:
            self.eventos.append(("t", "", " ".join(datos.split())))


def eventos_html(html: str) -> list[tuple[str, str, str]]:
    lector = _Eventos()
    lector.feed(html)
    return lector.eventos
