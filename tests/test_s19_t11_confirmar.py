"""Spec 019, T11 (RF-19.7, 19.8): el pago se confirma por el aviso firmado y a la vuelta, una sola vez."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    archivos,  # noqa: F401
    entrar,
)
from test_s19_t10_comprar import (
    LAS_DOS,
    ajuste,  # noqa: F401
    app,  # noqa: F401
    compras,
)

from horma import config
from horma.web import alertas
from horma.web.queue import worker
from horma.web.services import presupuesto

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
COMPLETADA = "checkout.session.completed"
CONFIRMANDO = {"estado": "confirmando", "mensaje": "Estamos confirmando tu pago…"}
NO_COBRADO = {"estado": "no_cobrado", "mensaje": "No se ha cobrado nada."}

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]


def comprar(c, h, producto="pase") -> str:
    """Crea la compra y devuelve la sesión de Stripe."""
    r = c.post("/api/compras", json={**LAS_DOS, "producto": producto}, headers=h)
    assert r.status_code == 201
    return r.json()["url"].split("sesion=")[1]


def avisar(app, tipo, sesion_id, **cambios):  # noqa: F811
    cuerpo, firma = app.state.stripe.aviso(tipo, {**app.state.stripe.sesiones[sesion_id], **cambios})
    return TestClient(app).post("/api/cobro/aviso", content=cuerpo, headers={"stripe-signature": firma})


def volver(c, app, sesion_id, **parametros):  # noqa: F811
    ref = app.state.stripe.sesiones[sesion_id]["client_reference_id"]
    return c.get(f"/api/compras/{ref}", params=parametros)


def filas(motor, sql):
    with motor.connect() as m:
        return m.execute(text(sql)).mappings().all()


def nada_activado(motor) -> bool:
    return not filas(motor, "select 1 from pases") and not filas(motor, "select 1 from paquetes")


def test_el_aviso_activa_el_pase_una_sola_vez(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    assert [avisar(app, COMPLETADA, s).status_code for _ in range(2)] == [200, 200]
    (pase,) = filas(motor_migrador, "select * from pases")
    assert (pase["usuaria_id"], pase["origen"], (pase["hasta"] - pase["desde"]).days) == (u, "compra", 30)
    (compra,) = compras(motor_migrador)
    assert (compra["estado"], compra["pase_id"]) == ("pagada", pase["id"])
    assert compra["stripe_pago"] and compra["pagada_en"]


def test_con_otro_pase_en_vigor_el_comprado_va_detras(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    with motor_migrador.begin() as m:
        m.execute(text("insert into pases (usuaria_id, desde, hasta, origen) values "
                       "(:u, now(), now() + interval '10 days', 'codigo')"), {"u": u})
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    avisar(app, COMPLETADA, s)
    antes, despues = filas(motor_migrador, "select * from pases order by id")
    assert despues["desde"] == antes["hasta"]


def test_el_paquete_se_suma_una_sola_vez(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h, "paquete")
    app.state.stripe.pagar(s)
    avisar(app, COMPLETADA, s)
    avisar(app, "checkout.session.async_payment_succeeded", s)
    (paquete,) = filas(motor_migrador, "select * from paquetes")
    assert (paquete["candidaturas"], paquete["origen"]) == (5, "compra")
    assert volver(c, app, s).json() == {"estado": "pagada",
                                        "mensaje": "Ya tienes 5 candidaturas más. No caducan."}


def test_el_aviso_fuera_de_orden_no_deshace_un_cobro(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    primera, segunda = comprar(c, h, "paquete"), comprar(c, h, "paquete")
    avisar(app, "checkout.session.expired", primera)
    assert [x["estado"] for x in compras(motor_migrador)] == ["caducada", "pendiente"]
    app.state.stripe.pagar(primera)
    app.state.stripe.pagar(segunda)
    avisar(app, COMPLETADA, primera)   # Stripe dice que ha cobrado: manda el cobro
    avisar(app, COMPLETADA, segunda)
    avisar(app, "checkout.session.expired", segunda)
    assert [x["estado"] for x in compras(motor_migrador)] == ["pagada", "pagada"]
    assert len(filas(motor_migrador, "select 1 from paquetes")) == 2


def test_el_pago_diferido_activa_al_aceptarse_y_si_falla_no(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    aceptado, fallido = comprar(c, h), comprar(c, h)
    avisar(app, COMPLETADA, aceptado)          # completada, sin pagar todavía
    avisar(app, COMPLETADA, fallido)
    assert nada_activado(motor_migrador)
    avisar(app, "checkout.session.async_payment_failed", fallido)
    app.state.stripe.pagar(aceptado)
    avisar(app, "checkout.session.async_payment_succeeded", aceptado)
    assert [x["estado"] for x in compras(motor_migrador)] == ["pagada", "fallida"]
    assert len(filas(motor_migrador, "select 1 from pases")) == 1


def test_una_firma_mala_es_400_y_no_toca_nada(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    cuerpo, firma = app.state.stripe.aviso(COMPLETADA, app.state.stripe.sesiones[s])
    anonima = TestClient(app)
    for cabeceras in ({}, {"stripe-signature": "t=1,v1=00"}, {"stripe-signature": firma[:-1] + "x"}):
        assert anonima.post("/api/cobro/aviso", content=cuerpo, headers=cabeceras).status_code == 400
    assert nada_activado(motor_migrador)
    assert [x["estado"] for x in compras(motor_migrador)] == ["pendiente"]


@pytest.mark.parametrize("cambio", [{"amount_total": 1}, {"currency": "usd"}])
def test_otro_importe_u_otra_moneda_no_activa_y_crea_una_alerta(app, ajuste, motor_migrador, cambio):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    assert [avisar(app, COMPLETADA, s, **cambio).status_code for _ in range(2)] == [200, 200]
    assert nada_activado(motor_migrador)
    (alerta,) = filas(motor_migrador, "select * from alertas")
    assert (alerta["tipo"], alerta["detalle"]) == ("cobro_importe", "pase")   # sin identificadores
    assert float(alerta["umbral"]) == 12.99


def test_un_cobro_sin_compra_tambien_avisa(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    avisar(app, COMPLETADA, s, client_reference_id="00000000-0000-0000-0000-000000000000")
    avisar(app, COMPLETADA, s, client_reference_id="de-otra-cosa")   # no es una compra de Horma
    assert [(a["tipo"], a["detalle"]) for a in filas(motor_migrador, "select * from alertas")] == [
        ("cobro_importe", "sin compra")]
    assert nada_activado(motor_migrador)


def test_la_alerta_del_cobro_llega_por_correo(app, ajuste, motor_app):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    avisar(app, COMPLETADA, s, amount_total=1)
    ajuste(SMTP_HOST="smtp.test", ALERTAS_CORREO="mar@example.com")
    correos = []
    alertas.comprobar(motor_app, config.ajustes(), enviar=lambda asunto, cuerpo, a: correos.append(asunto))
    assert "Horma · alerta: Un cobro no coincide con su compra: pase" in correos


def test_los_demas_avisos_responden_200_sin_tocar_nada(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    for tipo in ("invoice.finalized", "payment_intent.created"):
        assert avisar(app, tipo, s).status_code == 200
    assert nada_activado(motor_migrador)


def test_el_aviso_entra_aunque_el_cobro_se_haya_apagado(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    ajuste(HORMA_COBRO_MODO="apagado")
    assert avisar(app, COMPLETADA, s).status_code == 200
    assert len(filas(motor_migrador, "select 1 from pases")) == 1
    app.state.stripe = None   # sin clave no se puede comprobar la firma
    assert TestClient(app).post("/api/cobro/aviso", content=b"{}").status_code == 404


def test_la_vuelta_antes_del_aviso_activa_y_el_aviso_no_repite(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    app.state.stripe.pagar(s)
    r = volver(c, app, s).json()
    (pase,) = filas(motor_migrador, "select (hasta at time zone 'Europe/Madrid')::date as d from pases")
    assert r == {"estado": "pagada",
                 "mensaje": f"Ya tienes tu pase: 20 candidaturas hasta el {presupuesto.fecha(pase['d'])}."}
    avisar(app, COMPLETADA, s)
    assert volver(c, app, s, cancelada=True).json() == r
    assert len(filas(motor_migrador, "select 1 from pases")) == 1


def test_la_vuelta_sin_pago_cancelada_o_caducada(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    assert volver(c, app, s).json() == CONFIRMANDO
    assert volver(c, app, s, cancelada=True).json() == NO_COBRADO
    app.state.stripe.caido = True   # sin poder preguntar, no se afirma que no se ha cobrado
    assert volver(c, app, s, cancelada=True).json() == CONFIRMANDO
    app.state.stripe.caido = False
    app.state.stripe.sesiones[s]["status"] = "expired"
    assert volver(c, app, s).json() == NO_COBRADO
    assert [x["estado"] for x in compras(motor_migrador)] == ["caducada"]
    assert nada_activado(motor_migrador)


def test_la_vuelta_es_solo_de_quien_compra(app, ajuste):  # noqa: F811
    ajuste(HORMA_ADMINS="ana,bea")
    c, h, _ = entrar(app, "ana")
    s = comprar(c, h)
    assert volver(entrar(app, "bea")[0], app, s).status_code == 404
    assert volver(TestClient(app), app, s).status_code == 404   # sin sesión, no es administradora
    assert c.get("/api/compras/otra-cosa").status_code == 422
    assert c.get("/comprar/hecho").status_code == 200
    ajuste(HORMA_COBRO_MODO="apagado")
    assert c.get("/comprar/hecho").status_code == 404
    assert volver(c, app, s).status_code == 404


def test_la_pendiente_caduca_con_su_sesion(app, ajuste, motor_migrador, motor_app):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    comprar(c, h)
    comprar(c, h)
    with motor_migrador.begin() as m:
        m.execute(text("update compras set creada_en = now() - interval '32 minutes' "
                       "where id = (select min(id) from compras)"))
    worker.comprobar("cobro", motor_app, None, 0.0)
    assert [x["estado"] for x in compras(motor_migrador)] == ["caducada", "pendiente"]


def test_la_pantalla_de_la_vuelta():
    """Los textos de la respuesta los pone el servidor; la página, dónde salen y el botón."""
    html = (ESTATICOS / "comprar.html").read_text(encoding="utf-8")
    assert ">Ir a Candidaturas</a>" in html and 'id="resultado"' in html
