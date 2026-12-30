"""Stripe (spec 019, RF-19.6, RF-19.9 y RF-19.27): el único módulo que importa su SDK. Pago único en
Checkout alojado; a Stripe solo va la referencia opaca de la compra. `StripeSimulado` tiene la misma interfaz
y no sale a la red."""
import hashlib
import hmac
import json
import time
from contextlib import contextmanager
from dataclasses import dataclass

import stripe

from horma.config import Ajustes

NOMBRES = {"pase": "Pase de 30 días de Horma", "paquete": "5 candidaturas de Horma"}
# Stripe no admite menos de 30 minutos desde que crea la sesión: el minuto de más cubre el viaje.
CADUCA_S = 31 * 60
ESPERA_S = 10  # con ella mirando
IVA = {"display_name": "IVA", "percentage": 21, "inclusive": True, "country": "ES", "tax_type": "vat"}
MARCA = "horma-iva-21"
EVENTOS = ("checkout.session.completed", "checkout.session.async_payment_succeeded",
           "checkout.session.async_payment_failed", "checkout.session.expired", "invoice.finalized",
           "charge.refunded", "charge.dispute.created")
RUTA_AVISO = "/api/cobro/aviso"


class FirmaNoValida(Exception):
    """El aviso no lo ha firmado Stripe, ha caducado o está tocado."""


class StripeNoDisponible(Exception):
    """Stripe no ha contestado o ha rechazado la petición."""


@dataclass(frozen=True)
class Sesion:
    id: str
    url: str


def firmar(cuerpo: bytes, secreto: str, t: int | None = None) -> str:
    """La cabecera `Stripe-Signature` de un aviso, con el esquema de Stripe (para el simulado y los tests)."""
    t = int(time.time()) if t is None else t
    v1 = hmac.new(secreto.encode(), f"{t}.".encode() + cuerpo, hashlib.sha256).hexdigest()
    return f"t={t},v1={v1}"


def _leer_aviso(cuerpo: bytes, firma: str, secreto: str) -> dict:
    if not secreto.strip():
        raise FirmaNoValida("sin secreto")
    try:
        return stripe.Webhook.construct_event(cuerpo, firma, secreto).to_dict()
    except (stripe.SignatureVerificationError, ValueError) as e:
        raise FirmaNoValida(type(e).__name__) from e


@contextmanager
def _sin_fallos():
    try:
        yield
    except stripe.StripeError as e:
        raise StripeNoDisponible(type(e).__name__) from e


def cliente(clave: str):
    return stripe.StripeClient(clave, max_network_retries=1,
                               http_client=stripe.HTTPXClient(timeout=ESPERA_S, allow_sync_methods=True))


class Stripe:
    def __init__(self, a: Ajustes, con=None):
        self._secreto, self._iva = a.stripe_secreto_aviso.strip(), a.stripe_iva.strip()
        self._c = con or cliente(a.stripe_clave_secreta.strip())

    def crear_sesion(self, ref: str, producto: str, importe_cent: int, vuelta: str) -> Sesion:
        """`vuelta`: la página a la que Stripe la devuelve, pague o cancele."""
        url = f"{vuelta}?compra={ref}"
        linea = {"quantity": 1,
                 "price_data": {"currency": "eur", "unit_amount": importe_cent,
                                "product_data": {"name": NOMBRES[producto]}}}
        if self._iva:
            linea["tax_rates"] = [self._iva]
        with _sin_fallos():
            s = self._c.v1.checkout.sessions.create({
                "mode": "payment", "submit_type": "pay", "locale": "es", "line_items": [linea],
                "client_reference_id": ref, "expires_at": int(time.time()) + CADUCA_S,
                "invoice_creation": {"enabled": True, "invoice_data": {"metadata": {"compra": ref}}},
                "success_url": url, "cancel_url": f"{url}&cancelada=1"})
        return Sesion(s.id, s.url)

    def leer_sesion(self, sesion_id: str) -> dict:
        with _sin_fallos():
            return self._c.v1.checkout.sessions.retrieve(sesion_id).to_dict()

    def devolver(self, pago: str, importe_cent: int, clave_idempotencia: str) -> None:
        with _sin_fallos():
            self._c.v1.refunds.create({"payment_intent": pago, "amount": importe_cent},
                                      {"idempotency_key": clave_idempotencia})

    def factura_url(self, factura_id: str | None) -> str | None:
        if not factura_id:
            return None
        with _sin_fallos():
            return self._c.v1.invoices.retrieve(factura_id).to_dict().get("hosted_invoice_url")

    def leer_aviso(self, cuerpo: bytes, firma: str) -> dict:
        return _leer_aviso(cuerpo, firma, self._secreto)


