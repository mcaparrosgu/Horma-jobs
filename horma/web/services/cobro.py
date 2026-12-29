"""Cobro (spec 019): los precios de Admin, lo que se ofrece comprar (RF-19.4) y lo que se devuelve al
desistir (RF-19.17). Los importes, siempre en céntimos y con IVA."""
import json

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.web.cobro_stripe import StripeNoDisponible
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import presupuesto

PRECIOS = ("precio_pase_cent", "precio_paquete_cent")
_VALORES = (*PRECIOS, "pase_dias", "paquete_candidaturas")
# Las dos casillas de antes de pagar (RF-19.5, D-341). Cambiar un texto pide cambiar la versión: cada compra
# guarda lo que ella marcó.
CASILLAS_VERSION = "2026-12-29"
CASILLAS = ("Quiero empezar a usarlo ahora, sin esperar 14 días.",
            "Sé que, si desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un "
            "paquete gastado entero.")
NO_DISPONIBLE = "El pago no está disponible ahora. No se ha cobrado nada. Prueba dentro de un rato."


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
            'puedes desistir antes en "Tus compras".')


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
