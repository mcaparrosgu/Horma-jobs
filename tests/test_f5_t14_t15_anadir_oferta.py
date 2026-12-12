"""Fase 5 · T14-T15: pestaña «Añadir oferta» y marca «Añadida por ti» en Ofertas (RF-5.3b/c/e)."""
from pathlib import Path

import pytest
from conftest import respuesta_analizador
from fastapi.testclient import TestClient

from horma.llm.simulado import ProveedorSimulado
from horma.web.main import crear_app
from horma.web.queue import worker
from horma.web.services import ofertas as servicio

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
TAX = {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "junior", "stack": []}


class IdentidadFalsa:
    async def redirigir(self, request, redirect_uri):
        from starlette.responses import RedirectResponse
        return RedirectResponse("https://accounts.google.test/auth")

    async def sub_desde_callback(self, request) -> str:
        return request.query_params["code"]


def leer(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_el_formulario_sale_de_la_portada_y_vive_en_la_ventana_de_ofertas():
    index, app_js = leer("index.html"), leer("catalogo.js")
    assert "<textarea" not in index and "Procesar oferta" not in index and 'id="formulario"' not in index
    assert "formulario" not in app_js
    nueva = leer("ofertas.html")   # RF-10.6b: «+ Añadir oferta» abre una ventana
    assert "<textarea" in nueva and 'id="formulario-texto"' in nueva and 'id="pestanas"' in nueva
    assert '<dialog id="ventana-anadir" class="ventana"' in nueva and "+ Añadir oferta" in nueva
    assert "/static/ofertas.js" in nueva and "<script>" not in nueva
    js = leer("ofertas.js")
    assert '"/ofertas"' in js and "POST" in js and "/api/recomendaciones" in js
    assert "innerHTML" not in js and "insertAdjacentHTML" not in js
    assert not (ESTATICOS / "anadir-oferta.html").exists()


@pytest.mark.bd
def test_la_pagina_se_sirve_con_sesion_y_sin_ella_va_a_la_portada(motor_app, bd_limpia):
    app = crear_app(engine=motor_app, identidad=IdentidadFalsa())
    c = TestClient(app, follow_redirects=False)
    assert c.get("/ofertas").status_code == 302
    assert c.get("/auth/google/callback?code=google-A").status_code == 302
    r = c.get("/ofertas")
    assert r.status_code == 200 and '<script src="/static/ofertas.js"' in r.text
    r = c.get("/anadir-oferta")   # RF-10.1e: la dirección antigua lleva a la ventana abierta
    assert r.status_code == 308 and r.headers["location"] == "/ofertas#anadir"


@pytest.mark.bd
def test_ofertas_marca_como_propia_solo_a_su_duena(motor_app, bd_limpia, monkeypatch):
    monkeypatch.setenv("HORMA_ADMINS", "google-A,google-B")
    from horma import config
    config.ajustes.cache_clear()
    app = crear_app(engine=motor_app, identidad=IdentidadFalsa())
    ana, berta = (TestClient(app, follow_redirects=False) for _ in range(2))
    ana.get("/auth/google/callback?code=google-A")
    berta.get("/auth/google/callback?code=google-B")
    servicio.recibir(motor_app, "Oferta del catálogo")
    h = {"X-CSRF-Token": ana.get("/api/yo").json()["csrf"]}
    texto = "Camarera de sala. Publicada 2026-11-01. Turnos."
    assert ana.post("/ofertas", headers=h, json={"texto": texto}).status_code == 201
    juicio = {"generica": False, "fraude": False}
    prov = ProveedorSimulado([respuesta_analizador({"titulo": "Del catálogo"}, juicio, TAX)])
    while worker.procesar_una(motor_app, prov, resolver=None):
        pass
    marcas = {o["id"]: o["propia"] for o in ana.get("/api/ofertas").json()}
    assert sorted(marcas.values()) == [False, True]
    assert [o["propia"] for o in berta.get("/api/ofertas").json()] == [False]
    assert "Añadida por una usuaria" in leer("catalogo.js")
    config.ajustes.cache_clear()
