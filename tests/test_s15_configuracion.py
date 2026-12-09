"""015, T20 (RF-15.17 y RF-15.18): Configuración. «Retirar» deja el consentimiento con fecha de retirada
y lo que lo usa lo ve retirado al momento; sin ninguno, la lista va vacía; el nombre abre la página."""
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.services import cuenta

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.mark.bd
def test_retirar_un_consentimiento_lo_deja_con_fecha_y_a_la_vista(app, motor_app, motor_migrador):
    c, h, u = entrar(app, "ana")
    assert c.get("/api/cuenta/consentimientos").json() == []   # sin ninguno
    with sesion_de(motor_app, u) as s:
        s.execute(text("insert into consentimientos (usuaria_id, tipo, version) values (:u, 'prueba', 'v1')"),
                  {"u": u})
    (vigente,) = c.get("/api/cuenta/consentimientos").json()
    assert vigente["tipo"] == "prueba" and vigente["version"] == "v1"
    assert c.post(f"/api/cuenta/consentimientos/{vigente['id']}/retirar", headers=h).status_code == 204
    assert c.get("/api/cuenta/consentimientos").json() == []
    assert cuenta.consentimientos(motor_app, u) == []   # la función que lo usa lo ve retirado al momento
    with motor_migrador.connect() as m:
        assert m.execute(text("select retirado_en is not null from consentimientos")).scalar_one() is True
    assert c.post(f"/api/cuenta/consentimientos/{vigente['id']}/retirar", headers=h).status_code == 404


@pytest.mark.bd
def test_no_se_retira_el_consentimiento_de_otra(app, motor_app):
    ca, _, ua = entrar(app, "ana")
    with sesion_de(motor_app, ua) as s:
        s.execute(text("insert into consentimientos (usuaria_id, tipo, version) values (:u, 'prueba', 'v1')"),
                  {"u": ua})
    (cid,) = [x["id"] for x in ca.get("/api/cuenta/consentimientos").json()]
    cb, hb, _ = entrar(app, "berta")
    assert cb.post(f"/api/cuenta/consentimientos/{cid}/retirar", headers=hb).status_code == 404
    assert len(ca.get("/api/cuenta/consentimientos").json()) == 1


@pytest.mark.bd
def test_la_pagina_responde_con_sesion_y_la_cabecera_enlaza_a_ella(app):
    c, _, _ = entrar(app, "ana")
    assert c.get("/configuracion").status_code == 200
    comun = (ESTATICOS / "comun.js").read_text(encoding="utf-8")
    assert 'persona.href = "/configuracion"' in comun and "Tu cuenta" in comun
    html = (ESTATICOS / "configuracion.html").read_text(encoding="utf-8")
    for texto in ("Tus consentimientos", "Tus datos", "/privacidad", "/proveedores", "/aviso-legal"):
        assert texto in html
    from fastapi.testclient import TestClient
    assert TestClient(app, follow_redirects=False).get("/configuracion").status_code == 302   # sin sesión
