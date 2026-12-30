"""Spec 019, T12 (RF-19.10, 19.11, 19.13): el correo de confirmación, una vez, y el enlace a la factura."""
import io

import pytest
from pypdf import PdfReader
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
from test_s19_t11_confirmar import COMPLETADA, avisar, comprar, filas, volver

from horma import config
from horma.schemas.contacto import Contacto
from horma.web import arranque, correo_cobro, correo_usuaria
from horma.web.queue import worker
from horma.web.services import contacto

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]

ANA = "ana@cobro.test"


@pytest.fixture
def correos(monkeypatch, ajuste):  # noqa: F811
    """Lo que saldría de verdad: se sustituye solo el transporte; las reglas de a quién, no."""
    ajuste(HORMA_CORREOS_PRUEBA=ANA, HORMA_RESPONSABLE_NOMBRE="Responsable de Prueba",
           HORMA_RESPONSABLE_NIF="00000000T", HORMA_RESPONSABLE_DOMICILIO="Calle Inventada 1, Madrid",
           HORMA_RESPONSABLE_CORREO="legal@cobro.test", HORMA_DOMINIO="horma.ejemplo.test")

    class Salida(list):
        caida = False
        adjuntos: list

    salida = Salida()
    salida.adjuntos = []   # los de cada correo, en el mismo orden

    def entregar(destino, asunto, cuerpo, a, _, adjuntos=()):
        if not salida.caida:
            salida.append((destino, asunto, cuerpo))
            salida.adjuntos.append(adjuntos)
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


def texto_del_pdf(adjuntos) -> str:
    ((nombre, pdf),) = adjuntos
    assert nombre == correo_cobro.NOMBRE_PDF and pdf.startswith(b"%PDF")
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def test_sale_una_vez_corto_y_con_lo_legal_en_el_pdf(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    s = pagar(app, c, h)
    avisar(app, COMPLETADA, s)
    volver(c, app, s)
    worker.comprobar("cobro", motor_app, None, 0.0)
    ((destino, asunto, cuerpo),) = correos
    assert (destino, asunto) == (ANA, "Tu compra en Horma: pase de 30 días")
    (compra,) = compras(motor_migrador)
    assert compra["correo_confirmacion_en"]
    hasta = filas(motor_migrador, "select hasta from pases")[0]["hasta"]
    mes = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
           "noviembre", "diciembre")[hasta.astimezone(correo_cobro.ZONA).month - 1]
    # el cuerpo: corto, sin datos de la responsable y con el enlace a la factura y a la cuenta
    assert cuerpo == (
        "Hola:\n\n"
        f"Ya tienes tu pase: 20 candidaturas hasta el {hasta.astimezone(correo_cobro.ZONA).day} de {mes}.\n"
        "Has pagado 12,99 €, IVA incluido. Es un solo pago y no se renueva.\n\n"
        f"Ver factura: {compra['factura_url']}\n"
        "Ir a tu cuenta: https://horma.ejemplo.test/cuenta\n\n"
        "En el PDF adjunto tienes los datos de tu compra, las condiciones y la información sobre el "
        "desistimiento.\n\nHorma\n")
    for dato in ("Responsable de Prueba", "00000000T", "Calle Inventada 1", "legal@cobro.test"):
        assert dato not in cuerpo
    # el PDF, adjunto de verdad, lleva todo lo que antes llevaba el correo
    pdf = texto_del_pdf(correos.adjuntos[0])
    for parte in ("Responsable de Prueba", "00000000T", "Calle Inventada 1, Madrid", "legal@cobro.test",
                  "Pase de 30 días: 20 candidaturas.", "12,99 €, IVA incluido", "Fecha y hora:",
                  f"de {compra['pagada_en'].year} a las", *CASILLAS, compra["condiciones_version"],
                  "14 días naturales", "Desistir del contrato aquí", "11,05 €", "2,40 €",
                  "Modelo de formulario de desistimiento",
                  "A la atención de Responsable de Prueba, Calle Inventada 1, Madrid, legal@cobro.test:",
                  "Por la presente le comunico/comunicamos (*)", "Táchese lo que no proceda.",
                  compra["factura_url"], "https://horma.ejemplo.test/cuenta"):
        assert " ".join(parte.split()) in " ".join(pdf.split()), parte
    assert "{" not in pdf and "data-" not in pdf


