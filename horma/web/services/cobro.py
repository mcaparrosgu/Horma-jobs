"""Cobro (spec 019): los precios de Admin, lo que se ofrece comprar (RF-19.4) y lo que se devuelve al
desistir (RF-19.17). Los importes, siempre en céntimos y con IVA."""
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import presupuesto

PRECIOS = ("precio_pase_cent", "precio_paquete_cent")
_VALORES = (*PRECIOS, "pase_dias", "paquete_candidaturas")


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
