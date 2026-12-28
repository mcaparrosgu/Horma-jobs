"""Descarga de páginas públicas: condiciones de uso y `robots.txt` al calificar fuentes, y la dirección que
pega un usuario (RF-14.46)."""
import ipaddress
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

from horma.tools import validar_url as validacion
from horma.tools.robots import USER_AGENT
from horma.tools.validar_url import Resolvedor, validar_url

Descargador = Callable[[str], str]
MAX_BYTES = 2_000_000
# ASCII: las cabeceras HTTP no admiten tildes.
AGENTE_HTTP = "HormaBot/0.1 (calificacion de fuentes de empleo)"

# Por prioridad: primero las condiciones de uso; el aviso legal o el Impressum, como último recurso.
_PATRONES = [
    re.compile(r"t[ée]rminos|condiciones|terms|\btos\b|nutzungsbedingungen|\bagb\b|conditions", re.I),
    re.compile(r"aviso[ -]?legal|legal|impressum", re.I),
]


class NoEncontrada(Exception):
    """La página respondió 404 o 410."""


class Prohibida(Exception):
    """La página respondió 403: el portal no deja el acceso automático."""


def descargar_http(url: str, timeout: float = 15.0, *, transporte: httpx.BaseTransport | None = None,
                   resolver: Resolvedor | None = None) -> str:
    """El cuerpo de la página. Cada salto de redirección se valida antes de pedirlo (spec 014, T21)."""
    actual = url
    with httpx.Client(follow_redirects=False, timeout=timeout, transport=transporte,
                      headers={"User-Agent": AGENTE_HTTP}) as c:
        for _ in range(_MAX_SALTOS):
            if validar_url(actual, resolver) is not None:
                raise Prohibida(actual)
            with c.stream("GET", actual) as r:
                if r.status_code in _REDIRECCIONES and (destino := r.headers.get("location")):
                    actual = urljoin(actual, destino)
                    continue
                if r.status_code in (404, 410):
                    raise NoEncontrada(url)
                if r.status_code == 403:
                    raise Prohibida(url)
                r.raise_for_status()
                cuerpo = b""
                for trozo in r.iter_bytes():
                    cuerpo += trozo
                    if len(cuerpo) > MAX_BYTES:
                        break
                return cuerpo[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")
    raise Prohibida(url)


_REDIRECCIONES = {301, 302, 303, 307, 308}
_MAX_SALTOS = 5


def seguir_redireccion(url: str, *, timeout: float = 8.0, max_saltos: int = 5,
                       transporte: httpx.BaseTransport | None = None,
                       resolver: Resolvedor | None = None) -> str:
    """La dirección final de un enlace. Solo `GET`, sin leer el cuerpo y con un máximo de saltos.
    Cada salto se valida antes de pedirlo (https, dominio público, portal no vetado): si no pasa, se
    devuelve esa dirección sin tocarla."""
    actual = url
    with httpx.Client(follow_redirects=False, timeout=timeout, transport=transporte,
                      headers={"User-Agent": AGENTE_HTTP}) as c:
        for _ in range(max_saltos):
            if validar_url(actual, resolver) is not None:
                return actual
            with c.stream("GET", actual) as r:
                destino = r.headers.get("location")
                if r.status_code not in _REDIRECCIONES or not destino:
                    return actual
            actual = urljoin(actual, destino)
    return actual


class _Enlaces(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.enlaces: list[tuple[str, str]] = []
        self._href: str | None = None
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._texto = []

    def handle_data(self, data):
        if self._href is not None:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.enlaces.append((self._href, "".join(self._texto).strip()))
            self._href = None


_ARCHIVOS = (".zip", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".xml", ".json", ".jpg", ".png")


def enlace_condiciones(html: str, base: str) -> str | None:
    """El enlace más probable a las condiciones de uso del portal, en el mismo dominio."""
    p = _Enlaces()
    p.feed(html)
    host = urlsplit(base).hostname
    for patron in _PATRONES:
        for href, texto in p.enlaces:
            absoluto = urljoin(base, href)
            if urlsplit(absoluto).path.lower().endswith(_ARCHIVOS):
                continue
            if urlsplit(absoluto).hostname != host or not absoluto.startswith("https://"):
                continue
            if patron.search(texto) or patron.search(urlsplit(absoluto).path):
                return absoluto
    return None


def url_robots(url: str) -> str:
    partes = urlsplit(url)
    return f"{partes.scheme}://{partes.netloc}/robots.txt"


MAX_BYTES_ENLACE = 3_000_000
_ESPERA_POR_PETICION = 8.0


class DemasiadoGrande(Exception):
    """La respuesta pasa del tope, o viene comprimida más de una vez."""


class FueraDePlazo(Exception):
    """Se acabó el tiempo de la lectura."""


@dataclass(frozen=True)
class Pagina:
    url: str  # la dirección final, tras las redirecciones
    estado: int
    texto: str


def pedir_seguro(url: str, *, plazo: float, permitida: Callable[[str], bool] | None = None,
                 max_bytes: int = MAX_BYTES_ENLACE, transporte: httpx.BaseTransport | None = None,
                 resolver: Resolvedor | None = None) -> Pagina:
    """`GET` de una dirección que no es de fiar. Cada salto se valida antes de pedirlo y la conexión va a la
    IP validada (un DNS que cambie después no se usa). Sin cookies ni proxies; `plazo` es un instante de
    `time.monotonic()`. Devuelve cualquier estado: quien llama decide qué hacer con él."""
    actual = url
    for _ in range(_MAX_SALTOS):
        resueltas: list[str] = []

        def anotar(host: str, vistas: list[str] = resueltas) -> list[str]:
            vistas.extend((resolver or validacion._resolver)(host))
            return vistas

        if validar_url(actual, anotar) is not None or (permitida and not permitida(actual)):
            raise Prohibida(actual)
        quedan = plazo - time.monotonic()
        if quedan <= 0:
            raise FueraDePlazo(url)
        destino = httpx.URL(actual)
        nombre = destino.raw_host.decode("ascii")
        ip = min(resueltas, key=lambda i: ipaddress.ip_address(i.split("%")[0]).version)
        # Un cliente por salto: una conexión reutilizada llevaría el certificado comprobado para otro nombre.
        with httpx.Client(follow_redirects=False, timeout=min(quedan, _ESPERA_POR_PETICION), trust_env=False,
                          transport=transporte, limits=httpx.Limits(max_keepalive_connections=0)) as c:
            with c.stream("GET", destino.copy_with(host=ip),
                          headers={"User-Agent": USER_AGENT, "Host": destino.netloc.decode("ascii"),
                                   "Accept-Encoding": "gzip, deflate", "Accept-Language": "es-ES,es;q=0.9"},
                          extensions={"sni_hostname": nombre}) as r:
                if r.status_code in _REDIRECCIONES and (salto := r.headers.get("location")):
                    actual = urljoin(actual, salto)
                    continue
                return Pagina(actual, r.status_code, _cuerpo(r, max_bytes, plazo))
    raise Prohibida(url)


def _cuerpo(r: httpx.Response, max_bytes: int, plazo: float) -> str:
    if "," in r.headers.get("content-encoding", ""):
        raise DemasiadoGrande("comprimida más de una vez")
    partes, total = [], 0
    for trozo in r.iter_bytes():
        total += len(trozo)
        if total > max_bytes:
            raise DemasiadoGrande(f"más de {max_bytes} bytes")
        if time.monotonic() > plazo:
            raise FueraDePlazo("la respuesta no acaba")
        partes.append(trozo)
    try:
        return b"".join(partes).decode(r.charset_encoding or "utf-8", errors="replace")
    except LookupError:  # la web dice una codificación que no existe
        return b"".join(partes).decode("utf-8", errors="replace")
