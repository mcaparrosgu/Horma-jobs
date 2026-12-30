"""Cobro (spec 019): los precios de Admin, lo que se ofrece comprar (RF-19.4) y lo que se devuelve al
desistir (RF-19.17). Los importes, siempre en céntimos y con IVA."""
import base64
import hashlib
import hmac
import json
import logging
from datetime import datetime
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.config import ajustes
from horma.web import alertas, cifrado, correo_cobro, correo_usuaria
from horma.web.cobro_stripe import CADUCA_S, StripeNoDisponible
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import contacto, presupuesto, topes

log = logging.getLogger("horma.cobro")
euros = presupuesto.euros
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
PLAZO_DIAS = 14   # días naturales desde el pago (RF-19.14)
NADA_QUE_DEVOLVER = "Has usado todas las candidaturas de esta compra: no hay nada que devolver."
AVISO_DIAS = 3   # días antes de acabar el pase (RF-19.12)
BAJA_HECHA = "Hecho: no te avisaremos cuando se acabe tu pase."


class PagoNoDisponible(Exception):
    """Sin clave de Stripe o sin respuesta suya."""


class NoSeDesiste(Exception):
    """Fuera de plazo, ya desistida o sin nada que devolver; el mensaje es para ella."""


class FichaNoValida(Exception):
    """Enlace de baja manipulado o ilegible."""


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


