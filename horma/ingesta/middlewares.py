"""RT-15 y D-104 (`robots.txt`) y RT-17 (429, 503, 403, captcha e inicio de sesión)."""
import asyncio
import logging
import random
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

from protego import Protego
from scrapy import Request
from scrapy.exceptions import DownloadTimeoutError, IgnoreRequest
from scrapy.utils.asyncio import sleep
from scrapy.utils.httpobj import urlparse_cached

from horma.tools import candidatura_url, dominio

log = logging.getLogger("horma.ingesta")

AGENTE = "HormaBot"
AGENTES_IA = ("ClaudeBot", "Claude-Web", "Claude-User", "anthropic-ai", "GPTBot", "OAI-SearchBot",
              "ChatGPT-User", "PerplexityBot", "Google-Extended", "CCBot")
_SIN_ENTRADA_IA = re.compile(r"(?im)^\s*content-signal\s*:[^#\n]*\bai-input\s*=\s*no\b")
_CAPTCHA = re.compile(r"g-recaptcha|h-captcha|hcaptcha\.com|cf-challenge|challenge-platform|captcha-delivery",
                      re.I)
_ESTILOS = re.compile(r"(?is)<style\b.*?</style>")  # una regla CSS no es un captcha
_SESION = re.compile(r"<input[^>]+type\s*=\s*['\"]?password", re.I)
# La ventana de acceso es un modal de Bootstrap: su `modal-body` abre justo antes del formulario.
_EN_VENTANA = re.compile(r'class="modal-body"(?:(?!</div>\s*</div>\s*</div>).)*$', re.S)
REINTENTOS = 3
ESPERA_MAXIMA = 900  # segundos: si piden más, la ejecución queda en error y no se espera dentro


class Parada(IgnoreRequest):
    """La ejecución se detiene: no se hace ninguna petición más."""


class TablonVetado(IgnoreRequest):
    """Un tablón dice que no: no se vuelve a pedir; los demás siguen (D-175)."""


class TablonSinLeer(IgnoreRequest):
    """Un fallo pasajero en un tablón: se reintenta en otra pasada."""


@dataclass
class Parte:
    """Cómo acabó la pasada. Vale el primer motivo."""
    motivo: str | None = None
    no_apta: bool = False
    completa: bool = False  # la paginación terminó con evidencia (RF-14.9)
    sin_cambios: bool = False  # un 304: lo de la vez anterior sigue igual
    cortada: bool = False  # se acabó el tiempo con trabajo pendiente
    vistos: dict = field(default_factory=dict)  # id_externo, sin repetir y en orden
    peticiones: dict = field(default_factory=dict)  # código HTTP → cuántas
    fuera: int = 0  # de otro país, descartadas sin montar la oferta
    descubiertas: int | None = None  # si la lista de tablones se leyó en varias pasadas, la suma
    leidos: list = field(default_factory=list)  # tablones leídos enteros
    saltados: list = field(default_factory=list)  # tablones que han dicho que no
    retiradas: list = field(default_factory=list)  # id_externo cuya ficha responde 410
    llenas: list = field(default_factory=list)  # ejecuciones de Apify con el máximo justo (RF-14.25)
    vacias: list = field(default_factory=list)  # ejecuciones de Apify sin nada, si otras sí traen (T71)

    def parar(self, motivo: str, *, no_apta: bool = False) -> Parada:
        if self.motivo is None:
            self.motivo, self.no_apta = motivo, no_apta
            log.warning("parada%s: %s", " (fuente no apta)" if no_apta else "", motivo)
        return Parada(self.motivo)


def decir_no(arana, motivo: str) -> IgnoreRequest:
    """Veto, 403, captcha o sesión: para la fuente o, si va por tablones, salta ese (D-175)."""
    if getattr(arana, "por_tablones", False):
        return TablonVetado(motivo)
    return arana.parte.parar(motivo, no_apta=True)


def no_ahora(arana, motivo: str) -> IgnoreRequest:
    """No se puede leer el `robots.txt`: veto en esta pasada (D-173)."""
    if getattr(arana, "por_tablones", False):
        return TablonSinLeer(motivo)
    return arana.parte.parar(motivo)


