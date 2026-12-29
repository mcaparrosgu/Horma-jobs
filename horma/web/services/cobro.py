"""Cobro (spec 019): los precios de Admin, lo que se ofrece comprar (RF-19.4) y lo que se devuelve al
desistir (RF-19.17). Los importes, siempre en céntimos y con IVA."""
import json
from uuid import UUID

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.config import ajustes
from horma.web import alertas, correo_cobro, correo_usuaria
from horma.web.cobro_stripe import CADUCA_S, StripeNoDisponible
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import contacto, presupuesto, topes

PRECIOS = ("precio_pase_cent", "precio_paquete_cent")
_VALORES = (*PRECIOS, "pase_dias", "paquete_candidaturas")
# Las dos casillas de antes de pagar (RF-19.5, D-341). Cambiar un texto pide cambiar la versión: cada compra
# guarda lo que ella marcó.
CASILLAS_VERSION = "2026-12-29"
CASILLAS = ("Quiero empezar a usarlo ahora, sin esperar 14 días.",
            "Sé que, si desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un "
            "paquete gastado entero.")
NO_DISPONIBLE = "El pago no está disponible ahora. No se ha cobrado nada. Prueba dentro de un rato."
CONFIRMANDO = "Estamos confirmando tu pago…"
NO_COBRADO = "No se ha cobrado nada."


class PagoNoDisponible(Exception):
    """Sin clave de Stripe o sin respuesta suya."""


def euros(cent: int) -> str:
    return f"{cent // 100},{cent % 100:02d} €"


def devolucion_cent(importe_cent: int, usadas: int, total: int) -> int:
    """El precio menos lo usado, proporcional; el cargo redondea hacia abajo, a su favor (S14)."""
    return importe_cent - importe_cent * min(usadas, total) // total


def valores(s: Session) -> dict[str, int]:
    """Los precios y lo que trae cada producto. Los lee cualquier sesión (RLS `lectura_precios`)."""
    return {c: int(v) for c, v in s.execute(text(
        "select clave, valor from ajustes_sistema where clave = any(:c)"), {"c": list(_VALORES)})}


def productos_de(v: dict[str, int], plan: str, aviso: str | None, margen: str | None) -> list[dict]:
    """Lo que le toca comprar en cada caso, en el orden en que se pinta (RF-19.4)."""
    n, dias = v["paquete_candidaturas"], v["pase_dias"]

    def producto(clave: str, texto: str) -> dict:
        cent = v[f"precio_{clave}_cent"]
        return {"producto": clave, "texto": f"{texto} · {euros(cent)}", "precio_cent": cent,
                "url": f"/comprar/{clave}"}

    if aviso == "sin_plan":
        return [producto("paquete", f"{n} candidaturas"), producto("pase", f"Pase de {dias} días")]
    if plan == "pase" and (aviso in ("agotadas", "periodo") or margen == "periodo"):
        return [producto("paquete", f"Añadir {n} candidaturas")]
    return []


def precios(engine: Engine) -> dict:
    """Admin › Costes, «Precios»: los de ahora y los de fábrica."""
    with sesion_sistema(engine) as s:
        filas = {f.clave: f for f in s.execute(text(
            "select clave, valor, fabrica from ajustes_sistema where clave = any(:c)"), {"c": list(PRECIOS)})}
    return {"valores": {c: int(filas[c].valor) for c in PRECIOS},
            "fabrica": {c: int(filas[c].fabrica) for c in PRECIOS}}


def guardar_precios(engine: Engine, nuevos: dict) -> None:
    """Valen para la compra siguiente: cada compra guarda su importe."""
    with sesion_sistema(engine) as s:
        for clave in PRECIOS:
            if clave in nuevos:
                s.execute(text("update ajustes_sistema set valor = :v where clave = :c"),
                          {"v": nuevos[clave], "c": clave})


def precios_de_fabrica(engine: Engine) -> None:
    with sesion_sistema(engine) as s:
        s.execute(text("update ajustes_sistema set valor = fabrica where clave = any(:c)"),
                  {"c": list(PRECIOS)})


