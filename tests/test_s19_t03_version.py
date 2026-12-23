"""Spec 019, T03 (RF-19.22, RF-19.23): las condiciones vistas al entrar y la línea de la entrada."""
from pathlib import Path

import pytest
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


def fila(motor, usuaria_id):
    with motor.connect() as m:
        sql = ("select condiciones_version, condiciones_vistas_en is not null, politica_version "
               "from usuarias where id = :u")
        return tuple(m.execute(text(sql), {"u": usuaria_id}).one())


@pytest.mark.bd
def test_quien_entra_por_primera_vez_queda_con_la_version_vigente(app, motor_migrador):
    c, _, u = entrar(app, "ana")
    assert fila(motor_migrador, u) == (legal.CONDICIONES["version"], True, legal.POLITICA["version"])
    assert c.get("/api/yo").json()["condiciones_pendientes"] is False


@pytest.mark.bd
def test_con_una_version_nueva_la_ve_antes_de_seguir_y_se_registran_las_dos(app, motor_migrador, monkeypatch):
    _, _, u = entrar(app, "ana")
    monkeypatch.setitem(legal.CONDICIONES, "version", "2027-02-01")
    monkeypatch.setitem(legal.POLITICA, "version", "2027-02-02")
    c, h, _ = entrar(app, "ana")   # volver a entrar no la da por vista
    yo = c.get("/api/yo").json()
    assert yo["condiciones_pendientes"] is True and yo["politica_pendiente"] is True
    assert c.post("/api/cuenta/politica/vista", headers=h).status_code == 204
    yo = c.get("/api/yo").json()
    assert yo["condiciones_pendientes"] is False and yo["politica_pendiente"] is False
    assert fila(motor_migrador, u) == ("2027-02-01", True, "2027-02-02")


@pytest.mark.bd
def test_una_cuenta_anterior_a_las_condiciones_las_ve_al_entrar(app, motor_migrador):
    _, _, u = entrar(app, "ana")
    with motor_migrador.begin() as m:
        m.execute(text("update usuarias set condiciones_version = null, condiciones_vistas_en = null "
                       "where id = :u"), {"u": u})
    c = entrar(app, "ana")[0]
    assert c.get("/api/yo").json()["condiciones_pendientes"] is True
    assert fila(motor_migrador, u)[:2] == (None, False)


@pytest.mark.bd
def test_encender_el_cobro_cambia_la_version_que_ve(app, motor_migrador, monkeypatch):
    c, h, u = entrar(app, "ana")
    monkeypatch.setenv("HORMA_COBRO_MODO", "real")
    config.ajustes.cache_clear()
    try:
        assert c.get("/api/yo").json()["condiciones_pendientes"] is True
        assert c.post("/api/cuenta/politica/vista", headers=h).status_code == 204
        assert fila(motor_migrador, u)[0] == legal.CONDICIONES_CON_PAGO["version"]
    finally:
        config.ajustes.cache_clear()


def test_la_linea_de_la_entrada_es_la_del_requisito_y_lleva_los_dos_enlaces():
    index = " ".join((ESTATICOS / "index.html").read_text(encoding="utf-8").split())
    linea = ('Al entrar aceptas las <a href="/condiciones">condiciones de uso</a> y la '
             '<a href="/privacidad">política de privacidad</a>, y confirmas que tienes 16 años o más. '
             'De Google solo tomamos un identificador, y tu nombre y tu correo para rellenar tu '
             'contacto: puedes cambiarlos.')
    assert linea in index


def test_la_pantalla_de_lo_que_cambia_enlaza_las_dos():
    pagina = (ESTATICOS / "politica-nueva.html").read_text(encoding="utf-8")
    assert 'href="/privacidad"' in pagina and 'href="/condiciones"' in pagina
    assert "condiciones_pendientes" in (ESTATICOS / "comun.js").read_text(encoding="utf-8")
