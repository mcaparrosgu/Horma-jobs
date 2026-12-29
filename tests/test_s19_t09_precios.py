"""Spec 019, T09 (RF-19.2, RF-19.4): los precios de Admin y lo que se ofrece comprar en cada caso."""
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
from horma.web.db import sesion_sistema
from horma.web.main import crear_app
from horma.web.services import cobro

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    yield poner
    config.ajustes.cache_clear()


@pytest.mark.parametrize("plan, aviso, margen, esperados", [
    ("gratuito", "sin_plan", None, ["paquete", "pase"]),
    ("pase", "agotadas", None, ["paquete"]),
    ("pase", "periodo", "periodo", ["paquete"]),
    ("pase", None, "periodo", ["paquete"]),
    ("pase", None, None, []),
    ("pase", "quedan_pocas", None, []),
    ("pase", "dia", "dia", []),
    ("gratuito", None, None, []),
])
def test_a_cada_caso_le_tocan_sus_productos(plan, aviso, margen, esperados):
    valores = {"precio_pase_cent": 1299, "precio_paquete_cent": 399, "pase_dias": 30,
               "paquete_candidaturas": 5}
    assert [p["producto"] for p in cobro.productos_de(valores, plan, aviso, margen)] == esperados


def test_cada_boton_dice_su_precio_y_lleva_a_su_pantalla():
    valores = {"precio_pase_cent": 1299, "precio_paquete_cent": 399, "pase_dias": 30,
               "paquete_candidaturas": 5}
    gratis = cobro.productos_de(valores, "gratuito", "sin_plan", None)
    assert [(p["texto"], p["url"]) for p in gratis] == [
        ("5 candidaturas · 3,99 €", "/comprar/paquete"), ("Pase de 30 días · 12,99 €", "/comprar/pase")]
    agotadas = cobro.productos_de(valores, "pase", "agotadas", None)
    assert agotadas[0]["texto"] == "Añadir 5 candidaturas · 3,99 €"


@pytest.mark.parametrize("importe, usadas, total, sale", [
    (1299, 0, 20, 1299), (1299, 1, 20, 1235), (1299, 3, 20, 1105), (1299, 19, 20, 65), (1299, 20, 20, 0),
    (399, 1, 5, 320), (399, 2, 5, 240), (399, 5, 5, 0),
])
def test_lo_que_se_devuelve_redondea_a_su_favor(importe, usadas, total, sale):
    assert cobro.devolucion_cent(importe, usadas, total) == sale


@pytest.mark.bd
@pytest.mark.usefixtures("sin_pase_de_prueba")
def test_uso_lleva_los_botones_solo_con_el_cobro_encendido_para_ella(app, ajuste):
    c = entrar(app, "ana")[0]
    assert c.get("/api/uso").json()["compra"] is None
    ajuste(HORMA_COBRO_MODO="prueba", HORMA_ADMINS="ana")
    assert [p["producto"] for p in c.get("/api/uso").json()["compra"]] == ["paquete", "pase"]
    assert entrar(app, "bea")[0].get("/api/uso").json()["compra"] is None


@pytest.mark.bd
def test_la_administradora_cambia_los_precios_y_vuelve_al_de_fabrica(app, ajuste, motor_migrador):
    ajuste(HORMA_COBRO_MODO="real", HORMA_ADMINS="ana", STRIPE_CLAVE_SECRETA="sk_live_x",
           STRIPE_SECRETO_AVISO="whsec_x", STRIPE_IVA="txr_x")
    c, h, u = entrar(app, "ana")
    with motor_migrador.begin() as m:
        m.execute(text("insert into compras (usuaria_id, producto, importe_cent, candidaturas, casillas, "
                       "condiciones_version) values (:u, 'pase', 1299, 20, '{}', 'v')"), {"u": u})
    assert c.put("/api/costes/precios", json={"precio_pase_cent": 1499}, headers=h).status_code == 204
    d = c.get("/api/costes/precios").json()
    assert d["valores"] == {"precio_pase_cent": 1499, "precio_paquete_cent": 399}
    assert d["fabrica"] == {"precio_pase_cent": 1299, "precio_paquete_cent": 399}
    assert "14,99 €" in c.get("/condiciones").text and "12,99 €" not in c.get("/condiciones").text
    with motor_migrador.connect() as m:   # la hecha no cambia
        assert m.execute(text("select importe_cent from compras")).scalar_one() == 1299
    assert c.post("/api/costes/precios/fabrica", headers=h).status_code == 204
    assert c.get("/api/costes/precios").json()["valores"]["precio_pase_cent"] == 1299
    assert c.put("/api/costes/precios", json={"precio_pase_cent": 10}, headers=h).status_code == 422
    otra, h2, _ = entrar(app, "bea")
    assert otra.put("/api/costes/precios", json={"precio_pase_cent": 100}, headers=h2).status_code == 403


@pytest.mark.bd
def test_las_condiciones_dicen_los_ejemplos_con_los_precios_de_admin(app, ajuste):
    ajuste(HORMA_COBRO_MODO="prueba", HORMA_ADMINS="ana")
    t = " ".join(entrar(app, "ana")[0].get("/condiciones").text.split())
    for frase in ("el pase, 12,99 €; el paquete, 3,99 €", "te devolvemos 11,05 €", "te devolvemos 2,40 €"):
        assert frase in t
    assert "{" not in t


def test_las_pantallas_pintan_los_botones_que_manda_el_servidor():
    uso = (ESTATICOS / "uso.js").read_text(encoding="utf-8")
    assert "function botonesDeCompra(" in uso and "a.href = p.url" in uso
    for archivo in ("candidaturas.js", "ofertas.js"):
        assert "botonesDeCompra(" in (ESTATICOS / archivo).read_text(encoding="utf-8")
    assert "/api/costes/precios" in (ESTATICOS / "costes.js").read_text(encoding="utf-8")


@pytest.mark.bd
def test_la_portada_dice_los_precios_de_admin(app, motor_app):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ajustes_sistema set valor = case clave when 'precio_pase_cent' then 1450 "
                       "else 450 end where clave in ('precio_pase_cent', 'precio_paquete_cent')"))
    portada = TestClient(app).get("/").text
    assert "14,50 € (IVA incluido)" in portada and "4,50 € (IVA incluido)" in portada
    assert "12,99" not in portada and "{precio" not in portada
    assert cobro.precios_publicos(motor_app) == {"precio_pase": "14,50 €", "precio_paquete": "4,50 €"}
