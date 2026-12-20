"""Spec 020, T08 (RF-20.7, RF-20.15): cada vista de Perfil tiene su dirección."""
import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import IdentidadFalsa, _perfil, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

pytestmark = pytest.mark.bd
VISTAS = ["por-hacer", "tu-perfil", "documentos", "como-escribes", "entrevista"]


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def test_las_cinco_vistas_con_sesion_y_perfil_dan_la_pagina(app, motor_app):
    c, _h, u = entrar(app, "ana")
    _perfil(motor_app, u)
    base = c.get("/perfil")
    assert base.status_code == 200
    for v in VISTAS:
        r = c.get(f"/perfil/{v}")
        assert r.status_code == 200 and r.content == base.content


def test_sin_sesion_van_a_la_entrada(app):
    c = TestClient(app, follow_redirects=False)
    for v in VISTAS:
        r = c.get(f"/perfil/{v}")
        assert r.status_code == 302 and r.headers["location"] == "/"


def test_una_vista_desconocida_va_a_perfil(app, motor_app):
    c, _h, u = entrar(app, "ana")
    _perfil(motor_app, u)
    r = c.get("/perfil/otra")
    assert r.status_code == 302 and r.headers["location"] == "/perfil"


def test_sin_perfil_las_cinco_llevan_a_perfil(app):
    c, _h, _u = entrar(app, "ana")
    for v in VISTAS:
        r = c.get(f"/perfil/{v}")
        assert r.status_code == 302 and r.headers["location"] == "/perfil"
    assert c.get("/perfil").status_code == 200
