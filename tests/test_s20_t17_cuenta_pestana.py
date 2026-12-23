"""Spec 020, T17 (RF-20.23, RF-20.24): la cuarta pestaña «Cuenta», `/cuenta` y la redirección de
`/configuracion`."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import IdentidadFalsa, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_las_pestanas_son_cinco_y_admin_va_despues():
    comun = _leer("comun.js")
    lista = re.search(r"const PESTANAS = \[(.*?)\];", comun, re.S).group(1)
    assert re.findall(r'\["([^"]+)", "([^"]+)", "[a-z]+"\]', lista) == [
        ("Ofertas", "/ofertas"), ("Candidaturas", "/candidaturas"), ("Entrevista", "/entrevista"),
        ("Perfil", "/perfil"),
        ("Cuenta", "/cuenta")]
    # «Admin», la última, solo si es admin
    assert comun.index("PESTANAS) {") < comun.index('nodo("a", "Admin"')
    assert "if (yo.admin)" in comun
    assert 'arrancar("/cuenta")' in _leer("configuracion.js")


@pytest.mark.bd
def test_cuenta_sirve_la_pagina_y_configuracion_redirige(app):
    c, _h, _u = entrar(app, "ana")
    assert c.get("/cuenta").status_code == 200
    r = TestClient(app, follow_redirects=False).get("/configuracion")
    assert r.status_code == 308 and r.headers["location"] == "/cuenta"
    sin = TestClient(app, follow_redirects=False).get("/cuenta")
    assert sin.status_code == 302 and sin.headers["location"] == "/"   # sin sesión, a la entrada


def test_ningun_texto_visible_dice_configuracion():
    for f in ESTATICOS.glob("*"):
        if f.suffix not in (".html", ".js"):
            continue
        assert "Configuración" not in f.read_text(encoding="utf-8"), f.name
        texto = f.read_text(encoding="utf-8")
        assert 'href="/configuracion' not in texto and '"/configuracion' not in texto, f.name
