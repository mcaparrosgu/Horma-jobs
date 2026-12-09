"""015, T21 (RF-15.19, RF-15.21 y RF-15.22): las tres páginas legales responden sin sesión y los datos de la
responsable salen de los ajustes; con una política nueva se ve antes de seguir y queda registrada."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma import config
from horma.web import legal
from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.mark.bd
def test_las_paginas_responden_sin_sesion_y_los_datos_salen_de_los_ajustes(app, monkeypatch):
    monkeypatch.setenv("HORMA_RESPONSABLE_NOMBRE", "Responsable de Prueba")
    monkeypatch.setenv("HORMA_RESPONSABLE_CORREO", "contacto@ejemplo.test")
    config.ajustes.cache_clear()
    try:
        c = TestClient(app)
        for ruta in ("/privacidad", "/proveedores", "/aviso-legal"):
            assert c.get(ruta).status_code == 200
        d = c.get("/api/legal").json()
        assert d["responsable"]["nombre"] == "Responsable de Prueba"
        assert d["responsable"]["correo"] == "contacto@ejemplo.test"
        assert d["politica"]["version"] == legal.POLITICA["version"]
    finally:
        config.ajustes.cache_clear()


def test_la_politica_dice_lo_que_prometen_los_requisitos():
    texto = (ESTATICOS / "privacidad.html").read_text(encoding="utf-8")
    for frase in ("30 días", "14 días", "No entrenamos", "16 años", "aepd.es", "Anthropic"):
        assert frase in texto
    assert 'data-responsable="correo"' in texto   # los datos de la responsable no están en el código


def test_el_texto_bajo_el_boton_de_google_es_el_del_requisito():
    index = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    assert ("confirmas que tienes 16 años o más. De Google solo tomamos un identificador, y tu nombre y tu "
            "correo para rellenar tu contacto: puedes cambiarlos.") in index
    assert "/privacidad" in index


@pytest.mark.bd
def test_con_una_version_nueva_la_ve_antes_de_seguir_y_queda_registrada(app, motor_app, motor_migrador,
                                                                       monkeypatch):
    c, h, u = entrar(app, "ana")
    assert c.get("/api/yo").json()["politica_pendiente"] is False   # la primera vez, la vigente ya la vio
    with motor_migrador.connect() as m:
        assert m.execute(text("select politica_version from usuarias where id = :u"),
                         {"u": u}).scalar_one() == legal.POLITICA["version"]
    monkeypatch.setitem(legal.POLITICA, "version", "2027-01-01")
    assert c.get("/api/yo").json()["politica_pendiente"] is True   # versión nueva: la ve antes de seguir
    assert c.post("/api/cuenta/politica/vista", headers=h).status_code == 204
    assert c.get("/api/yo").json()["politica_pendiente"] is False
    with motor_migrador.connect() as m:
        fila = m.execute(text("select politica_version, politica_vista_en is not null from usuarias "
                              "where id = :u"), {"u": u}).one()
    assert tuple(fila) == ("2027-01-01", True)
