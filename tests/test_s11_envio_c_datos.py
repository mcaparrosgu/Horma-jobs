"""Spec 011, bloque C, T22: nacionalidad, fecha de nacimiento y tipo de permiso, cifrados (RF-11.9)."""
import io
import json
import zipfile

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import text
from test_f3_t14_t17_api import _candidatura, _oferta, archivos, entrar  # noqa: F401
from test_s11_envio_b_api import V, _activar, _con_correo, app  # noqa: F401

from horma import config
from horma.web import cifrado
from horma.web.db import sesion_de
from horma.web.services import envios

pytestmark = pytest.mark.bd


@pytest.fixture
def clave(monkeypatch):
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _envio(c, h, motor, u, titulo):
    cid = _candidatura(motor, u, _oferta(motor, titulo))
    r = c.post(f"/api/envio/candidaturas/{cid}", headers=h)
    assert r.status_code < 300, r.text
    with sesion_de(motor, u) as s:
        return s.execute(text("select id from envios where candidatura_id = :c"), {"c": cid}).scalar_one()


def test_cifrado_de_un_solo_uso_y_guardado_para_otros_envios(app, motor_app, clave):  # noqa: F811
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert _activar(c, h).status_code == 204
    uno, dos = _envio(c, h, motor_app, u, "Camarera"), _envio(c, h, motor_app, u, "Camarero")

    envios.poner_dato(motor_app, u, uno, "nacionalidad", "española")
    with sesion_de(motor_app, u) as s:
        guardado = bytes(s.execute(text("select valor from datos_envio")).scalar_one())
    assert b"espa" not in guardado and cifrado.descifrar(guardado) == "española"
    assert envios.datos_para(motor_app, u, uno) == {"nacionalidad": "española"}
    assert envios.datos_para(motor_app, u, dos) == {}   # de un solo uso: es de su envío
    z = zipfile.ZipFile(io.BytesIO(c.get("/api/cuenta/descarga").content))
    assert json.loads(z.read("datos/datos_envio.json"))[0]["valor"] == "española"
    envios.cerrar_datos(motor_app, u, uno)
    assert envios.datos_para(motor_app, u, uno) == {}

    r = c.put("/api/envio/guardar-datos", json={"activo": True, "version": V}, headers=h)
    assert r.status_code == 204
    envios.poner_dato(motor_app, u, uno, "nacionalidad", "española")
    envios.cerrar_datos(motor_app, u, uno)
    assert envios.datos_para(motor_app, u, dos) == {"nacionalidad": "española"}   # se reutiliza


def test_sin_clave_no_se_guarda_nada_en_claro(app, motor_app, monkeypatch):  # noqa: F811
    monkeypatch.setenv("HORMA_CLAVE_DATOS", "")
    config.ajustes.cache_clear()
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _activar(c, h)
    envio = _envio(c, h, motor_app, u, "Camarera")
    with pytest.raises(cifrado.SinClave):
        envios.poner_dato(motor_app, u, envio, "nacionalidad", "española")
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from datos_envio")).scalar_one() == 0
    config.ajustes.cache_clear()