def valores_de_condiciones(engine: Engine, candidaturas_pase: int) -> dict[str, str]:
    """Los precios y los dos ejemplos de la devolución de las condiciones (RF-19.21)."""
    with sesion_sistema(engine) as s:
        v = valores(s)
    pase, paquete = v["precio_pase_cent"], v["precio_paquete_cent"]
    return {"precio_pase": euros(pase), "precio_paquete": euros(paquete),
            "devuelve_pase": euros(devolucion_cent(pase, 3, candidaturas_pase)),
            "devuelve_paquete": euros(devolucion_cent(paquete, 2, v["paquete_candidaturas"]))}


def al_borrar(engine: Engine, usuaria_id: int) -> str | None:
    """Lo comprado que pierde si borra la cuenta, para la confirmación (RF-19.26); un código no cuenta."""
    with sesion_de(engine, usuaria_id) as s:
        saldo, hasta = s.execute(text(
            "select saldo_paquete(:u), (select (max(hasta) at time zone 'Europe/Madrid')::date from pases "
            "where usuaria_id = :u and origen = 'compra' and hasta > now())"), {"u": usuaria_id}).one()
    partes = []
    if saldo:
        partes.append(f"{saldo} candidatura{'s' if saldo != 1 else ''} de paquete sin usar")
    if hasta:
        partes.append(f"tu pase hasta el {presupuesto.fecha(hasta)}")
    if not partes:
        return None
    pierde = "se pierde" if len(partes) == 1 and (hasta or saldo == 1) else "se pierden"
    return (f"Tienes {' y '.join(partes)}: {pierde} al borrar tu cuenta. Si compraste hace menos de 14 días, "
            'puedes desistir antes en «Tus compras».')


def _candidaturas(s: Session, v: dict[str, int], producto: str) -> int:
    if producto == "paquete":
        return v["paquete_candidaturas"]
    return s.execute(text("select candidaturas_periodo from planes where clave = 'pase'")).scalar_one()


def antes_de_pagar(engine: Engine, usuaria_id: int, producto: str) -> dict:
    """Lo que dice la pantalla antes de pagar, con los valores de Admin (RF-19.5)."""
    with sesion_de(engine, usuaria_id) as s:
        v = valores(s)
        n, precio = _candidaturas(s, v, producto), euros(v[f"precio_{producto}_cent"])
        hasta = s.execute(text(
            "select (max(hasta) at time zone 'Europe/Madrid')::date from pases "
            "where usuaria_id = :u and hasta > now()"), {"u": usuaria_id}).scalar_one()
    empieza = None
    if producto == "pase":
        texto = (f"Pase de {v['pase_dias']} días: {n} candidaturas. {precio}, IVA incluido. Un solo pago: no "
                 "se renueva. Puedes desistir en 14 días.")
        if hasta:
            empieza = f"Empieza el {presupuesto.fecha(hasta)}, cuando acabe el que tienes."
    else:
        texto = (f"{n} candidaturas que no caducan. {precio}, IVA incluido. Un solo pago. Puedes desistir "
                 "en 14 días.")
    return {"producto": producto, "texto": texto, "empieza": empieza, "casillas": list(CASILLAS)}


def crear_compra(engine: Engine, stripe, usuaria_id: int, producto: str, condiciones_version: str,
                 vuelta: str) -> str:
    """Crea la compra pendiente, con el importe de Admin, y devuelve la dirección del pago (RF-19.6)."""
    if stripe is None:
        raise PagoNoDisponible(NO_DISPONIBLE)
    with sesion_de(engine, usuaria_id) as s:
        v = valores(s)
        importe = v[f"precio_{producto}_cent"]
        ref = str(s.execute(text(
            "insert into compras (usuaria_id, producto, importe_cent, candidaturas, casillas, "
            "condiciones_version) values (:u, :p, :i, :n, cast(:c as jsonb), :v) returning ref"),
            {"u": usuaria_id, "p": producto, "i": importe, "n": _candidaturas(s, v, producto),
             "c": json.dumps({"version": CASILLAS_VERSION, "textos": CASILLAS}, ensure_ascii=False),
             "v": condiciones_version}).scalar_one())
    try:
        sesion = stripe.crear_sesion(ref, producto, importe, vuelta)
    except StripeNoDisponible as e:
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set estado = 'fallida' where ref = :r"), {"r": ref})
        raise PagoNoDisponible(NO_DISPONIBLE) from e
    with sesion_sistema(engine) as s:
        s.execute(text("update compras set stripe_sesion = :s where ref = :r"), {"s": sesion.id, "r": ref})
    return sesion.url


