"""Spec 015, T25 (RF-15.29): el apartado «Correo con tus ofertas nuevas» de «Cuenta», por la API."""
import json

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma.web import legal
from horma.web.db import sesion_de
from horma.web.main import crear_app

pytestmark = pytest.mark.bd
RUTA = "/api/cuenta/correo-ofertas"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _con_correo(motor, u, correo="lucia@ejemplo.test"):
    with sesion_de(motor, u) as s:
        s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
                  {"c": json.dumps({"correo": correo}), "u": u})


def _consentimientos(motor, u):
    with sesion_de(motor, u) as s:
        return [dict(f) for f in s.execute(text(
            "select version, texto, retirado_en from consentimientos where tipo = 'correo_ofertas' "
            "order by id")).mappings()]


def test_de_fabrica_apagado_y_con_los_textos(app):
    c, _, _ = entrar(app, "ana")
    d = c.get(RUTA).json()
    assert d["frecuencia"] == "nunca" and d["correo"] is None
    assert d["textos"] == {f: legal.texto_correo_ofertas(f) for f in ("semanal", "diario")}


def test_sin_correo_de_contacto_no_se_enciende(app, motor_app):
    c, h, u = entrar(app, "ana")
    r = c.put(RUTA, json={"frecuencia": "semanal"}, headers=h)
    assert r.status_code == 409 and "correo de contacto" in r.json()["detail"]
    assert c.get(RUTA).json()["frecuencia"] == "nunca" and _consentimientos(motor_app, u) == []


def test_encender_da_el_consentimiento_con_su_texto(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert c.put(RUTA, json={"frecuencia": "semanal"}, headers=h).status_code == 204
    d = c.get(RUTA).json()
    assert d["frecuencia"] == "semanal" and d["correo"] == "lucia@ejemplo.test"
    [dado] = _consentimientos(motor_app, u)
    assert dado["version"] == legal.VERSION_CORREO_OFERTAS and dado["retirado_en"] is None
    assert dado["texto"] == legal.texto_correo_ofertas("semanal")


def test_al_cambiar_la_frecuencia_queda_el_texto_nuevo(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    for frecuencia in ("semanal", "semanal", "diario"):
        assert c.put(RUTA, json={"frecuencia": frecuencia}, headers=h).status_code == 204
    antes, ahora = _consentimientos(motor_app, u)   # repetir la misma no duplica
    assert antes["retirado_en"] is not None and ahora["retirado_en"] is None
    assert ahora["texto"] == legal.texto_correo_ofertas("diario")


def test_apagar_lo_retira_aunque_ya_no_haya_correo(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    c.put(RUTA, json={"frecuencia": "diario"}, headers=h)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update usuarias set contacto = '{}'::jsonb where id = :u"), {"u": u})
    assert c.put(RUTA, json={"frecuencia": "nunca"}, headers=h).status_code == 204
    assert c.get(RUTA).json()["frecuencia"] == "nunca"
    assert _consentimientos(motor_app, u)[-1]["retirado_en"] is not None


def test_retirarlo_en_tus_consentimientos_lo_apaga(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    c.put(RUTA, json={"frecuencia": "semanal"}, headers=h)
    [dado] = c.get("/api/cuenta/consentimientos").json()
    assert dado["tipo"] == "correo_ofertas"
    assert c.post(f"/api/cuenta/consentimientos/{dado['id']}/retirar", headers=h).status_code == 204
    assert c.get(RUTA).json()["frecuencia"] == "nunca"


def test_pide_sesion_y_csrf_y_solo_admite_sus_valores(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert c.put(RUTA, json={"frecuencia": "semanal"}).status_code == 403
    assert c.put(RUTA, json={"frecuencia": "cada hora"}, headers=h).status_code == 422
