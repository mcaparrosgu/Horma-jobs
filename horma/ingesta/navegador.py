"""Navegador (RF-14.24), solo para las fuentes con `via = navegador`. Scrapy no ejecuta JavaScript: en las
webs que pintan sus ofertas en el navegador no hay nada que leer en la respuesta.

La página se pide primero con Scrapy (`robots.txt`, ritmo, 403 y captcha, como siempre) y, si el dato ya viene
en un JSON suyo, no se abre nada. Playwright solo está en la imagen `ingestor-navegador`."""
import asyncio
import logging
import time
from contextlib import asynccontextmanager

from horma.ingesta.conectores.base import Conector
from horma.ingesta.middlewares import bloqueo
from horma.ingesta.scrapy_base import USER_AGENT
from horma.tools import candidatura_url, dominio

BLOQUEADOS = {"image", "font", "media"}
PETICIONES = {"document", "xhr", "fetch"}  # lo que cuenta como una petición de la fuente para la pausa
ESPERA_MS = 60_000
ASENTAR_MS = 3_000
REINTENTO_CLIC_MS = 10_000
log = logging.getLogger("horma.ingesta")


class ClicSinExito(TimeoutError):
    """El botón existe pero no llegó a ser pulsable ni tras desplazarlo. Es un `TimeoutError` de Python: quien
    lee con `_paso` lo trata como pestaña colgada (se corta y retoma por su página, o error si no avanzó)."""


@asynccontextmanager
async def _pestana(excluidos, antes=None):
    """Un solo contexto, sin disfraces: se presenta como Horma (D-105)."""
    from playwright.async_api import async_playwright  # solo existe en la imagen con navegador

    async def guardia(ruta):
        peticion = ruta.request
        if peticion.resource_type in BLOQUEADOS or candidatura_url.excluida(peticion.url, list(excluidos)):
            await ruta.abort()
        else:
            if antes:
                await antes(peticion)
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
    contestó 403, 429 o 503 a algo de lo que pintaba.

    Pausa (RF-14.3, D-246): se cuenta desde la última petición al servidor de la fuente, no desde
    que la página termina de pintarse. Cada gesto espera lo que falte antes de su primera petición;
    si no hace ninguna, no espera. `tras_scrapy`: el listado y el `robots.txt` se acaban de pedir
    a ese mismo servidor."""

    def __init__(self, pagina=None, pausa_s: float = 0, tras_scrapy: bool = False, reloj=time.monotonic,
                 dormir=asyncio.sleep):
        self.pagina, self.bloqueo = None, None
        self.pausa_s, self._reloj, self._dormir = pausa_s, reloj, dormir
        self._ultima = reloj() if tras_scrapy else None
        self._dominio = None
        self._espera = None
        if pagina is not None:
            self.atar(pagina)

    def atar(self, pagina) -> None:
        self.pagina = pagina
        pagina.on("response", self._respuesta)
        pagina.on("requestfinished", self._terminada)

    def _suya(self, peticion) -> bool:
        """Una petición de datos al servidor de la fuente (no una imagen ni un recurso de otro dominio)."""
        if peticion.resource_type not in PETICIONES:
            return False
        if self._dominio is None:
            self._dominio = dominio.registrable(self.pagina.url if self.pagina.url.startswith("http")
                                                else peticion.url)
        return dominio.registrable(peticion.url) == self._dominio

    def _nuevo_gesto(self) -> None:
        self._espera = None

    async def antes(self, peticion) -> None:
        """Antes de dejar salir cada petición: la primera de un gesto espera lo que falte hasta la pausa."""
        if not self._suya(peticion):
            return
        if self._espera is None:
            falta = 0 if self._ultima is None else self._ultima + self.pausa_s - self._reloj()
            self._espera = asyncio.ensure_future(self._dormir(falta) if falta > 0 else asyncio.sleep(0))
        await self._espera
        self._ultima = self._reloj()

    def _terminada(self, peticion) -> None:
        if self._suya(peticion):
            self._ultima = self._reloj()

    def _respuesta(self, r) -> None:
        if (r.status in (403, 429, 503) and r.request.resource_type in PETICIONES
                and dominio.registrable(r.url) == dominio.registrable(self.pagina.url)):
            self.bloqueo = str(r.status)

    @property
    def url(self) -> str:
        return self.pagina.url

    async def ir(self, url: str, espera: str) -> str:
        self._nuevo_gesto()
        await self.pagina.goto(url, wait_until="networkidle", timeout=ESPERA_MS)
        return await self._pintada(espera)

    async def pulsar(self, selector: str, n: int, espera: str) -> str:
        self._nuevo_gesto()
        boton = self.pagina.locator(selector).nth(n)
        try:
            await boton.click()
        except Exception as e:  # noqa: BLE001 - el TimeoutError de Playwright no es el de Python
            if type(e).__name__ != "TimeoutError":
                raise
            log.warning("clic sin éxito en %s nº %s; se reintenta tras desplazarlo", selector, n)
            try:
                await boton.scroll_into_view_if_needed(timeout=REINTENTO_CLIC_MS)
                await boton.click(timeout=REINTENTO_CLIC_MS)
            except Exception as e2:  # noqa: BLE001
                if type(e2).__name__ != "TimeoutError":
                    raise
                raise ClicSinExito(f"{selector} nº {n}") from e2
        return await self._pintada(espera)

    async def releer(self, espera: str) -> str:
        """Espera un poco más y vuelve a leer la página: la web tarda a veces en repintarse tras un clic."""
        return await self._pintada(espera)

    async def volver(self, espera: str) -> str:
        self._nuevo_gesto()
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
async def abrir(excluidos=(), pausa_s: float = 0):
    sesion = Sesion(pausa_s=pausa_s, tras_scrapy=True)
    async with _pestana(excluidos, sesion.antes) as pagina:
        sesion.atar(pagina)
        yield sesion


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
