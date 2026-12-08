"""Spec 013 · T18 (RF-13.26 y RF-13.26b): elegir el diseño del PDF y su color junto a «Aprobar y descargar»
y «Descargar PDF»."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _escenario, app, archivos, entrar

from horma.tools.generar_pdf import DISENOS
from horma.web.db import sesion_de

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


@pytest.mark.bd
def test_ofrece_los_disenos_y_recuerda_el_ultimo_que_eligio(app):
    c, h, u = entrar(app)
    d = c.get("/api/perfil/disenos").json()
    assert [x["clave"] for x in d["disenos"]] == list(DISENOS) and d["actual"] == "1:grafito"
    assert d["disenos"][3]["colores"][0]["id"] == "crema" and d["disenos"][0]["color"] == "grafito"
    assert c.put("/api/perfil/diseno", headers=h, json={"diseno": "2"}).json()["actual"] == "2:cobalto"
    elegido = c.put("/api/perfil/diseno", headers=h, json={"diseno": "2:granate"}).json()
    assert elegido["actual"] == "2:granate"
    assert c.get("/api/perfil/disenos").json()["actual"] == "2:granate"
    assert c.put("/api/perfil/diseno", headers=h, json={"diseno": "nada"}).status_code == 422
    otro_fondo = c.put("/api/perfil/diseno", headers=h, json={"diseno": "2:crema"})   # color del fondo negro
    assert otro_fondo.status_code == 422
    otra, _, _ = entrar(app, "google-B")
    assert otra.get("/api/perfil/disenos").json()["actual"] == "1:grafito"   # es de cada una
    assert c.put("/api/perfil/diseno", json={"diseno": "2"}).status_code == 403   # sin CSRF


@pytest.mark.bd
def test_aprobar_con_un_diseno_lo_usa_en_los_pdf_y_lo_recuerda(app, motor_app):
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    sobrio = c.get(f"/api/candidaturas/{cid}/cv.pdf")
    assert sobrio.status_code == 403   # aún sin aprobar
    assert c.post(f"/api/candidaturas/{cid}/aprobar", headers=h, json={"diseno": "nada"}).status_code == 422
    aprobada = c.post(f"/api/candidaturas/{cid}/aprobar", headers=h, json={"diseno": "2:granate"})
    assert aprobada.status_code == 200
    assert c.get("/api/perfil/disenos").json()["actual"] == "2:granate"
    guardado = c.get(f"/api/candidaturas/{cid}/cv.pdf").content
    acento = c.get(f"/api/candidaturas/{cid}/cv.pdf?diseno=2:granate").content
    compacto = c.get(f"/api/candidaturas/{cid}/cv.pdf?diseno=3").content
    assert guardado.startswith(b"%PDF") and compacto != acento
    assert c.get("/api/perfil/disenos").json()["actual"] == "3:grafito"   # el último que pidió
    assert c.get(f"/api/candidaturas/{cid}/carta.pdf?diseno=1").status_code == 200
    assert c.get(f"/api/candidaturas/{cid}/cv.pdf?diseno=otro").status_code == 422


def test_las_pantallas_ofrecen_el_selector_junto_a_aprobar_y_a_descargar():
    comun = (ESTATICOS / "comun.js").read_text(encoding="utf-8")
    candidatura = (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")
    perfil = (ESTATICOS / "perfil.js").read_text(encoding="utf-8")
    assert "function selectorDiseno" in comun and "/api/perfil/disenos" in comun
    assert "Color de acento" in comun and "/api/perfil/diseno\"" in comun
    assert candidatura.count("selectorDiseno(") == 2   # al aprobar y al descargar
    assert "selectorDiseno(" in perfil and "diseno=" in perfil