def test_el_del_paquete_dice_lo_suyo(app, ajuste, correos, motor_app):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)
    pagar(app, c, h, "paquete")
    ((_, asunto, cuerpo),) = correos
    assert asunto == "Tu compra en Horma: 5 candidaturas"
    assert "Ya tienes 5 candidaturas más: no caducan." in cuerpo
    assert "Has pagado 3,99 €, IVA incluido. Es un solo pago.\n" in cuerpo and "no se renueva" not in cuerpo
    pdf = texto_del_pdf(correos.adjuntos[0])
    assert "5 candidaturas que no caducan." in pdf and "Tu pase vale hasta" not in pdf


def test_sin_cobro_real_solo_va_a_la_lista_de_pruebas(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    ajuste(HORMA_ENVIO_MODO="real")   # el modo de envío no abre los correos del cobro
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u, "otra@cobro.test")
    pagar(app, c, h)
    assert correos == [] and compras(motor_migrador)[0]["correo_confirmacion_en"] is None


def test_en_real_va_a_la_cuenta_aunque_el_envio_siga_en_prueba(app, ajuste, correos, motor_app):  # noqa: F811
    c, h, u = entrar(app, "bea")
    ajuste(HORMA_COBRO_MODO="real", HORMA_ENVIO_MODO="prueba", STRIPE_CLAVE_SECRETA="sk_live_x",
           STRIPE_SECRETO_AVISO="w", STRIPE_IVA="t")
    con_correo(motor_app, u, "bea@cobro.test")
    pagar(app, c, h)
    assert [x[0] for x in correos] == ["bea@cobro.test"]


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
    assert "Tu factura está en «Tus compras», dentro de «Cuenta»." in cuerpo
    assert "la tienes en «Tus compras», dentro de «Cuenta»." in texto_del_pdf(correos.adjuntos[0])


def test_si_el_pdf_falla_no_sale_el_correo_se_reintenta_y_avisa(
        app, ajuste, correos, motor_app, monkeypatch, motor_migrador):  # noqa: F811
    c, h, u = entrar(app, "ana")
    con_correo(motor_app, u)

    def roto(*a, **k):
        raise RuntimeError("fuente perdida")

    bueno = correo_cobro.confirmacion_pdf
    monkeypatch.setattr(correo_cobro, "confirmacion_pdf", roto)
    pagar(app, c, h)
    worker.comprobar("cobro", motor_app, None, 0.0)
    assert correos == [] and compras(motor_migrador)[0]["correo_confirmacion_en"] is None
    (alerta,) = filas(motor_migrador, "select * from alertas")
    assert (alerta["tipo"], alerta["detalle"]) == ("cobro_pdf", "pase")
    monkeypatch.setattr(correo_cobro, "confirmacion_pdf", bueno)
    worker.comprobar("cobro", motor_app, None, 0.0)
    assert [x[1] for x in correos] == ["Tu compra en Horma: pase de 30 días"]
    assert len(correos.adjuntos[0]) == 1


def test_en_real_sin_datos_del_vendedor_el_cobro_no_arranca(ajuste):  # noqa: F811
    """D-450: el vendedor sale en el PDF; sin sus datos no se enciende, y «Horma» no los sustituye."""
    ajuste(HORMA_COBRO_MODO="real", STRIPE_CLAVE_SECRETA="sk_live_x", STRIPE_SECRETO_AVISO="w",
           STRIPE_IVA="t", HORMA_RESPONSABLE_NOMBRE="", HORMA_RESPONSABLE_NIF="",
           HORMA_RESPONSABLE_DOMICILIO="", HORMA_RESPONSABLE_CORREO="")
    assert arranque.problemas_del_cobro(config.ajustes()) == [
        "Falta HORMA_RESPONSABLE_NOMBRE", "Falta HORMA_RESPONSABLE_NIF", "Falta HORMA_RESPONSABLE_DOMICILIO",
        "Falta HORMA_RESPONSABLE_CORREO"]
