# ruff: noqa: F811
"""Spec 014 · T48 (RF-14.31 a 14.34): el campo «Lugares» de «Qué buscas», por la API y en la pantalla."""
from pathlib import Path

import pytest

from tests.test_f2_t15_t19_api import app, archivos, entrar  # noqa: F401  (fixtures y ayudante)

pytestmark = pytest.mark.bd

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
MADRID = {"texto": "Madrid (provincia)", "tipo": "provincia", "codigo": "28"}


def test_reconocer_lugares_no_guarda_nada_y_dice_que_hacer_con_cada_uno(app):
    c, _, _ = entrar(app)
    r = c.get("/api/preferencias/lugares", params={"q": "Madrid (provincia), Santiago, Tierra de Campos"})
    assert r.status_code == 200
    madrid, santiago, comarca = r.json()["lugares"]
    assert madrid["estado"] == "reconocido"
    assert madrid["lugar"] == {"tipo": "provincia", "codigo": "28", "nombre": "Madrid (provincia)"}
    assert santiago["estado"] == "opciones" and santiago["lugar"] is None
    assert {"tipo": "municipio", "codigo": "15078", "nombre": "Santiago de Compostela (A Coruña)"} in \
        santiago["opciones"]
    assert comarca == {"texto": "Tierra de Campos", "estado": "no_reconocido", "lugar": None, "opciones": [],
                       "hay_mas": False}
    assert c.get("/api/preferencias").json()["lugares"] == []


def test_reconocer_pide_sesion(app):
    from fastapi.testclient import TestClient

    assert TestClient(app).get("/api/preferencias/lugares", params={"q": "Madrid"}).status_code == 401


def test_los_lugares_se_guardan_con_origen_usuaria(app):
    c, h, _ = entrar(app)
    p = c.get("/api/preferencias").json()
    assert p["lugares"] == []
    remoto = {"texto": "Remoto", "tipo": "remoto", "codigo": None}
    r = c.put("/api/preferencias", headers=h, json={**p, "lugares": [MADRID, remoto]})
    assert r.status_code == 200
    g = c.get("/api/preferencias").json()
    assert g["lugares"] == [MADRID, remoto]
    assert g["origen"]["lugares"] == "usuaria"


def test_un_lugar_inventado_se_rechaza(app):
    c, h, _ = entrar(app)
    p = c.get("/api/preferencias").json()
    malo = {"texto": "Atlántida", "tipo": "municipio", "codigo": "99999"}
    assert c.put("/api/preferencias", headers=h, json={**p, "lugares": [malo]}).status_code == 422


def test_la_pantalla_tiene_el_campo_y_manda_los_lugares():
    html = (ESTATICOS / "ofertas.html").read_text(encoding="utf-8")
    js = (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")
    assert 'id="grupo-lugares"' in html and 'id="nuevo-lugar"' in html and 'id="lista-lugares"' in html
    assert "/api/preferencias/lugares" in js
    assert "nuevas.lugares" in js
