"""Spec 019, T10 (RF-19.3, 19.5, 19.6, 19.9; D-341): la pantalla antes de pagar y la compra pendiente."""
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
from horma.web.cobro_stripe import StripeSimulado
from horma.web.main import crear_app
from horma.web.services import presupuesto

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
CASILLAS = ("Quiero empezar a usarlo ahora, sin esperar 14 días.",
            "Sé que, si desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un "
            "paquete gastado entero.")
LAS_DOS = {"producto": "pase", "empezar_ya": True, "sabe_lo_que_pierde": True}

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    a = crear_app(engine=motor_app, identidad=IdentidadFalsa())
    a.state.stripe = StripeSimulado()
    return a


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    poner(HORMA_COBRO_MODO="prueba", HORMA_ADMINS="ana")
    yield poner
    config.ajustes.cache_clear()


def compras(motor):
    with motor.connect() as m:
        return m.execute(text("select * from compras order by id")).mappings().all()


def test_apagado_o_sin_ser_de_las_de_prueba_no_hay_compra(app, ajuste):
    bea, h, _ = entrar(app, "bea")
    for c in (bea, TestClient(app)):
        assert c.get("/comprar/pase").status_code == 404
        assert c.get("/api/comprar/pase").status_code == 404
    assert bea.post("/api/compras", json=LAS_DOS, headers=h).status_code == 404
    ajuste(HORMA_COBRO_MODO="apagado")
    ana, h, _ = entrar(app, "ana")
    assert ana.get("/comprar/pase").status_code == 404
    assert ana.post("/api/compras", json=LAS_DOS, headers=h).status_code == 404


def test_la_pantalla_pide_sesion_y_solo_hay_dos_productos(app, ajuste):
    ajuste(HORMA_COBRO_MODO="real", STRIPE_CLAVE_SECRETA="sk_live_x", STRIPE_SECRETO_AVISO="w",
           STRIPE_IVA="t")
    r = TestClient(app).get("/comprar/pase", follow_redirects=False)
    assert (r.status_code, r.headers["location"]) == (302, "/")
    c = entrar(app, "bea")[0]
    assert c.get("/comprar/pase").status_code == 200
    assert c.get("/comprar/bono").status_code == 422


def test_dice_lo_que_compra_con_los_valores_de_admin(app, ajuste, motor_migrador):
    c, _, u = entrar(app, "ana")
    pase = c.get("/api/comprar/pase").json()
    assert pase["texto"] == ("Pase de 30 días: 20 candidaturas. 12,99 €, IVA incluido. Un solo pago: no se "
                             "renueva. Puedes desistir en 14 días.")
    assert pase["empieza"] is None and tuple(pase["casillas"]) == CASILLAS
    assert c.get("/api/comprar/paquete").json()["texto"] == (
        "5 candidaturas que no caducan. 3,99 €, IVA incluido. Un solo pago. Puedes desistir en 14 días.")
    with motor_migrador.begin() as m:
        m.execute(text("update ajustes_sistema set valor = 1499 where clave = 'precio_pase_cent'"))
        sql = ("insert into pases (usuaria_id, desde, hasta, origen) values (:u, now(), now() + interval "
               "'10 days', 'codigo') returning (hasta at time zone 'Europe/Madrid')::date")
        hasta = m.execute(text(sql), {"u": u}).scalar_one()
    pase = c.get("/api/comprar/pase").json()
    assert "14,99 €" in pase["texto"]
    assert pase["empieza"] == f"Empieza el {presupuesto.fecha(hasta)}, cuando acabe el que tienes."


@pytest.mark.parametrize("cuerpo", [
    {"producto": "pase"}, {**LAS_DOS, "empezar_ya": False}, {**LAS_DOS, "sabe_lo_que_pierde": False}])
def test_sin_las_dos_casillas_no_hay_compra(app, ajuste, motor_migrador, cuerpo):
    c, h, _ = entrar(app, "ana")
    assert c.post("/api/compras", json=cuerpo, headers=h).status_code == 422
    assert compras(motor_migrador) == [] and app.state.stripe.sesiones == {}


def test_la_compra_queda_pendiente_con_lo_que_vio_y_el_importe_del_servidor(app, ajuste, motor_migrador):
    c, h, u = entrar(app, "ana")
    r = c.post("/api/compras", json={**LAS_DOS, "importe_cent": 1, "candidaturas": 999}, headers=h)
    assert r.status_code == 201
    (compra,) = compras(motor_migrador)
    assert (compra["usuaria_id"], compra["producto"], compra["estado"]) == (u, "pase", "pendiente")
    assert (compra["importe_cent"], compra["candidaturas"]) == (1299, 20)
    assert tuple(compra["casillas"]["textos"]) == CASILLAS and compra["casillas"]["version"]
    assert compra["condiciones_version"] == legal.CONDICIONES_CON_PAGO["version"]
    sesion = app.state.stripe.sesiones[compra["stripe_sesion"]]
    assert sesion["amount_total"] == 1299 and sesion["client_reference_id"] == str(compra["ref"])
    assert r.json()["url"].endswith(compra["stripe_sesion"])
    assert sesion["vuelta"].endswith(f"/comprar/hecho?compra={compra['ref']}")


def test_si_stripe_no_responde_se_dice_que_no_se_ha_cobrado(app, ajuste, motor_migrador):
    c, h, _ = entrar(app, "ana")
    app.state.stripe.caido = True
    r = c.post("/api/compras", json=LAS_DOS, headers=h)
    assert r.status_code == 503 and "No se ha cobrado nada." in r.json()["detail"]
    assert [x["estado"] for x in compras(motor_migrador)] == ["fallida"]
    app.state.stripe = None   # sin clave de Stripe
    assert c.post("/api/compras", json=LAS_DOS, headers=h).status_code == 503
    assert len(compras(motor_migrador)) == 1


def test_crear_compras_pide_csrf_y_tiene_limite_de_ritmo(app, ajuste):
    c, h, _ = entrar(app, "ana")
    assert c.post("/api/compras", json=LAS_DOS).status_code == 403
    ajuste(LIMITE_COMPRAS_POR_MINUTO="2")
    codigos = [c.post("/api/compras", json=LAS_DOS, headers=h).status_code for _ in range(3)]
    assert codigos == [201, 201, 429]


def test_la_pantalla_es_de_la_guia_y_el_boton_sale_desactivado():
    html = " ".join((ESTATICOS / "comprar.html").read_text(encoding="utf-8").split())
    assert html.index("/static/tokens.css") < html.index("/static/estilo.css") and "/static/tema.js" in html
    for frase in ("Pagas por los CV y las cartas que preparamos. Ver las ofertas es gratis siempre.",
                  'Al continuar aceptas las <a href="/condiciones"',
                  "Para empezar ya, marca las dos casillas.",
                  '<button type="button" id="pagar" disabled>Ir al pago</button>', ">Volver</a>"):
        assert frase in html
    assert html.count('type="checkbox"') == 2 and "checked" not in html