def _ref(sesion: dict) -> str | None:
    """La referencia de la compra; `None` si la sesión de Stripe no es de Horma."""
    try:
        return str(UUID(str(sesion.get("client_reference_id"))))
    except ValueError:
        return None


def _guardar_factura(engine: Engine, ref: str, url: str | None) -> None:
    if url:
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set factura_url = :u where ref = :r"), {"u": url, "r": ref})


def enviar_confirmacion(engine: Engine, ref: str, sin_factura: bool = False) -> None:
    """El correo de RF-19.10, una sola vez: se marca antes de mandarlo y, si no sale, se desmarca para
    reintentarlo. Sin enlace de factura espera, salvo `sin_factura`."""
    with sesion_sistema(engine) as s:
        compra = s.execute(text(
            "select usuaria_id, producto, importe_cent, candidaturas, casillas, condiciones_version, "
            "factura_url, pagada_en, pase_id from compras "
            "where ref = :r and estado = 'pagada' and correo_confirmacion_en is null"), {"r": ref}).first()
    if compra is None or not (compra.factura_url or sin_factura):
        return
    destino = contacto.ver(engine, compra.usuaria_id).correo
    if not destino:
        return
    hasta = None
    if compra.producto == "pase":
        with sesion_de(engine, compra.usuaria_id) as s:
            hasta = s.execute(text(
                "select (hasta at time zone 'Europe/Madrid')::date from pases where id = :p"),
                {"p": compra.pase_id}).scalar_one_or_none()
    planes = topes.valores_publicos(engine)
    valores = {**planes, **valores_de_condiciones(engine, planes["pase_candidaturas"])}
    asunto, cuerpo = correo_cobro.confirmacion(compra, hasta, valores, ajustes())
    with sesion_sistema(engine) as s:
        mia = s.execute(text(
            "update compras set correo_confirmacion_en = now() "
            "where ref = :r and correo_confirmacion_en is null returning 1"), {"r": ref}).first()
    if mia and not correo_usuaria.enviar_del_cobro(destino, asunto, cuerpo, ajustes()):
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set correo_confirmacion_en = null where ref = :r"), {"r": ref})


def enviar_pendientes(engine: Engine) -> None:
    """Las confirmaciones que no salieron o que esperaban su factura: sin enlace, a los 10 minutos."""
    with sesion_sistema(engine) as s:
        refs = s.execute(text(
            "select ref from compras where estado = 'pagada' and correo_confirmacion_en is null "
            "and pagada_en > now() - interval '3 days' "
            "and (factura_url is not null or pagada_en < now() - interval '10 minutes')")).scalars().all()
    for ref in refs:
        enviar_confirmacion(engine, str(ref), sin_factura=True)


def confirmar(engine: Engine, stripe, sesion: dict) -> str | None:
    """Activa lo comprado, una sola vez, con una sesión de Checkout ya pagada (RF-19.7); `None` si no lo está.
    Un cobro que no cuadra con su compra no activa nada y deja una alerta, sin identificadores."""
    ref = _ref(sesion)
    if ref is None or sesion.get("payment_status") != "paid":
        return None
    importe = sesion.get("amount_total")
    with sesion_sistema(engine) as s:
        compra = s.execute(
            text("select producto, importe_cent from compras where ref = :r"), {"r": ref}).first()
        if compra and sesion.get("currency") != "eur":
            resultado = "no_coincide"
        else:
            resultado = s.execute(text("select confirmar_compra(:r, :s, :p, :i)"),
                                  {"r": ref, "s": sesion["id"], "p": sesion.get("payment_intent"),
                                   "i": importe}).scalar_one()
        if resultado in ("no_coincide", "no_existe"):
            alertas.avisar_ingesta(s, "cobro_importe", compra.producto if compra else "sin compra",
                                   (importe or 0) / 100, compra.importe_cent / 100 if compra else 0)
    if resultado == "pagada":
        try:
            _guardar_factura(engine, ref, stripe.factura_url(sesion.get("invoice")))
        except StripeNoDisponible:
            pass   # llegará con `invoice.finalized`
        enviar_confirmacion(engine, ref)
    return resultado