def precios_publicos(engine: Engine) -> dict[str, str]:
    """Los de Admin ya escritos, para quien los enseña: la portada, las condiciones y «Avísame»."""
    with sesion_sistema(engine) as s:
        v = valores(s)
    return {"precio_pase": euros(v["precio_pase_cent"]), "precio_paquete": euros(v["precio_paquete_cent"])}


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
    if not saldo and not hasta:
        return None
    quedan = "la candidatura que te queda" if saldo == 1 else f"las {saldo} candidaturas que te quedan"
    paquete = f"{quedan} del paquete" if saldo else None
    if hasta:
        pase = f"tu pase, activo hasta el {presupuesto.fecha(hasta)}"
        pierde = f"{pase}, y {paquete}" if paquete else pase
    else:
        pierde = paquete
    return (f"Si borras tu cuenta, pierdes {pierde}. Si compraste hace menos de 14 días, "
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
    a = ajustes()
    asunto, cuerpo = correo_cobro.confirmacion(compra, hasta, valores, a)
    try:
        pdf = correo_cobro.confirmacion_pdf(compra, hasta, valores, a)
    except Exception as e:  # noqa: BLE001 - sin PDF no sale el correo: se reintenta y avisa (RF-19.10)
        log.error("No se pudo preparar el PDF de la compra (%s)", type(e).__name__)
        with sesion_sistema(engine) as s:
            alertas.avisar_ingesta(s, "cobro_pdf", compra.producto, 1, 0)
        return
    with sesion_sistema(engine) as s:
        mia = s.execute(text(
            "update compras set correo_confirmacion_en = now() "
            "where ref = :r and correo_confirmacion_en is null returning 1"), {"r": ref}).first()
    adjuntos = ((correo_cobro.NOMBRE_PDF, pdf),)
    if mia and not correo_usuaria.enviar_del_cobro(destino, asunto, cuerpo, a, adjuntos):
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set correo_confirmacion_en = null where ref = :r"), {"r": ref})


def enviar_pendientes(engine: Engine) -> None:
    """Las confirmaciones que no salieron o que esperaban su factura (sin enlace, a los 10 minutos) y los
    acuses que no salieron."""
    with sesion_sistema(engine) as s:
        refs = s.execute(text(
            "select ref from compras where estado = 'pagada' and correo_confirmacion_en is null "
            "and pagada_en > now() - interval '3 days' "
            "and (factura_url is not null or pagada_en < now() - interval '10 minutes')")).scalars().all()
    for ref in refs:
        enviar_confirmacion(engine, str(ref), sin_factura=True)
    with sesion_sistema(engine) as s:
        acuses = s.execute(text(
            "select ref from compras where estado = 'desistida' and acuse_en is null "
            "and desistida_en > now() - interval '3 days'")).scalars().all()
    for ref in acuses:
        enviar_acuse(engine, str(ref))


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
    elif tipo == "charge.refunded":
        reflejar_devolucion(engine, objeto)
    elif tipo == "charge.dispute.created":
        disputa(engine, objeto)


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


_SELECT = (
    "select c.id, c.ref, c.usuaria_id, c.producto, c.importe_cent, c.candidaturas, c.estado, c.stripe_pago, "
    "c.pase_id, c.paquete_id, c.pagada_en, c.devuelto_cent, c.devolucion, c.factura_url, "
    "(now() at time zone 'Europe/Madrid')::date - (c.pagada_en at time zone 'Europe/Madrid')::date as dias, "
    "p.desde > now() as sin_empezar "
    "from compras c left join pases p on p.id = c.pase_id ")
_COMPRA = _SELECT + "where c.ref = :r and c.usuaria_id = :u and c.pagada_en is not null"


def _usadas(s: Session, c) -> int:
    """Las candidaturas ya contadas de esta compra (RF-19.17): las del pase en su periodo; las del paquete,
    del saldo gastado del más antiguo al más nuevo (S15)."""
    if c.producto == "pase":
        if c.pase_id is None:
            return 0
        return s.execute(text(
            "select coalesce((select del_pase from consumo where usuaria_id = :u and periodo_desde = "
            "(select desde from pases where id = :p)), 0)"), {"u": c.usuaria_id, "p": c.pase_id}).scalar_one()
    if c.paquete_id is None:
        return 0
    gastadas, antes, suyas = s.execute(text(
        "select coalesce((select sum(de_paquete) from consumo where usuaria_id = :u), 0), "
        "coalesce((select sum(q.candidaturas) from paquetes q, paquetes este where este.id = :p "
        "and q.usuaria_id = :u and (q.creado_en, q.id) < (este.creado_en, este.id)), 0), "
        "(select candidaturas from paquetes where id = :p)"), {"u": c.usuaria_id, "p": c.paquete_id}).one()
    return max(0, min(suyas, gastadas - antes))


def _situacion(s: Session, c) -> tuple[int, int, bool]:
    """(usadas, lo que se devuelve en céntimos, si está en plazo y sin desistir)."""
    usadas = _usadas(s, c)
    en_plazo = c.estado == "pagada" and c.dias <= PLAZO_DIAS
    return usadas, devolucion_cent(c.importe_cent, usadas, c.candidaturas), en_plazo


def _ficha(s: Session, c, dias_pase: int) -> dict:
    ref = str(c.ref)
    titulo = f"Pase de {dias_pase} días" if c.producto == "pase" else f"{c.candidaturas} candidaturas"
    ficha = {"ref": ref, "titulo": titulo, "fecha": c.pagada_en.isoformat(), "precio": euros(c.importe_cent),
             "estado": "Pagada", "factura_url": c.factura_url, "desistir_url": None, "sin_devolucion": None}
    if c.estado == "desistida":
        ficha["estado"] = (f"Desistida · {'devueltos' if c.devolucion == 'hecha' else 'te devolvemos'} "
                           f"{euros(c.devuelto_cent)}")
        return ficha
    _, devuelve, en_plazo = _situacion(s, c)
    if en_plazo and devuelve:
        ficha["desistir_url"] = f"/cuenta/desistir/{ref}"
    elif en_plazo:
        ficha["sin_devolucion"] = NADA_QUE_DEVOLVER
    return ficha


def tus_compras(engine: Engine, usuaria_id: int) -> list[dict]:
    """«Cuenta › Tus compras» (RF-19.14): las pagadas, la más reciente primero. Los códigos de pase no están
    (RF-19.19). No depende del modo del cobro: lo ya pagado se puede desistir aunque se apague."""
    with sesion_de(engine, usuaria_id) as s:
        dias = valores(s)["pase_dias"]
        filas = s.execute(text(
            _SELECT + "where c.usuaria_id = :u and c.pagada_en is not null "
            "order by c.pagada_en desc, c.id desc"), {"u": usuaria_id}).all()
        return [_ficha(s, c, dias) for c in filas]


def _texto_de_desistir(c, usadas: int, devuelve: int, quedan: int) -> str:
    base = f"Has usado {usadas} de las {c.candidaturas} candidaturas de este "
    if c.producto == "pase":
        fin = "Tu pase se quita" if c.sin_empezar else "Tu pase acaba ahora"
        return f"{base}pase. Te devolvemos {euros(devuelve)}. {fin}; todo lo que has hecho sigue aquí."
    cola = ("La que te queda de este paquete se quita." if quedan == 1
            else f"Las {quedan} que te quedan de este paquete se quitan.")
    return f"{base}paquete. Te devolvemos {euros(devuelve)}. {cola}"


def lo_que_se_devuelve(engine: Engine, usuaria_id: int, ref: str) -> dict | None:
    """La pantalla de RF-19.15; `None` si la compra no es suya. `NoSeDesiste` si ya no cabe."""
    with sesion_de(engine, usuaria_id) as s:
        c = s.execute(text(_COMPRA), {"r": ref, "u": usuaria_id}).first()
        if c is None:
            return None
        usadas, devuelve, en_plazo = _situacion(s, c)
    return _resumen(c, usadas, devuelve, en_plazo)


def _resumen(c, usadas: int, devuelve: int, en_plazo: bool) -> dict:
    if c.estado == "desistida":
        raise NoSeDesiste("Ya has desistido de esta compra.")
    if not en_plazo:
        raise NoSeDesiste(f"Han pasado más de {PLAZO_DIAS} días desde el pago: ya no puedes desistir.")
    if not devuelve:
        raise NoSeDesiste(NADA_QUE_DEVOLVER)
    return {"producto": c.producto, "usadas": usadas, "total": c.candidaturas, "devuelve": euros(devuelve),
            "texto": _texto_de_desistir(c, usadas, devuelve, c.candidaturas - usadas)}


def _acabar_pase(s: Session, c) -> None:
    """El pase acaba ahora (o no llega a empezar) y los encadenados detrás empiezan entonces, con sus días
    (S17)."""
    desde, hasta = s.execute(text("select desde, hasta from pases where id = :p for update"),
                             {"p": c.pase_id}).one()
    fin = s.execute(text("update pases set hasta = greatest(desde, now()) where id = :p returning hasta"),
                    {"p": c.pase_id}).scalar_one()
    for q_id, q_desde, q_hasta in s.execute(text(
            "select id, desde, hasta from pases where usuaria_id = :u and id <> :p and desde >= :h "
            "order by desde, id for update"), {"u": c.usuaria_id, "p": c.pase_id, "h": hasta}).all():
        nuevo = s.execute(text(
            "update pases set desde = :d, hasta = :d + (:fin - :ini) where id = :i returning hasta"),
            {"d": fin, "fin": q_hasta, "ini": q_desde, "i": q_id}).scalar_one()
        fin = nuevo


def _retirar(s: Session, c, usadas: int, devuelto: int, devolucion: str, acuse: bool = True) -> None:
    """Lo que pasa al desistir (RF-19.16) o al devolver Stripe por su cuenta (RF-19.18): el pase acaba o el
    paquete se queda en las usadas, y la compra pasa a desistida. Sin acuse, no hay correo de Horma."""
    s.execute(text("select pg_advisory_xact_lock(1700001, :u)"), {"u": c.usuaria_id})
    if c.producto == "pase" and c.pase_id is not None:
        _acabar_pase(s, c)
    elif c.paquete_id is not None:
        s.execute(text("update paquetes set candidaturas = :n, desistido_en = now() where id = :p"),
                  {"n": usadas, "p": c.paquete_id})
    s.execute(text(
        "update compras set estado = 'desistida', desistida_en = now(), devuelto_cent = :d, "
        "devolucion = :v, acuse_en = case when :a then null else now() end where id = :i"),
        {"d": devuelto, "v": devolucion, "a": acuse, "i": c.id})


def desistir(engine: Engine, stripe, usuaria_id: int, ref: str) -> dict | None:
    """Desiste de una compra (RF-19.16): todo lo de la base, en una transacción; después, la devolución en
    Stripe y el acuse, que se reintentan si fallan. `None` si la compra no es suya."""
    with sesion_sistema(engine) as s:
        c = s.execute(text(_COMPRA + " for update of c"), {"r": ref, "u": usuaria_id}).first()
        if c is None:
            return None
        usadas, devuelve, en_plazo = _situacion(s, c)
        resumen = _resumen(c, usadas, devuelve, en_plazo)
        _retirar(s, c, usadas, devuelve, "pendiente")
    devolver(engine, stripe, str(c.ref))
    enviar_acuse(engine, str(c.ref))
    return {"mensaje": f"Has desistido. Te devolvemos {resumen['devuelve']}: el banco puede tardar unos días "
                       "en mostrarlo. Te hemos enviado el acuse por correo."}


def devolver(engine: Engine, stripe, ref: str) -> bool:
    """Pide a Stripe la devolución pendiente de una compra, con una clave que impide hacerla dos veces."""
    with sesion_sistema(engine) as s:
        c = s.execute(text(
            "select stripe_pago, devuelto_cent from compras where ref = :r and estado = 'desistida' "
            "and devolucion = 'pendiente'"), {"r": ref}).first()
    if c is None or not c.stripe_pago:
        return False
    try:
        if stripe is None:
            raise StripeNoDisponible("sin clave")
        stripe.devolver(c.stripe_pago, c.devuelto_cent, f"desistir-{ref}")
    except StripeNoDisponible:
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set devolucion_intentos = devolucion_intentos + 1 "
                           "where ref = :r"), {"r": ref})
        return False
    with sesion_sistema(engine) as s:
        s.execute(text("update compras set devolucion = 'hecha' where ref = :r"), {"r": ref})
    return True


