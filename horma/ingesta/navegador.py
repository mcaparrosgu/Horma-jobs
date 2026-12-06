"""Navegador (RF-14.24), solo para las fuentes con `via = navegador`. Scrapy no ejecuta JavaScript: en las
webs que pintan sus ofertas en el navegador no hay nada que leer en la respuesta.

La página se pide primero con Scrapy (`robots.txt`, ritmo, 403 y captcha, como siempre) y, si el dato ya viene
en un JSON suyo, no se abre nada. Playwright solo está en la imagen `ingestor-navegador`."""
import asyncio
import logging
from contextlib import asynccontextmanager

from horma.ingesta.conectores.base import Conector
from horma.ingesta.middlewares import bloqueo
from horma.ingesta.scrapy_base import USER_AGENT
from horma.tools import candidatura_url, dominio

BLOQUEADOS = {"image", "font", "media"}
ESPERA_MS = 60_000
ASENTAR_MS = 3_000
log = logging.getLogger("horma.ingesta")


@asynccontextmanager
async def _pestana(excluidos):
    """Un solo contexto, sin disfraces: se presenta como Horma (D-105)."""
    from playwright.async_api import async_playwright  # solo existe en la imagen con navegador

    async def guardia(ruta):
        peticion = ruta.request
        if peticion.resource_type in BLOQUEADOS or candidatura_url.excluida(peticion.url, list(excluidos)):
            await ruta.abort()
        else:
            await ruta.continue_()

    async with async_playwright() as p:
        navegador = await p.chromium.launch()
        try:
            contexto = await navegador.new_context(user_agent=USER_AGENT, service_workers="block")
            await contexto.route("**/*", guardia)
            yield await contexto.new_page()
        finally:
            try:  # con la pestaña colgada, cerrar tampoco contesta
                await asyncio.wait_for(navegador.close(), 30)
            except TimeoutError:
                log.warning("el navegador no cerró a tiempo")


async def renderizar(url: str, excluidos=()) -> tuple[int, str]:
    """Código HTTP y HTML ya pintado."""
    async with _pestana(excluidos) as pagina:
        respuesta = await pagina.goto(url, wait_until="networkidle", timeout=ESPERA_MS)
        return respuesta.status, await pagina.content()


class Sesion:
    """Una pestaña que se maneja como la usaría una persona: abrir, pulsar y volver. `bloqueo` dice si la web
    contestó 403, 429 o 503 a algo de lo que pintaba."""

    def __init__(self, pagina):
        self.pagina, self.bloqueo = pagina, None
        pagina.on("response", self._respuesta)

    def _respuesta(self, r) -> None:
        if (r.status in (403, 429, 503) and r.request.resource_type in ("document", "xhr", "fetch")
                and dominio.registrable(r.url) == dominio.registrable(self.pagina.url)):
            self.bloqueo = str(r.status)

    @property
    def url(self) -> str:
        return self.pagina.url

    async def ir(self, url: str, espera: str) -> str:
        await self.pagina.goto(url, wait_until="networkidle", timeout=ESPERA_MS)
        return await self._pintada(espera)

    async def pulsar(self, selector: str, n: int, espera: str) -> str:
        await self.pagina.locator(selector).nth(n).click()
        return await self._pintada(espera)

    async def volver(self, espera: str) -> str:
        await self.pagina.go_back()
        return await self._pintada(espera)

    async def _pintada(self, espera: str) -> str:
        await self.pagina.wait_for_timeout(ASENTAR_MS)  # la web pinta después de que calle la red
        await self.pagina.wait_for_load_state("networkidle", timeout=ESPERA_MS)
        if not self.bloqueo:
            try:
                await self.pagina.wait_for_selector(espera, state="attached", timeout=ESPERA_MS // 2)
            except Exception as e:  # noqa: BLE001 - quien lee decide: captcha, vacío o fallo
                log.warning("no apareció «%s»: %s", espera, type(e).__name__)
        return await self.pagina.content()


@asynccontextmanager
async def abrir(excluidos=()):
    async with _pestana(excluidos) as pagina:
        yield Sesion(pagina)


class Navegador(Conector):
    """Base de las fuentes con navegador: cada una dice cómo se leen sus ofertas."""

    def del_json(self, pagina: str) -> list[dict] | None:
        """Las ofertas del JSON que trae la página; None si no lo trae."""
        raise NotImplementedError

    def del_dom(self, pagina: str) -> list[dict]:
        """Las ofertas de la página ya pintada."""
        raise NotImplementedError

    async def _leer(self) -> None:
        url = self.trabajo.fuente.url
        r = await self.pedir(url)
        self.exigir_200(r)
        ofertas = self.del_json(r.text)
        if ofertas is None:
            estado, pagina = await renderizar(url, getattr(self, "excluidos", []))
            if motivo := ("403" if estado == 403 else bloqueo(pagina)):  # RT-17: no se insiste
                raise self.parte.parar(f"{url} → {motivo}", no_apta=True)
            if estado != 200:
                raise self.parte.parar(f"{url} → {estado}")
            ofertas = self.del_dom(pagina)
        mapeo = self.trabajo.fuente.mapeo
        for o in ofertas:
            self.emitir(o, mapeo)
        self.parte.completa = True
