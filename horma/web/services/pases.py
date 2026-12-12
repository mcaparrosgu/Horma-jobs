"""Pases de 30 días y códigos para activarlos (spec 017, RF-17.1b, 17.24b y 17.24c). El alta del pase, con su
encadenado, la hace `canjear_codigo` en la base, en una transacción."""
import secrets
from datetime import date

from sqlalchemy import Engine, text

from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import presupuesto

NO_VALE = "Este código no vale. Revisa que esté bien escrito."
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # sin 0/O ni 1/I: se copian a mano
LARGO = 10


class CodigoNoValido(Exception):
    """No existe, ha caducado, está desactivado, sin usos o ya lo canjeó: no se dice cuál (RF-17.24c)."""


def canjear(engine: Engine, usuaria_id: int, codigo: str) -> str:
    """Activa un pase y devuelve el mensaje para ella."""
    with sesion_de(engine, usuaria_id) as s:
        if s.execute(text("select cuenta_cerrada(:u)"), {"u": usuaria_id}).scalar_one():
            raise presupuesto.CuentaCerrada("Tu cuenta está cerrada.")
        hasta = s.execute(text(
            "select (canjear_codigo(:u, :c) at time zone 'Europe/Madrid')::date"),
            {"u": usuaria_id, "c": codigo.strip().upper()}).scalar_one()
        if hasta is None:
            raise CodigoNoValido(NO_VALE)
        n = s.execute(text("select candidaturas_periodo from planes where clave = 'pase'")).scalar_one()
    return f"Ya tienes tu pase: {n} candidaturas hasta el {presupuesto.fecha(hasta)}."


def crear(engine: Engine, usos_max: int, caduca_en: date | None) -> str:
    """Un código nuevo. Con fecha de caducidad, vale hasta el final de ese día en Madrid."""
    codigo = "".join(secrets.choice(LETRAS) for _ in range(LARGO))
    with sesion_sistema(engine) as s:
        s.execute(text(
            "insert into codigos_pase (codigo, usos_max, caduca_en) values (:c, :n, "
            "(cast(:d as date) + 1)::timestamp at time zone 'Europe/Madrid')"),
            {"c": codigo, "n": usos_max, "d": caduca_en})
    return codigo


def listar(engine: Engine) -> list[dict]:
    """Con sus usos, nunca quién lo canjeó (RF-15.24)."""
    with sesion_sistema(engine) as s:
        return [dict(f) for f in s.execute(text(
            "select codigo, usos, usos_max, "
            "(caduca_en at time zone 'Europe/Madrid')::date - 1 as caduca_en, activo, creado_en "
            "from codigos_pase order by creado_en desc, codigo")).mappings()]


def desactivar(engine: Engine, codigo: str) -> bool:
    with sesion_sistema(engine) as s:
        return s.execute(text("update codigos_pase set activo = false where codigo = :c returning 1"),
                         {"c": codigo}).first() is not None