def enviar_acuse(engine: Engine, ref: str) -> None:
    """El acuse del desistimiento (RF-19.16), una sola vez, como la confirmación."""
    with sesion_sistema(engine) as s:
        c = s.execute(text(
            "select c.usuaria_id, c.producto, c.importe_cent, c.candidaturas, c.pagada_en, c.desistida_en, "
            "c.devuelto_cent, c.candidaturas - coalesce(q.candidaturas, c.candidaturas) as quitadas "
            "from compras c left join paquetes q on q.id = c.paquete_id "
            "where c.ref = :r and c.estado = 'desistida' and c.acuse_en is null"), {"r": ref}).first()
    if c is None:
        return
    destino = contacto.ver(engine, c.usuaria_id).correo
    if not destino:
        return
    with sesion_sistema(engine) as s:
        dias = valores(s)["pase_dias"]
    asunto, cuerpo = correo_cobro.acuse(c, dias, ajustes())
    with sesion_sistema(engine) as s:
        mia = s.execute(text("update compras set acuse_en = now() where ref = :r and acuse_en is null "
                             "returning 1"), {"r": ref}).first()
    if mia and not correo_usuaria.enviar_del_cobro(destino, asunto, cuerpo, ajustes()):
        with sesion_sistema(engine) as s:
            s.execute(text("update compras set acuse_en = null where ref = :r"), {"r": ref})