def veto(arana, request, motivo: str) -> IgnoreRequest:
    """El `robots.txt` dice que no. Si se llegó por una redirección a otro dominio (la página de avería de
    Workday lleva a `community.workday.com`, que veta a todos; 5-dic), no es un «no» de la fuente: falla
    esta pasada. Dentro del mismo dominio, sí cuenta."""
    origen = (request.meta.get("redirect_urls") or [None])[0]
    if origen and dominio.registrable(origen) != dominio.registrable(request.url):
        return no_ahora(arana, f"{motivo} (tras una redirección desde {urlparse(origen).netloc})")
    return decir_no(arana, motivo)


def bloqueo(texto: str, *, acceso_en_ventana: bool = False) -> str | None:
    """Motivo si una página es un captcha o un inicio de sesión."""
    if _CAPTCHA.search(_ESTILOS.sub("", texto)):
        return "la página es un captcha"
    # Si la página enseña la oferta (`JobPosting`), su ventana de acceso no la tapa.
    if (clave := _SESION.search(texto)) and not (acceso_en_ventana and (
            '"JobPosting"' in texto or _EN_VENTANA.search(texto[:clave.start()][-3000:]))):
        return "la página pide iniciar sesión"
    return None


class Robots:
    """Antes de pedir nada a un host, su `robots.txt` (RF-14.2)."""

    def __init__(self, crawler):
        self.crawler = crawler
        self.reglas: dict[str, Protego | None] = {}
        self.cerrojos: dict[str, asyncio.Lock] = {}

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    async def process_request(self, request):
        arana = self.crawler.spider
        if arana.parte.motivo:
            raise Parada(arana.parte.motivo)
        url = urlparse_cached(request)
        # RF-14.22: ni siquiera su robots.txt. No para la fuente: otros tablones suyos siguen.
        if candidatura_url.excluida(request.url, getattr(arana, "excluidos", [])):
            raise IgnoreRequest(f"{url.netloc} está excluido")
        if request.meta.get("es_robots") or request.url == getattr(arana, "url_autorizada", None):
            return
        base = f"{url.scheme}://{url.netloc}"
        async with self.cerrojos.setdefault(base, asyncio.Lock()):
            if base not in self.reglas:
                self.reglas[base] = await self._leer(base, url.hostname, request)
        if arana.parte.motivo:
            raise Parada(arana.parte.motivo)
        reglas = self.reglas[base]
        if reglas is None or arana.licencia_abierta:
            return
        if not reglas.can_fetch(request.url, AGENTE):
            raise veto(arana, request, f"robots.txt de {url.netloc} veta esta ruta a todos los robots")
        for agente in AGENTES_IA:
            if not reglas.can_fetch(request.url, agente):
                raise veto(arana, request, f"robots.txt de {url.netloc} veta a agentes de IA ({agente})")

    async def _leer(self, base: str, host: str, request) -> Protego | None:
        arana = self.crawler.spider
        peticion = Request(f"{base}/robots.txt", meta={"es_robots": True}, dont_filter=True)
        try:
            r = await self.crawler.engine.download_async(peticion)
        except Parada:
            raise
        except Exception as e:  # noqa: BLE001 - sin robots.txt no se pide nada en esta pasada
            raise no_ahora(arana, f"robots.txt de {host} no se pudo leer ({type(e).__name__})") from e
        if r.status >= 500:  # veto total, solo en esta pasada: la fuente sigue activa
            raise no_ahora(arana, f"robots.txt de {host} devolvió {r.status}: veto total en esta pasada")
        if r.status >= 400:
            return None
        texto = r.body.decode("utf-8", errors="replace")
        if _SIN_ENTRADA_IA.search(texto) and not arana.licencia_abierta:
            raise veto(arana, request, f"robots.txt de {host} dice ai-input=no")
        reglas = Protego.parse(texto)
        if pausa := reglas.crawl_delay(AGENTE):
            descargador = self.crawler.engine.downloader
            if pausa > descargador.settings.getfloat("DOWNLOAD_DELAY"):
                descargador.per_slot_settings[host] = {"delay": pausa}
                if ranura := descargador.slots.get(host):
                    ranura.delay = pausa
        return reglas