def crear_stripe(a: Ajustes) -> Stripe | None:
    """`None` sin clave: el pago no está disponible."""
    return Stripe(a) if a.stripe_clave_secreta.strip() else None


class StripeSimulado:
    """En memoria, para los tests y las capturas: nadie paga nada."""

    SECRETO = "whsec_simulado"

    def __init__(self, url: str = "https://checkout.stripe.test/pagar"):
        self._url = url
        self.sesiones: dict[str, dict] = {}
        self.devoluciones: dict[str, tuple[str, int]] = {}
        self.caido = False

    def _o_falla(self) -> None:
        if self.caido:
            raise StripeNoDisponible("simulado")

    def crear_sesion(self, ref: str, producto: str, importe_cent: int, vuelta: str) -> Sesion:
        self._o_falla()
        i = f"cs_sim_{ref}"
        self.sesiones[i] = {"id": i, "object": "checkout.session", "client_reference_id": ref,
                            "amount_total": importe_cent, "currency": "eur", "payment_status": "unpaid",
                            "status": "open", "payment_intent": None, "invoice": None,
                            "vuelta": f"{vuelta}?compra={ref}"}
        return Sesion(i, f"{self._url}?sesion={i}")

    def pagar(self, sesion_id: str) -> dict:
        s = self.sesiones[sesion_id]
        ref = s["client_reference_id"]
        s.update(payment_status="paid", status="complete", payment_intent=f"pi_sim_{ref}",
                 invoice=f"in_sim_{ref}")
        return s

    def leer_sesion(self, sesion_id: str) -> dict:
        self._o_falla()
        return dict(self.sesiones[sesion_id])

    def devolver(self, pago: str, importe_cent: int, clave_idempotencia: str) -> None:
        self._o_falla()
        self.devoluciones[clave_idempotencia] = (pago, importe_cent)

    def factura_url(self, factura_id: str | None) -> str | None:
        return f"https://factura.stripe.test/{factura_id}" if factura_id else None

    def aviso(self, tipo: str, objeto: dict) -> tuple[bytes, str]:
        """Cuerpo y firma de un aviso, como los que manda Stripe."""
        cuerpo = json.dumps({"id": "evt_sim", "object": "event", "type": tipo,
                             "data": {"object": objeto}}).encode()
        return cuerpo, firmar(cuerpo, self.SECRETO)

    def leer_aviso(self, cuerpo: bytes, firma: str) -> dict:
        return _leer_aviso(cuerpo, firma, self.SECRETO)


def preparar(con, dominio: str) -> dict:
    """Crea una sola vez el tipo de IVA (21 %, incluido) y el aviso web; devuelve lo que va a `.env`.
    El secreto del aviso, Stripe solo lo enseña al crearlo."""
    url = f"https://{dominio}{RUTA_AVISO}"
    with _sin_fallos():
        tipos = con.v1.tax_rates.list({"active": True, "limit": 100}).data
        tipo = next((t for t in tipos if (t.to_dict().get("metadata") or {}).get("horma") == MARCA), None)
        tipo = tipo or con.v1.tax_rates.create({**IVA, "metadata": {"horma": MARCA}})
        salida = {"STRIPE_IVA": tipo.id}
        if not any(a.url == url for a in con.v1.webhook_endpoints.list({"limit": 100}).data):
            nuevo = con.v1.webhook_endpoints.create(
                {"url": url, "enabled_events": list(EVENTOS), "api_version": stripe.api_version})
            salida["STRIPE_SECRETO_AVISO"] = nuevo.secret
    return salida