def reflejar_devolucion(engine: Engine, cargo: dict) -> None:
    """Una devolución de Stripe (RF-19.18, S18). Si la pidió Horma, solo se da por hecha; si la hizo ella en
    su panel, se acaba el pase o se quita lo que quede del paquete, sin otro correo."""
    with sesion_sistema(engine) as s:
        c = s.execute(text(_SELECT + "where c.stripe_pago = :p for update of c"),
                      {"p": cargo.get("payment_intent")}).first()
        if c is None:
            return
        if c.estado == "desistida":
            s.execute(text("update compras set devolucion = 'hecha' where id = :i and devolucion <> 'hecha'"),
                      {"i": c.id})
        elif c.estado == "pagada":
            _retirar(s, c, _usadas(s, c), int(cargo.get("amount_refunded") or c.importe_cent), "hecha",
                     acuse=False)


def disputa(engine: Engine, objeto: dict) -> None:
    """Una disputa solo crea una alerta, sin identificadores: se atiende en el panel de Stripe (S28)."""
    with sesion_sistema(engine) as s:
        producto = s.execute(text("select producto from compras where stripe_pago = :p"),
                             {"p": objeto.get("payment_intent")}).scalar_one_or_none()
        importe = (objeto.get("amount") or 0) / 100
        alertas.avisar_ingesta(s, "cobro_disputa", producto or "sin compra", importe, 0)