def _retry_after(valor: bytes | None) -> float | None:
    if not valor:
        return None
    texto = valor.decode("latin-1").strip()
    if texto.isdigit():
        return float(texto)
    try:
        return max(0.0, (parsedate_to_datetime(texto) - datetime.now(UTC)).total_seconds())
    except (TypeError, ValueError):
        return None


class Reacciones:
    """429 y 503: esperar y reintentar tres veces. 403, captcha o sesión: parar (nunca otra identidad)."""

    def __init__(self, crawler):
        self.crawler = crawler
        self.anterior: dict[str, float] = {}

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    def _donde(self, request) -> str:
        url = urlparse_cached(request)
        privada = getattr(getattr(self.crawler, "spider", None), "url_autorizada", None)
        return f"{url.netloc}{'/…' if request.url == privada else url.path}"

    def _anotar(self, request, response) -> None:
        url = urlparse_cached(request)
        # La hora de salida, que es la que marca el ritmo: la de llegada menos lo que tardó en contestar.
        ahora = asyncio.get_running_loop().time() - request.meta.get("download_latency", 0)
        antes = self.anterior.get(url.netloc)
        self.anterior[url.netloc] = ahora
        # Sin la consulta: puede llevar la clave de la fuente.
        log.info("%s %s → %s · User-Agent: %s · %s", request.method, self._donde(request), response.status,
                 request.headers.get("User-Agent", b"").decode("latin-1"),
                 "primera" if antes is None else f"+{ahora - antes:.1f} s")

    def _reintentos_max(self) -> int:
        """El de Horma, salvo el que pida el conector (`reintentos_max`; 0 si cada petición se paga, T71)."""
        return getattr(getattr(self.crawler, "spider", None), "reintentos_max", REINTENTOS)

    async def process_exception(self, request, exception):
        """Una descarga que pasa de 30 s es un fallo pasajero (RT-17): espera y reintento, como un 429."""
        hechos = request.meta.get("reintentos", 0)
        maximo = self._reintentos_max()
        if not isinstance(exception, DownloadTimeoutError) or hechos >= maximo:
            return None
        await sleep(2 ** (hechos + 1) * (1 + random.random() / 2))  # noqa: S311
        return request.replace(meta={**request.meta, "reintentos": hechos + 1}, dont_filter=True)

    async def process_response(self, request, response):
        parte = self.crawler.spider.parte
        self._anotar(request, response)
        if not request.meta.get("es_robots"):
            codigo = str(response.status)
            parte.peticiones[codigo] = parte.peticiones.get(codigo, 0) + 1
        donde = self._donde(request)
        if response.status in (429, 503):
            hechos = request.meta.get("reintentos", 0)
            if hechos >= self._reintentos_max():
                raise parte.parar(f"{donde} → {response.status} tras {hechos} reintentos")
            espera = _retry_after(response.headers.get("Retry-After"))
            if espera is None:
                espera = 2 ** (hechos + 1) * (1 + random.random() / 2)  # noqa: S311
            if espera > ESPERA_MAXIMA:
                raise parte.parar(f"{donde} → {response.status} y pide esperar {espera:.0f} s")
            await sleep(espera)
            return request.replace(meta={**request.meta, "reintentos": hechos + 1}, dont_filter=True)
        arana = self.crawler.spider
        if response.status == 403 and not request.meta.get("es_robots"):
            raise decir_no(arana, f"{donde} → 403")
        if (response.status == 200 and not request.meta.get("es_robots")
                and b"html" in response.headers.get("Content-Type", b"")
                and (motivo := bloqueo(response.body.decode("utf-8", errors="replace"),
                                       acceso_en_ventana=getattr(arana, "acceso_en_ventana", False)))):
            raise decir_no(arana, f"{donde}: {motivo}")
        return response
