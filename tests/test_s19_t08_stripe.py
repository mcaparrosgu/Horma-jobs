"""Spec 019, T08 (RF-19.6, RF-19.9, RF-19.27): el módulo de Stripe, su simulado y el guion que prepara la
cuenta. Sin red: el cliente es de mentira y los avisos van firmados con un secreto de prueba."""
import json
import re
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

from horma.config import Ajustes
from horma.web import cobro_stripe as cs

RAIZ = Path(__file__).resolve().parent.parent
AHORA = 1_800_000_000


class Objeto(dict):
    """Como los de Stripe: campos por atributo y `to_dict`."""

    def __getattr__(self, k):
        return self[k]

    def to_dict(self):
        return dict(self)


def servicio(**metodos):
    return SimpleNamespace(**metodos)


class ClienteDeMentira:
    def __init__(self):
        self.llamadas, self.tipos, self.avisos = [], [], []
        anota = self.llamadas.append

        def crear_sesion(params, options=None):
            anota(("sesion", params))
            return Objeto(id="cs_1", url="https://checkout.stripe.test/cs_1")

        def devolver(params, options=None):
            anota(("devolucion", params, options))
            return Objeto(id="re_1")

        def crear_tipo(params):
            tipo = Objeto(id=f"txr_{len(self.tipos) + 1}", **params)
            self.tipos.append(tipo)
            return tipo

        def crear_aviso(params):
            aviso = Objeto(id=f"we_{len(self.avisos) + 1}", secret="whsec_nuevo", **params)
            self.avisos.append(aviso)
            return aviso

        self.v1 = servicio(
            checkout=servicio(sessions=servicio(
                create=crear_sesion,
                retrieve=lambda id: Objeto(id=id, payment_status="paid", invoice="in_1"))),
            refunds=servicio(create=devolver),
            invoices=servicio(retrieve=lambda id: Objeto(id=id, hosted_invoice_url=f"https://f/{id}")),
            tax_rates=servicio(list=lambda params: Objeto(data=list(self.tipos)), create=crear_tipo),
            webhook_endpoints=servicio(list=lambda params: Objeto(data=list(self.avisos)),
                                       create=crear_aviso))


@pytest.fixture
def ajustes_prueba():
    return Ajustes(_env_file=None, horma_cobro_modo="prueba", stripe_clave_secreta="sk_test_x",
                   stripe_secreto_aviso="whsec_prueba", stripe_iva="txr_iva", horma_dominio="horma.test")


def test_la_sesion_es_un_pago_unico_sin_cliente_ni_tarjeta_guardada(ajustes_prueba, monkeypatch):
    monkeypatch.setattr(cs.time, "time", lambda: AHORA)
    cliente = ClienteDeMentira()
    sesion = cs.Stripe(ajustes_prueba, cliente).crear_sesion(
        "ref-1", "pase", 1299, "https://horma.test/comprar/hecho")
    assert (sesion.id, sesion.url) == ("cs_1", "https://checkout.stripe.test/cs_1")
    p = cliente.llamadas[0][1]
    assert (p["mode"], p["submit_type"], p["locale"]) == ("payment", "pay", "es")
    linea = p["line_items"][0]
    assert linea["quantity"] == 1 and linea["tax_rates"] == ["txr_iva"]
    assert linea["price_data"]["currency"] == "eur" and linea["price_data"]["unit_amount"] == 1299
    assert p["client_reference_id"] == "ref-1"
    assert p["invoice_creation"] == {"enabled": True, "invoice_data": {"metadata": {"compra": "ref-1"}}}
    assert p["success_url"] == "https://horma.test/comprar/hecho?compra=ref-1"
    assert p["cancel_url"] == "https://horma.test/comprar/hecho?compra=ref-1&cancelada=1"
    assert 30 * 60 <= p["expires_at"] - AHORA <= 31 * 60   # Stripe no admite menos de 30 minutos
    assert not {"customer", "customer_email", "customer_creation", "payment_intent_data",
                "payment_method_types"} & set(p)
    assert "setup_future_usage" not in json.dumps(p) and "@" not in json.dumps(p)


def test_lee_la_sesion_la_factura_y_devuelve_con_clave_de_idempotencia(ajustes_prueba):
    cliente = ClienteDeMentira()
    s = cs.Stripe(ajustes_prueba, cliente)
    sesion = s.leer_sesion("cs_1")
    assert sesion["payment_status"] == "paid"
    assert s.factura_url(sesion["invoice"]) == "https://f/in_1" and s.factura_url(None) is None
    s.devolver("pi_1", 1105, "desistir-ref-1")
    assert cliente.llamadas[0] == ("devolucion", {"payment_intent": "pi_1", "amount": 1105},
                                   {"idempotency_key": "desistir-ref-1"})


def test_un_fallo_de_stripe_sale_como_no_disponible(ajustes_prueba):
    cliente = ClienteDeMentira()

    def falla(*a, **k):
        raise cs.stripe.APIConnectionError("sin red")
    cliente.v1.checkout.sessions.retrieve = falla
    with pytest.raises(cs.StripeNoDisponible):
        cs.Stripe(ajustes_prueba, cliente).leer_sesion("cs_1")


