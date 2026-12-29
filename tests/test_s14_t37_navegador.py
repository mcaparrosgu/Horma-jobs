"""Spec 014 · T37 (RF-14.24): el navegador, solo si el dato no viene ya en un JSON de la página."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import asyncio
import json
import sys
import types
from pathlib import Path

import pytest
from ingesta_falsa import ApiFalsa, Web, fuente
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import activar

from horma import ingesta
from horma.ingesta import navegador, pasada
from horma.web.db import sesion_sistema
from horma.web.services import ingesta as servicio

RAIZ = Path(__file__).resolve().parents[1]
CON_JSON = '<script id="datos" type="application/json">[{"id": "1", "t": "Cajero"}]</script>'


class Inventada(navegador.Navegador):
    name = "inventada"

    def del_json(self, pagina):
        if 'id="datos"' not in pagina:
            return None
        datos = json.loads(pagina.split('type="application/json">')[1].split("</script>")[0])
        return [{"id": d["id"], "title": d["t"], "description": "Texto.", "location": "Madrid",
                 "url": f"https://empleo.test/{d['id']}"} for d in datos]

    def del_dom(self, pagina):
        return self.del_json(pagina) or []


def _pasada(monkeypatch, pagina, pintada=None):
    abiertas = []

    async def renderizar(url, excluidos=()):
        abiertas.append(url)
        return 200, pintada

    monkeypatch.setitem(pasada.CONECTORES, "inventada", Inventada)
    monkeypatch.setattr(navegador, "renderizar", renderizar)
    api = ApiFalsa()
    f = fuente(url="https://empleo.test/ofertas", conector="inventada", via="navegador")
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": None}, "fuente": f},
                     Web({"empleo.test/ofertas": pagina}).http())
    return api, api.cierres[-1], abiertas


def test_con_el_json_en_la_pagina_no_se_abre_el_navegador(monkeypatch):
    api, fin, abiertas = _pasada(monkeypatch, CON_JSON)
    assert [o.datos["titulo"] for o in api.publicadas] == ["Cajero"] and fin["completa"] and not abiertas


def test_sin_json_se_abre_el_navegador(monkeypatch):
    api, fin, abiertas = _pasada(monkeypatch, "<div id='app'></div>", pintada=CON_JSON)
    assert abiertas == ["https://empleo.test/ofertas"] and len(api.publicadas) == 1 and fin["completa"]


def test_un_captcha_al_pintar_para_la_fuente(monkeypatch):
    api, fin, _ = _pasada(monkeypatch, "<div></div>", pintada='<div class="g-recaptcha"></div>')
    assert api.paradas and "captcha" in api.paradas[0] and not api.publicadas and not fin["completa"]


# --- el navegador por dentro, con un Playwright inventado ----------------------------------------
class _Ruta:
    def __init__(self, tipo, url):
        self.request = types.SimpleNamespace(resource_type=tipo, url=url)
        self.hecho = None

    async def abort(self):
        self.hecho = "cortada"

    async def continue_(self):
        self.hecho = "sigue"


def test_renderizar_se_identifica_bloquea_imagenes_y_letras_y_no_pide_lo_excluido(monkeypatch):
    visto = {"rutas": [_Ruta("image", "https://empleo.test/a.png"), _Ruta("font", "https://empleo.test/a.woff"),
                       _Ruta("script", "https://empleo.test/a.js"), _Ruta("xhr", "https://vetado.es/x")]}

    class Pagina:
        async def goto(self, url, **kw):
            for r in visto["rutas"]:
                await visto["guardia"](r)
            return types.SimpleNamespace(status=200)

        async def content(self):
            return "<html></html>"

    class Contexto:
        async def route(self, patron, guardia):
            visto["guardia"] = guardia

        async def new_page(self):
            return Pagina()

    class Chromium:
        async def launch(self, **kw):
            visto["lanzado"] = kw
            return self

        async def new_context(self, **kw):
            visto["contexto"] = kw
            return Contexto()

        async def close(self):
            visto["cerrado"] = True

    class Playwright:
        async def __aenter__(self):
            return types.SimpleNamespace(chromium=Chromium())

        async def __aexit__(self, *a):
            return False

    modulo = types.SimpleNamespace(async_playwright=Playwright)
    monkeypatch.setitem(sys.modules, "playwright", types.SimpleNamespace(async_api=modulo))
    monkeypatch.setitem(sys.modules, "playwright.async_api", modulo)
    estado, pagina = asyncio.run(navegador.renderizar("https://empleo.test/", ["vetado.es"]))
    assert (estado, pagina) == (200, "<html></html>") and visto["cerrado"]
    assert visto["contexto"]["user_agent"] == "HormaBot/0.1 (robot@hormajobs.com)"
    assert [r.hecho for r in visto["rutas"]] == ["cortada", "cortada", "sigue", "cortada"]


# --- cada imagen, sus fuentes --------------------------------------------------------------------
@pytest.mark.bd
@pytest.mark.usefixtures("bd_limpia")
def test_las_fuentes_con_navegador_solo_se_entregan_al_ingestor_con_navegador(motor_app):
    activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set via='navegador' where nombre='arbeitnow'"))
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado) "
                       "select id, 'pendiente' from fuentes where nombre='arbeitnow'"))
    assert servicio.reclamar_ejecucion(motor_app) is None
    assert servicio.reclamar_ejecucion(motor_app, navegador=True)["fuente"]["nombre"] == "arbeitnow"


def test_la_imagen_con_navegador_va_aparte_y_con_un_solo_contexto():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    servicio_ = compose.split("ingestor-navegador:")[1].split("\nvolumes:")[0]
    assert 'profiles: ["navegador"]' in servicio_ and "env_file" not in servicio_
    assert 'HORMA_INGESTA_NAVEGADOR: "1"' in servicio_ and 'HORMA_INGESTA_MAX_PASADAS: "1"' in servicio_
    assert "playwright install" in (RAIZ / "docker" / "navegador.Dockerfile").read_text(encoding="utf-8")
    # La base «slim» no trae libatomic1 y el instalador de Playwright no arranca sin ella.
    receta = (RAIZ / "docker" / "navegador.Dockerfile").read_text(encoding="utf-8")
    assert "libatomic1" in receta.split("playwright install")[0]
    assert "playwright" not in (RAIZ / "Dockerfile").read_text(encoding="utf-8")


def test_el_numero_de_pasadas_a_la_vez_se_ajusta_en_env():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    ingestor = compose.split("\n  ingestor:")[1].split("\n  ingestor-navegador:")[0]
    assert "HORMA_INGESTA_MAX_PASADAS: ${HORMA_INGESTA_MAX_PASADAS:-4}" in ingestor
