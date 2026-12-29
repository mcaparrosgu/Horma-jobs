"""Graba UNA VEZ el esqueleto del formulario público de una vacante (spec 011, RF-11.37 a 11.37c; D-429).

Uso: `uv run --with playwright python scripts/grabar_formulario.py <url>` (con el Chrome instalado:
`HORMA_CHROMIUM_CANAL=chrome`). Lee el robots.txt, abre la página con Chromium y el User-Agent de Horma,
corta toda petición que no sea GET, ignora el formulario de cookies, pulsa como mucho «Apply» (aunque lleve a
otra página de Teamtailor; D-453) y escribe en la salida el esqueleto (JSON). No rellena, no sube archivos, no
acepta cookies ni condiciones, no envía, no reintenta y no escribe en disco: la página vive solo en memoria.
Con robots.txt que veta, captcha, cuenta o error, para y lo dice (código 2)."""
import json
import os
import sys
import urllib.request
from urllib.parse import urlsplit

from horma.tools.esqueleto_formulario import (
    es_de_teamtailor,
    esqueleto,
    grabar,
    peticion_permitida,
    primer_apply,
)
from horma.tools.robots import USER_AGENT

ESPERA_MS = 20_000


def leer_robots(url: str) -> str | None:
    u = urlsplit(url)
    destino = f"{u.scheme}://{u.netloc}/robots.txt"
    peticion = urllib.request.Request(destino, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(peticion, timeout=20) as r:  # noqa: S310 - https de la vacante elegida
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return "" if e.code == 404 else None   # sin robots.txt no hay restricciones; otro error, no se sabe
    except OSError:
        return None


def abrir(url: str) -> str:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navegador = p.chromium.launch(channel=os.environ.get("HORMA_CHROMIUM_CANAL") or None)
        try:
            contexto = navegador.new_context(user_agent=USER_AGENT, service_workers="block")
            contexto.route("**/*", lambda ruta: ruta.continue_()
                           if peticion_permitida(ruta.request.method) else ruta.abort())
            pagina = contexto.new_page()
            pagina.set_default_timeout(ESPERA_MS)
            respuesta = pagina.goto(url)
            if respuesta is None or respuesta.status >= 400:
                raise ConnectionError("la página no respondió bien")
            if not esqueleto(pagina.content())["formularios"]:   # el de cookies no cuenta
                textos = pagina.locator("a, button").all_inner_texts()
                if (i := primer_apply(textos)) is not None:
                    pagina.locator("a, button").nth(i).click()   # una sola pulsación, solo «Apply»
                    pagina = contexto.pages[-1]
                    pagina.wait_for_load_state("networkidle")
                    if not es_de_teamtailor(pagina.url):
                        raise ConnectionError("«Apply» sacó de Teamtailor")
            return pagina.content()
        finally:
            navegador.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: grabar_formulario.py <url de una vacante de career.teamtailor.com>")
    resultado = grabar(sys.argv[1], leer_robots, abrir)
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    sys.exit(2 if "parada" in resultado else 0)
