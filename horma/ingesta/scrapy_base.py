"""Ajustes comunes de Scrapy (spec 014): User-Agent de D-105, una petición por dominio, pausa y AutoThrottle.

De verdad, con el reactor de Twisted (su descarga HTTP es la estable): una pasada por proceso. Con transporte
simulado (tests), sin reactor: cada pasada es un `asyncio.run` y se le puede cambiar el reloj."""
import asyncio
import contextvars
import logging
import os

import httpx
import scrapy
from scrapy.crawler import AsyncCrawlerProcess, AsyncCrawlerRunner
from scrapy.extensions.throttle import AutoThrottle
from scrapy.http import Headers
from scrapy.responsetypes import responsetypes

from horma.ingesta.middlewares import Parte

USER_AGENT = "HormaBot/0.1 (robot@hormajobs.com)"
TRANSPORTE: contextvars.ContextVar[httpx.Client] = contextvars.ContextVar("transporte")


class TransporteSimulado:
    """Gestor de descargas de los tests: cada petición va a un `httpx.Client` inventado, sin red."""

    lazy = False

    def __init__(self):
        self.http = TRANSPORTE.get()

    @classmethod
    def from_crawler(cls, crawler):
        return cls()

    async def download_request(self, request):
        r = self.http.request(request.method, request.url, headers=[(k.decode("latin-1"), v.decode("latin-1"))
                                       for k, valores in request.headers.items() for v in valores],
                              content=request.body or None)
        request.meta["download_latency"] = 0.0
        cabeceras = Headers([(k, v) for k, v in r.headers.multi_items() if k.lower() != "content-encoding"])
        clase = responsetypes.from_args(headers=cabeceras, url=request.url, body=r.content)
        return clase(url=request.url, status=r.status_code, headers=cabeceras, body=r.content)

    async def close(self):
        pass


class Ritmo(AutoThrottle):
    """AutoThrottle que nunca baja del `Crawl-delay` del dominio (RT-16)."""

    def _response_downloaded(self, response, request, spider):
        super()._response_downloaded(response, request, spider)
        clave, ranura = self._get_slot(request, spider)
        if ranura is not None:
            suelo = self.crawler.engine.downloader.per_slot_settings.get(clave, {}).get("delay", 0)
            ranura.delay = max(ranura.delay, suelo)


def ajustes_scrapy(pausa_s: float, simulado: bool = False) -> dict:
    ajustes = {
        "TWISTED_REACTOR_ENABLED": not simulado,
        "USER_AGENT": USER_AGENT,
        # El robots.txt lo aplica `middlewares.Robots`: el de Scrapy no conoce D-104 y deja pasar un 5xx.
        "ROBOTSTXT_OBEY": False,
        "CONCURRENT_REQUESTS": int(os.environ.get("HORMA_INGESTA_MAX_CONCURRENTES", "8")),
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "DOWNLOAD_DELAY": pausa_s,
        "DOWNLOAD_DELAY_JITTER": 0,  # el azar de Scrapy (±50 %) bajaría de la pausa mínima
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_START_DELAY": pausa_s,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
        "DOWNLOAD_TIMEOUT": 30,
        "HTTPERROR_ALLOW_ALL": True,
        "RETRY_ENABLED": False,  # RT-17 lo hace `middlewares.Reacciones`
        "COOKIES_ENABLED": False,
        "METAREFRESH_ENABLED": False,
        "HTTPPROXY_ENABLED": False,  # nunca proxies (RT-17)
        "TELNETCONSOLE_ENABLED": False,
        "REMOTE_CONTROL_ENABLED": False,  # nada escucha en un puerto dentro del ingestor
        "MEMUSAGE_ENABLED": False,
        "EXTENSIONS": {"scrapy.extensions.throttle.AutoThrottle": None,
                       "horma.ingesta.scrapy_base.Ritmo": 0},
        "DOWNLOADER_MIDDLEWARES": {"horma.ingesta.middlewares.Robots": 100,
                                   "horma.ingesta.middlewares.Reacciones": 550},
    }
    if simulado:
        gestor = "horma.ingesta.scrapy_base.TransporteSimulado"
        ajustes["DOWNLOAD_HANDLERS"] = {"http": gestor, "https": gestor}
    return ajustes


async def rastrear(arana: type[scrapy.Spider], pausa_s: float, transporte: httpx.Client, **kw) -> None:
    """Una pasada con transporte simulado."""
    TRANSPORTE.set(transporte)
    await AsyncCrawlerRunner(ajustes_scrapy(pausa_s, simulado=True)).crawl(arana, **kw)


def correr(arana: type[scrapy.Spider], pausa_s: float, transporte: httpx.Client | None = None, bucle=None,
           **kw) -> None:
    if transporte is not None:
        asyncio.run(rastrear(arana, pausa_s, transporte, **kw), loop_factory=bucle)
        return
    proceso = AsyncCrawlerProcess({**ajustes_scrapy(pausa_s), "LOG_INSTALL_ROOT_HANDLER": False})
    logging.getLogger("scrapy").setLevel(logging.WARNING)  # Scrapy lo baja a DEBUG: saldrían las claves
    proceso.crawl(arana, **kw)
    proceso.start()  # el reactor no se puede volver a arrancar en este proceso


class _Sueltas(scrapy.Spider):
    name = "sueltas"

    async def start(self):
        for url in self.urls:
            yield scrapy.Request(url, dont_filter=True)

    def parse(self, response):
        pass


async def pedir_a_la_vez(urls: list[str], pausa_s: float, transporte: httpx.Client) -> None:
    """Pide varias URL dejando que Scrapy reparta por dominio (comprobación de RT-16)."""
    await rastrear(_Sueltas, pausa_s, transporte, urls=urls, parte=Parte(), licencia_abierta=False,
                   excluidos=[])
