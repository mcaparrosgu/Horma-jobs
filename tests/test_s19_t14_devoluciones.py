"""Spec 019, T14 (RF-19.16, 19.18): la devolución que falla se reintenta y avisa a las 24 h; las hechas en el
panel de Stripe se reflejan; una disputa crea una alerta sin identificadores."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    archivos,  # noqa: F401
    entrar,
)
from test_s19_t10_comprar import (
    ajuste,  # noqa: F401
    app,  # noqa: F401
    compras,
)
from test_s19_t11_confirmar import filas
from test_s19_t12_correo import con_correo, correos, pagar  # noqa: F401
from test_s19_t13_compras import desistir, ref_de, usar

from horma import config
from horma.web import alertas
from horma.web.queue import worker

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]


@pytest.fixture
def periodica(app, monkeypatch, motor_app):  # noqa: F811
    """La periódica del cobro, con el Stripe simulado de la app."""
    monkeypatch.setattr(worker, "crear_stripe", lambda a: app.state.stripe)
    return lambda: worker.comprobar("cobro", motor_app, None, 0.0)


def cargo(app, sesion, **mas):  # noqa: F811
    s = app.state.stripe.sesiones[sesion]
    return {"id": "ch_sim", "object": "charge", "payment_intent": s["payment_intent"],
            "amount": s["amount_total"], "amount_refunded": s["amount_total"], "refunded": True, **mas}


def avisar_cargo(app, tipo, objeto):  # noqa: F811
    cuerpo, firma = app.state.stripe.aviso(tipo, objeto)
    return TestClient(app).post("/api/cobro/aviso", content=cuerpo, headers={"stripe-signature": firma})


def antiguedad(motor, ref, horas):
    with motor.begin() as m:
        m.execute(text("update compras set desistida_en = now() - make_interval(hours => :h) where ref = :r"),
                  {"h": horas, "r": ref})


def test_la_devolucion_que_falla_se_reintenta_sin_repetirse(app, ajuste, periodica, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    app.state.stripe.caido = True
    desistir(c, h, ref)
    periodica()
    assert compras(motor_migrador)[0]["devolucion"] == "pendiente" and app.state.stripe.devoluciones == {}
    app.state.stripe.caido = False
    for _ in range(2):
        periodica()
    (compra,) = compras(motor_migrador)
    assert compra["devolucion"] == "hecha" and compra["devolucion_intentos"] >= 1
    assert list(app.state.stripe.devoluciones) == [f"desistir-{ref}"]


def test_a_las_24_horas_sin_salir_crea_la_alerta_sin_identificadores(app, ajuste, periodica, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    ref = ref_de(app, pagar(app, c, h))
    app.state.stripe.caido = True
    desistir(c, h, ref)
    antiguedad(motor_migrador, ref, 23)
    periodica()
    assert filas(motor_migrador, "select * from alertas") == []
    antiguedad(motor_migrador, ref, 25)
    periodica()
    periodica()   # una por día y producto
    (alerta,) = filas(motor_migrador, "select * from alertas")
    assert (alerta["tipo"], alerta["detalle"], float(alerta["valor"]), float(alerta["umbral"])) == (
        "cobro_devolucion", "pase", 12.99, 24)


def test_una_devolucion_hecha_en_el_panel_acaba_el_pase_y_adelanta_el_encadenado(
        app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    s = pagar(app, c, h)
    pagar(app, c, h)
    usar(motor_migrador, u, del_pase=3)
    correos.clear()
    assert avisar_cargo(app, "charge.refunded", cargo(app, s)).status_code == 200
    avisar_cargo(app, "charge.refunded", cargo(app, s))   # repetido
    uno, dos = filas(motor_migrador, "select * from pases order by id")
    ahora = filas(motor_migrador, "select now() as t")[0]["t"]
    assert uno["hasta"] <= ahora and dos["desde"] <= ahora and (dos["hasta"] - dos["desde"]).days == 30
    (compra, _) = compras(motor_migrador)
    assert (compra["estado"], compra["devuelto_cent"], compra["devolucion"]) == ("desistida", 1299, "hecha")
    assert compra["desistida_en"] and correos == []   # sin otro correo de Horma
    assert app.state.stripe.devoluciones == {}   # no se pide otra devolución


def test_una_devolucion_hecha_en_el_panel_quita_lo_que_queda_del_paquete(app, ajuste, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    s = pagar(app, c, h, "paquete")
    usar(motor_migrador, u, de_paquete=2)
    avisar_cargo(app, "charge.refunded", cargo(app, s, amount_refunded=240))
    (paquete,) = filas(motor_migrador, "select * from paquetes")
    assert paquete["candidaturas"] == 2 and paquete["desistido_en"]
    (compra,) = compras(motor_migrador)
    assert (compra["estado"], compra["devuelto_cent"]) == ("desistida", 240)


def test_el_aviso_de_la_devolucion_pedida_por_horma_la_da_por_hecha(app, ajuste, periodica, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = pagar(app, c, h)
    app.state.stripe.caido = True   # la petición no obtuvo respuesta, pero Stripe la hizo
    desistir(c, h, ref_de(app, s))
    avisar_cargo(app, "charge.refunded", cargo(app, s, amount_refunded=1299))
    (compra,) = compras(motor_migrador)
    assert (compra["estado"], compra["devolucion"], compra["devuelto_cent"]) == ("desistida", "hecha", 1299)
    app.state.stripe.caido = False
    periodica()
    assert app.state.stripe.devoluciones == {}


def test_un_aviso_de_devolucion_sin_compra_se_ignora(app, ajuste, motor_migrador):  # noqa: F811
    entrar(app, "ana")
    r = avisar_cargo(app, "charge.refunded", {"id": "ch_x", "payment_intent": "pi_de_otra_cosa",
                                              "amount": 500, "amount_refunded": 500})
    assert r.status_code == 200 and filas(motor_migrador, "select * from alertas") == []


def test_una_disputa_crea_una_alerta_sin_identificadores(app, ajuste, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app, "ana")
    s = pagar(app, c, h)
    disputa = {"id": "dp_secreta", "object": "dispute", "charge": "ch_sim",
               "payment_intent": app.state.stripe.sesiones[s]["payment_intent"], "amount": 1299}
    for _ in range(2):
        assert avisar_cargo(app, "charge.dispute.created", disputa).status_code == 200
    (alerta,) = filas(motor_migrador, "select * from alertas")
    assert (alerta["tipo"], alerta["detalle"], float(alerta["valor"])) == ("cobro_disputa", "pase", 12.99)
    assert "dp_" not in str(dict(alerta)) and "pi_" not in str(dict(alerta))
    assert compras(motor_migrador)[0]["estado"] == "pagada"   # solo avisa: se atiende en el panel
    avisar_cargo(app, "charge.dispute.created", {**disputa, "payment_intent": "pi_otro", "amount": 500})
    assert {a["detalle"] for a in filas(motor_migrador, "select * from alertas")} == {"pase", "sin compra"}


def test_las_dos_alertas_llegan_por_correo_con_su_texto(app, ajuste, motor_app, motor_migrador):  # noqa: F811
    with motor_app.begin() as m:
        m.execute(text("select set_config('app.sistema', 'on', true)"))
        alertas.avisar_ingesta(m, "cobro_devolucion", "pase", 12.99, 24)
        alertas.avisar_ingesta(m, "cobro_disputa", "paquete", 3.99, 0)
    ajuste(SMTP_HOST="smtp.test", ALERTAS_CORREO="mar@example.com")
    salida = []
    alertas.comprobar(motor_app, config.ajustes(),
                      enviar=lambda asunto, cuerpo, a: salida.append((asunto, cuerpo)))
    assert ("Horma · alerta: Una devolución no ha salido: pase" in [x[0] for x in salida])
    cuerpos = dict(salida)
    sin = cuerpos["Horma · alerta: Una devolución no ha salido: pase"]
    assert "12,99 € sin devolver tras 24 horas" in sin
    assert "3,99 € en disputa" in cuerpos["Horma · alerta: Una compra está en disputa: paquete"]
