"""Spec 014 · T19 y T24 (RF-14.15, 14.16, 14.35): lo que la API enseña en el panel y en cada oferta."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import activar, ajustes_prueba, app, cliente, entrar  # noqa: F401

from horma.web.db import sesion_sistema
from horma.web.services import ofertas as servicio_ofertas

pytestmark = pytest.mark.bd


def test_el_panel_ensena_via_estado_embudo_ultima_completa_gasto_y_ajustes(cliente, motor_app):
    fid = activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado, completa, embudo, terminada_en) "
                       "values (:f, 'hecha', true, '{\"descubiertas\": 7}', now())"), {"f": fid})
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado) values (:f, 'error')"),
                  {"f": fid})
    entrar(cliente)
    r = cliente.get("/api/ingesta/resumen").json()
    f = next(f for f in r["fuentes"] if f["id"] == fid)
    assert f["via"] == "api" and f["estado"] == "activa"
    assert f["ultima_completa"]["embudo"]["descubiertas"] == 7 and f["ultima_ejecucion"]["estado"] == "error"
    assert r["gasto_hoy_usd"] == 0
    assert {a["clave"]: (a["valor"], a["fabrica"]) for a in r["ajustes"]} == {
        "tope_ingesta_usd": (3, 3), "tope_vigia_usd": (0.30, 0.30), "antiguedad_dias": (60, 60),
        "texto_si_prohiben_copiar": (0, 0)}
    assert r["exclusiones"] == []


def test_la_administradora_cambia_un_ajuste_y_no_admite_valores_imposibles(cliente, motor_app):
    h = entrar(cliente)
    assert cliente.put("/api/ingesta/ajustes/tope_ingesta_usd", json={"valor": 1.5},
                       headers=h).status_code == 204
    assert cliente.put("/api/ingesta/ajustes/antiguedad_dias", json={"valor": 0},
                       headers=h).status_code == 422
    assert cliente.put("/api/ingesta/ajustes/otro", json={"valor": 1}, headers=h).status_code == 404
    assert cliente.put("/api/ingesta/ajustes/tope_vigia_usd", json={"valor": 1}).status_code == 403
    valores = {a["clave"]: a["valor"] for a in cliente.get("/api/ingesta/resumen").json()["ajustes"]}
    assert valores["tope_ingesta_usd"] == 1.5 and valores["antiguedad_dias"] == 60


def test_la_oferta_de_extracto_lo_dice(cliente, motor_app):
    activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set extracto = true, empleo_publico = true where nombre='arbeitnow'"))
    r = servicio_ofertas.recibir(motor_app, "Auxiliar\n" + "x" * 3000, fuente="arbeitnow", id_externo="1")
    entrar(cliente)
    original = cliente.get(f"/api/ofertas/{r['id']}/original").json()
    assert original["sin_texto_completo"] and original["empleo_publico"] and len(original["texto"]) <= 1000
