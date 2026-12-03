"""Navegador (RF-14.24), solo para las fuentes con `via = navegador`. Scrapy no ejecuta JavaScript: en las
webs que pintan sus ofertas en el navegador no hay nada que leer en la respuesta.

La página se pide primero con Scrapy (`robots.txt`, ritmo, 403 y captcha, como siempre) y, si el dato ya viene
en un JSON suyo, no se abre nada. Playwright solo está en la imagen `ingestor-navegador`."""
from horma.ingesta.conectores.base import Conector
from horma.ingesta.middlewares import bloqueo
from horma.ingesta.scrapy_base import USER_AGENT
from horma.tools import candidatura_url

BLOQUEADOS = {"image", "font", "media"}
ESPERA_MS = 60_000


async def renderizar(url: str, excluidos=()) -> tuple[int, str]:
    """Código HTTP y HTML ya pintado. Un solo contexto, sin disfraces: se presenta como Horma (D-105)."""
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
            pagina = await contexto.new_page()
            respuesta = await pagina.goto(url, wait_until="networkidle", timeout=ESPERA_MS)
            return respuesta.status, await pagina.content()
        finally:
            await navegador.close()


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
