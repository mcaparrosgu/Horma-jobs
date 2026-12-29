"""Spec 019, T12 (RF-19.10, 19.11, 19.13): el correo de confirmación, una vez, y el enlace a la factura."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    archivos,  # noqa: F401
    entrar,
)
from test_s19_t10_comprar import (
    CASILLAS,
    ajuste,  # noqa: F401
    app,  # noqa: F401
    compras,
)
from test_s19_t11_confirmar import COMPLETADA, avisar, comprar, volver

from horma.schemas.contacto import Contacto
from horma.web import correo_usuaria
from horma.web.queue import worker
from horma.web.services import contacto

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]

ANA = "ana@ejemplo.test"


@pytest.fixture
def correos(monkeypatch, ajuste):  # noqa: F811
    """Lo que saldría de verdad: se sustituye solo el transporte; las reglas de a quién, no."""
    ajuste(HORMA_CORREOS_PRUEBA=ANA, HORMA_RESPONSABLE_NOMBRE="Responsable de Prueba",
           HORMA_RESPONSABLE_NIF="00000000T", HORMA_RESPONSABLE_DOMICILIO="Calle Inventada 1, Madrid",
           HORMA_RESPONSABLE_CORREO="legal@ejemplo.test", HORMA_DOMINIO="horma.ejemplo.test")

    class Salida(list):
        caida = False

    salida = Salida()

    def entregar(destino, asunto, cuerpo, a, _):
        if not salida.caida:
            salida.append((destino, asunto, cuerpo))
        return not salida.caida

    monkeypatch.setattr(correo_usuaria, "_entregar", entregar)
    return salida


def con_correo(motor_app, usuaria_id, correo=ANA):
    contacto.guardar(motor_app, usuaria_id, Contacto(correo=correo))


def pagar(app, c, h, producto="pase", avisando=True):  # noqa: F811
    s = comprar(c, h, producto)
    app.state.stripe.pagar(s)
    if avisando:
        avisar(app, COMPLETADA, s)
    return s


def test_sale_una_vez_con_todo_lo_que_pide_la_ley(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    s = pagar(app, c, h)
    avisar(app, COMPLETADA, s)
    volver(c, app, s)
    worker.comprobar("cobro", motor_app, None, 0.0)
    ((destino, asunto, cuerpo),) = correos
    assert (destino, asunto) == (ANA, "Tu compra en Horma: pase de 30 días")
    (compra,) = compras(motor_migrador)
    assert compra["correo_confirmacion_en"] and compra["factura_url"] in cuerpo
    for parte in ("Responsable de Prueba", "00000000T", "Calle Inventada 1, Madrid", "legal@ejemplo.test",
                  "Pase de 30 días: 20 candidaturas.", "12,99 €, IVA incluido", "Fecha y hora:",
                  f"de {compra['pagada_en'].year} a las", *CASILLAS, compra["condiciones_version"],
                  "14 días naturales", "Desistir del contrato aquí", "11,05 €", "2,40 €",
                  "Modelo de formulario de desistimiento",
                  "A la atención de Responsable de Prueba, Calle Inventada 1, Madrid, legal@ejemplo.test:",
                  "Por la presente le comunico/comunicamos (*)", "Táchese lo que no proceda.",
                  "https://horma.ejemplo.test/cuenta"):
        assert parte in cuerpo, parte
    assert "<" not in cuerpo and "{" not in cuerpo and "data-" not in cuerpo


def test_el_del_paquete_dice_lo_suyo(app, ajuste, correos, motor_app):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    pagar(app, c, h, "paquete")
    ((_, asunto, cuerpo),) = correos
    assert asunto == "Tu compra en Horma: 5 candidaturas"
    assert "5 candidaturas que no caducan." in cuerpo and "3,99 €, IVA incluido" in cuerpo
    assert "Tu pase vale hasta" not in cuerpo


def test_sin_cobro_real_solo_va_a_la_lista_de_pruebas(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    ajuste(HORMA_ENVIO_MODO="real")   # el modo de envío no abre los correos del cobro
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u, "otra@ejemplo.test")
    pagar(app, c, h)
    assert correos == [] and compras(motor_migrador)[0]["correo_confirmacion_en"] is None


def test_en_real_va_a_la_cuenta_aunque_el_envio_siga_en_prueba(app, ajuste, correos, motor_app):  # noqa: F811
    c, h, u = entrar(app, "bea")
    ajuste(HORMA_COBRO_MODO="real", HORMA_ENVIO_MODO="prueba", STRIPE_CLAVE_SECRETA="sk_live_x",
           STRIPE_SECRETO_AVISO="w", STRIPE_IVA="t")
    con_correo(motor_app, u, "bea@ejemplo.test")
    pagar(app, c, h)
    assert [x[0] for x in correos] == ["bea@ejemplo.test"]


def test_si_no_sale_se_reintenta_y_no_se_manda_dos_veces(app, ajuste, correos, motor_app):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    correos.caida = True
    s = pagar(app, c, h)
    assert correos == []
    correos.caida = False
    for _ in range(2):
        worker.comprobar("cobro", motor_app, None, 0.0)
    avisar(app, COMPLETADA, s)
    assert [x[0] for x in correos] == [ANA]


def test_si_la_factura_llega_despues_el_correo_la_espera(app, ajuste, correos, motor_app, monkeypatch,  # noqa: F811
                                                         motor_migrador):
    monkeypatch.setattr(app.state.stripe, "factura_url", lambda factura: None)
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    s = pagar(app, c, h)
    assert correos == []
    ref = app.state.stripe.sesiones[s]["client_reference_id"]
    factura = {"id": "in_1", "object": "invoice", "metadata": {"compra": ref},
               "hosted_invoice_url": "https://factura.stripe.test/despues"}
    cuerpo, firma = app.state.stripe.aviso("invoice.finalized", factura)
    for _ in range(2):
        r = c.post("/api/cobro/aviso", content=cuerpo, headers={"stripe-signature": firma})
        assert r.status_code == 200
    ((_, _, texto),) = correos
    assert "https://factura.stripe.test/despues" in texto
    assert compras(motor_migrador)[0]["factura_url"] == "https://factura.stripe.test/despues"


def test_sin_enlace_de_factura_sale_a_los_diez_minutos(app, ajuste, correos, motor_app, monkeypatch,  # noqa: F811
                                                       motor_migrador):
    monkeypatch.setattr(app.state.stripe, "factura_url", lambda factura: None)
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    pagar(app, c, h)
    worker.comprobar("cobro", motor_app, None, 0.0)
    assert correos == []
    with motor_migrador.begin() as m:
        m.execute(text("update compras set pagada_en = now() - interval '11 minutes'"))
    worker.comprobar("cobro", motor_app, None, 0.0)
    ((_, _, cuerpo),) = correos
    assert "la tienes en «Tus compras», dentro de «Cuenta»." in cuerpo
