"""RT-15 y D-104 (`robots.txt`) y RT-17 (429, 503, 403, captcha e inicio de sesión)."""
import asyncio
import logging
import random
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from protego import Protego
from scrapy import Request
from scrapy.exceptions import IgnoreRequest
from scrapy.utils.asyncio import sleep
from scrapy.utils.httpobj import urlparse_cached

log = logging.getLogger("horma.ingesta")

AGENTE = "HormaBot"
AGENTES_IA = ("ClaudeBot", "Claude-Web", "Claude-User", "anthropic-ai", "GPTBot", "OAI-SearchBot",
              "ChatGPT-User", "PerplexityBot", "Google-Extended", "CCBot")
_SIN_ENTRADA_IA = re.compile(r"(?im)^\s*content-signal\s*:[^#\n]*\bai-input\s*=\s*no\b")
_CAPTCHA = re.compile(r"g-recaptcha|h-captcha|hcaptcha\.com|cf-challenge|challenge-platform|captcha-delivery",
                      re.I)
_SESION = re.compile(r"<input[^>]+type\s*=\s*['\"]?password", re.I)
REINTENTOS = 3
ESPERA_MAXIMA = 900  # segundos: si piden más, la ejecución queda en error y no se espera dentro


class Parada(IgnoreRequest):
    """La ejecución se detiene: no se hace ninguna petición más."""


@dataclass
class Parte:
    """Cómo acabó la pasada. Vale el primer motivo."""
    motivo: str | None = None
    no_apta: bool = False

    def parar(self, motivo: str, *, no_apta: bool = False) -> Parada:
        if self.motivo is None:
            self.motivo, self.no_apta = motivo, no_apta
            log.warning("parada%s: %s", " (fuente no apta)" if no_apta else "", motivo)
        return Parada(self.motivo)


def bloqueo(texto: str) -> str | None:
    """Motivo si una página es un captcha o un inicio de sesión."""
    if _CAPTCHA.search(texto):
        return "la página es un captcha"
    if _SESION.search(texto):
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
        if request.meta.get("es_robots"):
            return
        url = urlparse_cached(request)
        base = f"{url.scheme}://{url.netloc}"
        async with self.cerrojos.setdefault(base, asyncio.Lock()):
            if base not in self.reglas:
                self.reglas[base] = await self._leer(base, url.hostname)
        if arana.parte.motivo:
            raise Parada(arana.parte.motivo)
        reglas = self.reglas[base]
        if reglas is None or arana.licencia_abierta:
            return
        if not reglas.can_fetch(request.url, AGENTE):
            raise arana.parte.parar(f"robots.txt de {url.netloc} veta esta ruta a todos los robots",
                                    no_apta=True)
        for agente in AGENTES_IA:
            if not reglas.can_fetch(request.url, agente):
                raise arana.parte.parar(f"robots.txt de {url.netloc} veta a agentes de IA ({agente})",
                                        no_apta=True)

    async def _leer(self, base: str, host: str) -> Protego | None:
        arana = self.crawler.spider
        peticion = Request(f"{base}/robots.txt", meta={"es_robots": True}, dont_filter=True)
        try:
            r = await self.crawler.engine.download_async(peticion)
        except Parada:
            raise
        except Exception as e:  # noqa: BLE001 - sin robots.txt no se pide nada en esta pasada
            raise arana.parte.parar(f"robots.txt de {host} no se pudo leer ({type(e).__name__})") from e
        if r.status >= 500:  # veto total, solo en esta pasada: la fuente sigue activa
            raise arana.parte.parar(f"robots.txt de {host} devolvió {r.status}: veto total en esta pasada")
        if r.status >= 400:
            return None
        texto = r.body.decode("utf-8", errors="replace")
        if _SIN_ENTRADA_IA.search(texto) and not arana.licencia_abierta:
            raise arana.parte.parar(f"robots.txt de {host} dice ai-input=no", no_apta=True)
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

    def _anotar(self, request, response) -> None:
        url = urlparse_cached(request)
        # La hora de salida, que es la que marca el ritmo: la de llegada menos lo que tardó en contestar.
        ahora = asyncio.get_running_loop().time() - request.meta.get("download_latency", 0)
        antes = self.anterior.get(url.netloc)
        self.anterior[url.netloc] = ahora
        # Sin la consulta: puede llevar la clave de la fuente.
        log.info("%s %s%s → %s · User-Agent: %s · %s", request.method, url.netloc, url.path, response.status,
                 request.headers.get("User-Agent", b"").decode("latin-1"),
                 "primera" if antes is None else f"+{ahora - antes:.1f} s")

    async def process_response(self, request, response):
        parte = self.crawler.spider.parte
        self._anotar(request, response)
        url = urlparse_cached(request)
        donde = f"{url.netloc}{url.path}"
        if response.status in (429, 503):
            hechos = request.meta.get("reintentos", 0)
            if hechos >= REINTENTOS:
                raise parte.parar(f"{donde} → {response.status} tras {REINTENTOS} reintentos")
            espera = _retry_after(response.headers.get("Retry-After"))
            if espera is None:
                espera = 2 ** (hechos + 1) * (1 + random.random() / 2)  # noqa: S311
            if espera > ESPERA_MAXIMA:
                raise parte.parar(f"{donde} → {response.status} y pide esperar {espera:.0f} s")
            await sleep(espera)
            return request.replace(meta={**request.meta, "reintentos": hechos + 1}, dont_filter=True)
        if response.status == 403:
            raise parte.parar(f"{donde} → 403", no_apta=True)
        if (response.status == 200 and not request.meta.get("es_robots")
                and b"html" in response.headers.get("Content-Type", b"")
                and (motivo := bloqueo(response.body.decode("utf-8", errors="replace")))):
            raise parte.parar(f"{donde}: {motivo}", no_apta=True)
        return response
