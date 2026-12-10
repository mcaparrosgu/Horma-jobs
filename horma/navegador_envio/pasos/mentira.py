"""Los pasos fijos del portal de mentira (spec 011, RF-11.17b): selectores y orden fijos, sin modelo. Un
captcha se detecta por su selector y no se toca. Playwright solo existe en la imagen con navegador."""
import base64
import os
from collections.abc import Callable
from contextlib import contextmanager
from urllib.parse import urlsplit

CAPTCHA = ".g-recaptcha, .h-captcha, .cf-turnstile"
BOTON = "form button"
ESPERA_MS = 20_000


class PortalCaido(Exception):
    """El portal contestó con un error."""


def _origen(url: str) -> tuple[str, str]:
    u = urlsplit(url)
    return u.scheme, u.netloc


class ConductorDeMentira:
    def __init__(self, base_api: str):
        self.origen = _origen(base_api)

    @contextmanager
    def _pagina(self, url: str):
        """Un navegador por paso, sin disfraces, que solo puede pedir cosas a la API."""
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            navegador = p.chromium.launch(channel=os.environ.get("HORMA_CHROMIUM_CANAL") or None)
            try:
                contexto = navegador.new_context(service_workers="block")
                contexto.route("**/*", lambda ruta: ruta.continue_()
                               if _origen(ruta.request.url) == self.origen else ruta.abort())
                pagina = contexto.new_page()
                pagina.set_default_timeout(ESPERA_MS)
                respuesta = pagina.goto(url)
                if respuesta is None or respuesta.status >= 400:
                    raise PortalCaido
                yield pagina
            finally:
                navegador.close()

    def leer(self, url: str) -> dict:
        with self._pagina(url) as pagina:
            return {"html": pagina.content(), "captcha": pagina.locator(CAPTCHA).count() > 0}

    def enviar(self, url: str, respuestas: list[dict], ficheros: dict[str, str],
               pedir_permiso: Callable[[], bool]) -> dict | None:
        with self._pagina(url) as pagina:
            if pagina.locator(CAPTCHA).count():
                return {"captcha": True}
            for r in respuestas:
                if r["valor"]:
                    self._rellenar(pagina, r["campo"], r["valor"], ficheros)
            if not pedir_permiso():
                return None
            with pagina.expect_navigation() as vuelta:
                pagina.click(BOTON)
            if vuelta.value.status >= 400:
                raise PortalCaido
            if not pagina.get_by_role("heading", name="Gracias").count():
                return {}   # no dice que haya llegado: queda sin confirmar
            return {"captura": base64.b64encode(pagina.screenshot(full_page=True)).decode()}

    @staticmethod
    def _rellenar(pagina, campo: str, valor: str, ficheros: dict[str, str]) -> None:
        control = pagina.locator(f'[id="{campo}"]')
        tipo = control.evaluate("e => e.tagName === 'SELECT' ? 'select' : e.type")
        if tipo == "file":
            nombre = valor.removesuffix(".pdf")
            control.set_input_files({"name": f"{nombre}.pdf", "mimeType": "application/pdf",
                                     "buffer": base64.b64decode(ficheros[nombre])})
        elif tipo == "checkbox":
            control.check()
        elif tipo == "select":
            control.select_option(label=valor)
        else:
            control.fill(valor)
