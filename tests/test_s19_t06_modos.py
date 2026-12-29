"""Spec 019, T06 (RF-19.1): los tres modos del cobro y lo que impide arrancar."""
import logging

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma import config
from horma.web.arranque import problemas_del_cobro
from horma.web.main import crear_app
from horma.web.routers.cobro import exigir_cobro

COMPLETO = {
    "horma_cobro_modo": "real", "stripe_clave_secreta": "sk_live_x", "stripe_secreto_aviso": "whsec_x",
    "stripe_iva": "txr_x", "horma_responsable_nombre": "N", "horma_responsable_nif": "1",
    "horma_responsable_domicilio": "D", "horma_responsable_correo": "c@ejemplo.test",
}


def ajustes_con(**cambios) -> config.Ajustes:
    return config.Ajustes(_env_file=None, **{**COMPLETO, **cambios})


def test_de_fabrica_el_cobro_esta_apagado_y_no_pide_nada():
    assert config.Ajustes.model_fields["horma_cobro_modo"].default == "apagado"
    a = config.Ajustes(_env_file=None, horma_cobro_modo="apagado", stripe_clave_secreta="sk_live_x")
    assert problemas_del_cobro(a) == []
    assert a.cobro_para(es_admin=True) is False


def test_en_real_con_todo_no_hay_problemas():
    assert problemas_del_cobro(ajustes_con()) == []


@pytest.mark.parametrize("cambios, falta", [
    ({"stripe_clave_secreta": "sk_test_x"}, "STRIPE_CLAVE_SECRETA"),
    ({"stripe_clave_secreta": "rk_test_x"}, "STRIPE_CLAVE_SECRETA"),
    ({"stripe_clave_secreta": ""}, "STRIPE_CLAVE_SECRETA"),
    ({"stripe_secreto_aviso": " "}, "STRIPE_SECRETO_AVISO"),
    ({"stripe_iva": ""}, "STRIPE_IVA"),
    ({"horma_responsable_nif": ""}, "HORMA_RESPONSABLE_NIF"),
    ({"horma_responsable_domicilio": ""}, "HORMA_RESPONSABLE_DOMICILIO"),
])
def test_en_real_dice_lo_que_falta(cambios, falta):
    problemas = problemas_del_cobro(ajustes_con(**cambios))
    assert len(problemas) == 1 and falta in problemas[0]


@pytest.mark.parametrize("clave", ["sk_live_x", "rk_live_x"])
def test_en_prueba_no_vale_una_clave_real(clave):
    problemas = problemas_del_cobro(ajustes_con(horma_cobro_modo="prueba", stripe_clave_secreta=clave))
    assert len(problemas) == 1 and "STRIPE_CLAVE_SECRETA" in problemas[0]


def test_en_prueba_con_clave_de_prueba_o_sin_clave_arranca():
    for clave in ("sk_test_x", ""):
        a = ajustes_con(horma_cobro_modo="prueba", stripe_clave_secreta=clave, horma_responsable_nif="")
        assert problemas_del_cobro(a) == []


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    yield poner
    config.ajustes.cache_clear()


def test_la_api_no_arranca_y_el_registro_dice_que_falta(ajuste, caplog):
    ajuste(HORMA_COBRO_MODO="real", STRIPE_CLAVE_SECRETA="sk_test_x", STRIPE_SECRETO_AVISO="", STRIPE_IVA="")
    registro = logging.getLogger("horma")
    registro.addHandler(caplog.handler)   # `horma` no propaga a la raíz
    try:
        with pytest.raises(RuntimeError, match="cobro"):
            crear_app(engine=object(), identidad=IdentidadFalsa())
    finally:
        registro.removeHandler(caplog.handler)
    assert "STRIPE_CLAVE_SECRETA" in caplog.text and "STRIPE_SECRETO_AVISO" in caplog.text


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    a = crear_app(engine=motor_app, identidad=IdentidadFalsa())
    a.add_api_route("/_prueba-cobro", lambda: "ok", dependencies=[Depends(exigir_cobro)])
    return a


@pytest.mark.bd
def test_apagado_las_rutas_de_compra_no_existen_y_compra_es_nulo(app, ajuste):
    ajuste(HORMA_COBRO_MODO="apagado", HORMA_ADMINS="ana")
    admin = entrar(app, "ana")[0]
    assert admin.get("/_prueba-cobro").status_code == 404
    assert TestClient(app).get("/_prueba-cobro").status_code == 404
    assert admin.get("/api/uso").json()["compra"] is None


@pytest.mark.bd
def test_en_prueba_las_rutas_de_compra_son_solo_de_las_administradoras(app, ajuste):
    ajuste(HORMA_COBRO_MODO="prueba", HORMA_ADMINS="ana")
    assert entrar(app, "ana")[0].get("/_prueba-cobro").status_code == 200
    assert entrar(app, "bea")[0].get("/_prueba-cobro").status_code == 404
    assert TestClient(app).get("/_prueba-cobro").status_code == 404
