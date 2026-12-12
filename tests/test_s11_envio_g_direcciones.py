"""Spec 011, bloque G, T34: la dirección de Horma vive aparte del envío (RF-11.18, RF-11.36i)."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, _con_correo, app  # noqa: F401

from horma.web.db import sesion_de, sesion_sin_usuaria

pytestmark = pytest.mark.bd


def test_dos_usuarias_con_el_mismo_nombre_tienen_direcciones_distintas(app, motor_app):  # noqa: F811
    salidas = []
    for sub in ("ana", "eva"):
        c, h, u = entrar(app, sub)
        _con_correo(motor_app, u)  # las dos se llaman igual
        assert _activar(c, h).status_code == 204
        salidas.append(c.get("/api/envio").json()["direccion"])
    assert salidas[0] != salidas[1]
    assert all(d.startswith("lucia.ramos.") for d in salidas)


def test_la_direccion_no_cambia_y_se_encuentra_sin_sesion(app, motor_app):  # noqa: F811
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    primera = c.post("/api/envio/direccion", headers=h).json()["direccion"]
    assert _activar(c, h).status_code == 204
    assert c.get("/api/envio").json()["direccion"] == primera
    parte = primera.split("@")[0]
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select parte_local from direcciones_horma")).scalar_one() == parte
    with sesion_sin_usuaria(motor_app) as s:
        assert s.execute(text("select count(*) from direcciones_horma")).scalar_one() == 0  # RLS
        fila = s.execute(text("select usuaria_id from usuaria_de_direccion(:p)"),
                         {"p": parte.upper()}).one()
    assert fila.usuaria_id == u