def reintentar_devoluciones(engine: Engine, stripe) -> None:
    """La periódica de RF-19.16: pide otra vez las devoluciones pendientes y, si a las 24 h siguen sin salir,
    deja una alerta (la ley da 14 días, art. 107)."""
    with sesion_sistema(engine) as s:
        refs = s.execute(text(
            "select ref from compras where estado = 'desistida' and devolucion = 'pendiente' "
            "order by desistida_en")).scalars().all()
    for ref in refs:
        devolver(engine, stripe, str(ref))
    with sesion_sistema(engine) as s:
        for producto, cent in s.execute(text(
                "select producto, devuelto_cent from compras where estado = 'desistida' "
                "and devolucion = 'pendiente' and desistida_en < now() - interval '24 hours'")).all():
            alertas.avisar_ingesta(s, "cobro_devolucion", producto, cent / 100, 24)


def caducar(engine: Engine) -> int:
    """Las pendientes cuya sesión de Stripe ya no se puede pagar (RF-19.8), por si no llega su aviso."""
    with sesion_sistema(engine) as s:
        return s.execute(text(
            "update compras set estado = 'caducada' where estado = 'pendiente' "
            "and creada_en < now() - make_interval(secs => :s)"), {"s": CADUCA_S}).rowcount


def _fernet() -> Fernet:
    maestra = ajustes().horma_clave_datos
    if not maestra:
        raise cifrado.SinClave("Falta HORMA_CLAVE_DATOS en .env")
    clave = hmac.new(maestra.encode(), b"fin-pase-baja", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(clave))


def dar_de_baja(engine: Engine, ficha: str) -> None:
    """«No quiero estos avisos» (RF-19.12), sin sesión: la firma del enlace dice de quién es. No caduca."""
    try:
        usuaria_id = int(_fernet().decrypt(ficha.encode()))
    except (InvalidToken, ValueError):
        raise FichaNoValida from None
    with sesion_de(engine, usuaria_id) as s:
        s.execute(text("update usuarias set avisos_fin_pase = false where id = :u"), {"u": usuaria_id})


def avisar_fin_de_pase(engine: Engine, ahora: datetime) -> None:
    """El aviso de RF-19.12, una vez por pase comprado y solo si no tiene otro detrás. Se marca antes de
    mandarlo, como la confirmación. No sale si ya no se puede comprar o si no hay dirección para la baja."""
    a = ajustes()
    web = a.horma_dominio or a.horma_dominio_correo
    if a.horma_cobro_modo.strip().lower() == "apagado" or not web:
        return
    with sesion_sistema(engine) as s:
        filas = s.execute(text(
            "select c.ref, c.usuaria_id, p.hasta from compras c join pases p on p.id = c.pase_id "
            "where c.estado = 'pagada' and c.aviso_fin_en is null "
            "and p.hasta > :a and p.hasta <= :a + make_interval(days => :d) "
            "and not exists (select 1 from pases o where o.usuaria_id = p.usuaria_id and o.hasta > p.hasta)"),
            {"a": ahora, "d": AVISO_DIAS}).all()
    for f in filas:
        with sesion_de(engine, f.usuaria_id) as s:
            quiere = s.execute(text(
                "select avisos_fin_pase and baja_pedida_en is null from usuarias where id = :u"),
                {"u": f.usuaria_id}).scalar_one()
        destino = contacto.ver(engine, f.usuaria_id).correo if quiere else None
        if not destino:
            continue
        ficha = _fernet().encrypt(str(f.usuaria_id).encode()).decode()
        asunto, cuerpo = correo_cobro.fin_de_pase(f.hasta, f"https://{web}", ficha, a)
        with sesion_sistema(engine) as s:
            mia = s.execute(text("update compras set aviso_fin_en = :a where ref = :r "
                                 "and aviso_fin_en is null returning 1"), {"a": ahora, "r": f.ref}).first()
        if mia and not correo_usuaria.enviar_del_cobro(destino, asunto, cuerpo, a):
            with sesion_sistema(engine) as s:
                s.execute(text("update compras set aviso_fin_en = null where ref = :r"), {"r": f.ref})