def test_leer_aviso_acepta_la_firma_buena_y_rechaza_la_mala(ajustes_prueba):
    s = cs.Stripe(ajustes_prueba, ClienteDeMentira())
    cuerpo = json.dumps({"id": "evt_1", "object": "event", "type": "checkout.session.completed",
                         "data": {"object": {"id": "cs_1", "object": "checkout.session"}}}).encode()
    aviso = s.leer_aviso(cuerpo, cs.firmar(cuerpo, "whsec_prueba"))
    assert aviso["type"] == "checkout.session.completed" and aviso["data"]["object"]["id"] == "cs_1"
    for firma in (cs.firmar(cuerpo, "whsec_otro"), "t=1,v1=00", "", cs.firmar(cuerpo, "whsec_prueba", t=1)):
        with pytest.raises(cs.FirmaNoValida):
            s.leer_aviso(cuerpo, firma)
    with pytest.raises(cs.FirmaNoValida):
        s.leer_aviso(cuerpo + b" ", cs.firmar(cuerpo, "whsec_prueba"))


def test_sin_secreto_no_vale_ningun_aviso(ajustes_prueba):
    a = ajustes_prueba.model_copy(update={"stripe_secreto_aviso": ""})
    with pytest.raises(cs.FirmaNoValida):
        cs.Stripe(a, ClienteDeMentira()).leer_aviso(b"{}", cs.firmar(b"{}", ""))


def test_sin_clave_no_hay_stripe():
    assert cs.crear_stripe(Ajustes(_env_file=None)) is None


def test_el_simulado_paga_y_firma_sin_red():
    s = cs.StripeSimulado()
    sesion = s.crear_sesion("ref-1", "paquete", 399, "https://horma.test/comprar/hecho")
    assert s.leer_sesion(sesion.id)["payment_status"] == "unpaid"
    s.pagar(sesion.id)
    leida = s.leer_sesion(sesion.id)
    assert (leida["payment_status"], leida["amount_total"], leida["currency"]) == ("paid", 399, "eur")
    assert leida["client_reference_id"] == "ref-1" and leida["payment_intent"]
    cuerpo, firma = s.aviso("checkout.session.completed", leida)
    assert s.leer_aviso(cuerpo, firma)["data"]["object"]["id"] == sesion.id
    s.devolver(leida["payment_intent"], 100, "clave")
    s.devolver(leida["payment_intent"], 100, "clave")   # repetida: una sola devolución
    assert s.devoluciones == {"clave": (leida["payment_intent"], 100)}


def test_preparar_crea_el_iva_y_el_aviso_una_sola_vez():
    cliente = ClienteDeMentira()
    primera = cs.preparar(cliente, "horma.test")
    assert primera == {"STRIPE_IVA": "txr_1", "STRIPE_SECRETO_AVISO": "whsec_nuevo"}
    tipo, aviso = cliente.tipos[0], cliente.avisos[0]
    assert (tipo["percentage"], tipo["inclusive"], tipo["country"]) == (21, True, "ES")
    assert aviso["url"] == "https://horma.test/api/cobro/aviso"
    assert sorted(aviso["enabled_events"]) == sorted([
        "checkout.session.completed", "checkout.session.async_payment_succeeded",
        "checkout.session.async_payment_failed", "checkout.session.expired", "invoice.finalized",
        "charge.refunded", "charge.dispute.created"])
    assert cs.preparar(cliente, "horma.test") == {"STRIPE_IVA": "txr_1"}   # el secreto solo sale al crearlo
    assert len(cliente.tipos) == 1 and len(cliente.avisos) == 1


def test_solo_el_modulo_de_stripe_importa_stripe():
    contratos = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    contratos = contratos["tool"]["importlinter"]["contracts"]
    c = next(c for c in contratos if c.get("forbidden_modules") == ["stripe"])
    assert c["source_modules"] == ["horma"]
    assert c["ignore_imports"] == ["horma.web.cobro_stripe -> stripe"]
    importa = re.compile(r"^\s*(import|from) stripe\b", re.M)
    otros = [str(f.relative_to(RAIZ)) for d in ("horma", "scripts") for f in (RAIZ / d).rglob("*.py")
             if f.name != "cobro_stripe.py" and importa.search(f.read_text(encoding="utf-8"))]
    assert otros == []


def test_el_guion_no_toca_una_cuenta_real_sin_pedirlo(monkeypatch, capsys):
    import importlib.util

    espec = importlib.util.spec_from_file_location("stripe_preparar", RAIZ / "scripts" / "stripe_preparar.py")
    guion = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(guion)
    cliente = ClienteDeMentira()
    monkeypatch.setattr(guion, "ajustes", lambda: Ajustes(_env_file=None, stripe_clave_secreta="sk_live_x",
                                                         horma_dominio="horma.test"))
    assert guion.main([], cliente) == 1 and cliente.tipos == []
    assert guion.main(["--real"], cliente) == 0
    assert "STRIPE_IVA=txr_1" in capsys.readouterr().out