def _cerrar(engine: Engine, sesion: dict, estado: str) -> None:
    """Solo lo pendiente: un aviso que llega tarde no deshace un cobro."""
    if ref := _ref(sesion):
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set estado = :e where ref = :r and estado = 'pendiente'"),
                      {"e": estado, "r": ref})


def atender(engine: Engine, stripe, evento: dict) -> None:
    """Un aviso de Stripe ya verificado. Puede llegar repetido o fuera de orden."""
    tipo, objeto = evento["type"], evento["data"]["object"]
    if tipo in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        confirmar(engine, stripe, objeto)
    elif tipo == "invoice.finalized":
        if ref := _ref({"client_reference_id": (objeto.get("metadata") or {}).get("compra")}):
            _guardar_factura(engine, ref, objeto.get("hosted_invoice_url"))
            enviar_confirmacion(engine, ref)
    elif tipo == "checkout.session.async_payment_failed":
        _cerrar(engine, objeto, "fallida")
    elif tipo == "checkout.session.expired":
        _cerrar(engine, objeto, "caducada")


def estado_de(engine: Engine, stripe, usuaria_id: int, ref: str, cancelada: bool) -> dict | None:
    """Lo que se le dice al volver de Stripe (RF-19.8); `None` si la compra no es suya. Si no está pagada, se
    le pregunta a Stripe, y solo se afirma que no se ha cobrado cuando Stripe lo confirma."""
    def leer():
        with sesion_de(engine, usuaria_id) as s:
            return s.execute(text(
                "select c.producto, c.estado, c.candidaturas, c.stripe_sesion, "
                "(p.hasta at time zone 'Europe/Madrid')::date as hasta "
                "from compras c left join pases p on p.id = c.pase_id where c.ref = :r"), {"r": ref}).first()

    compra = leer()
    if compra is None:
        return None
    en_stripe = None
    if compra.estado not in ("pagada", "desistida") and compra.stripe_sesion and stripe is not None:
        try:
            en_stripe = stripe.leer_sesion(compra.stripe_sesion)
        except StripeNoDisponible:
            pass
        else:
            if confirmar(engine, stripe, en_stripe) is None and en_stripe.get("status") == "expired":
                _cerrar(engine, en_stripe, "caducada")
            compra = leer()
    if compra.estado == "desistida":
        return {"estado": "desistida"}
    if compra.estado == "pagada":
        if compra.producto == "paquete":
            mensaje = f"Ya tienes {compra.candidaturas} candidaturas más. No caducan."
        else:
            mensaje = (f"Ya tienes tu pase: {compra.candidaturas} candidaturas hasta el "
                       f"{presupuesto.fecha(compra.hasta)}.")
        return {"estado": "pagada", "mensaje": mensaje}
    sin_respuesta = compra.stripe_sesion is not None and en_stripe is None
    abandonada = cancelada and en_stripe is not None and en_stripe.get("status") == "open"
    if not sin_respuesta and (compra.estado != "pendiente" or abandonada):
        return {"estado": "no_cobrado", "mensaje": NO_COBRADO}
    return {"estado": "confirmando", "mensaje": CONFIRMANDO}


def caducar(engine: Engine) -> int:
    """Las pendientes cuya sesión de Stripe ya no se puede pagar (RF-19.8), por si no llega su aviso."""
    with sesion_sistema(engine) as s:
        return s.execute(text(
            "update compras set estado = 'caducada' where estado = 'pendiente' "
            "and creada_en < now() - make_interval(secs => :s)"), {"s": CADUCA_S}).rowcount
