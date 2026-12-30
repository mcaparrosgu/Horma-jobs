"""Spec 019, T07 (RF-19.7, RF-19.26): la tabla `compras`, con dueña y RLS, los precios de fábrica y
`confirmar_compra`, que activa una sola vez."""
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from horma.web.db import sesion_de, sesion_sistema
from horma.web.privacidad import registro
from horma.web.repositories import ingesta as repo_ingesta

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]

INSERTAR = text("insert into compras (usuaria_id, producto, importe_cent, candidaturas, casillas, "
                "condiciones_version, stripe_sesion, estado) "
                "values (:u, :p, :i, :n, '{}', 'v', :s, :e) returning ref")


@pytest.fixture
def usuarias(bd_limpia, motor_migrador):
    with motor_migrador.begin() as c:
        return [c.execute(text("insert into usuarias (google_sub) values (:s) returning id"),
                          {"s": s}).scalar_one() for s in ("ana", "bea")]


def comprar(motor, usuaria_id, producto="pase", sesion="cs_1", estado="pendiente", importe=1299):
    with sesion_de(motor, usuaria_id) as s:
        datos = {"u": usuaria_id, "p": producto, "i": importe, "n": 20 if producto == "pase" else 5,
                 "s": sesion, "e": estado}
        return s.execute(INSERTAR, datos).scalar_one()


def confirmar(motor, ref, sesion="cs_1", importe=1299):
    with sesion_sistema(motor) as s:
        return s.execute(text("select confirmar_compra(:r, :s, 'pi_1', :i)"),
                         {"r": ref, "s": sesion, "i": importe}).scalar_one()


def filas(motor, sql):
    with motor.connect() as c:
        return c.execute(text(sql)).mappings().all()


def test_compras_esta_en_el_registro_antes_que_lo_que_apunta(motor_migrador):
    orden = [t.nombre for t in registro.TABLAS]
    assert orden.index("compras") < orden.index("pases") and orden.index("compras") < orden.index("paquetes")
    with motor_migrador.connect() as c:
        assert registro.incumplimientos(c) == []


def test_una_usuaria_no_ve_las_compras_de_otra(usuarias, motor_app):
    ana, bea = usuarias
    comprar(motor_app, ana)
    with sesion_de(motor_app, bea) as s:
        assert s.execute(text("select count(*) from compras")).scalar_one() == 0
    with sesion_de(motor_app, ana) as s:
        assert s.execute(text("select count(*) from compras")).scalar_one() == 1


def test_ella_no_puede_darse_una_compra_por_pagada_ni_confirmarla(usuarias, motor_app, motor_migrador):
    ana, _ = usuarias
    with pytest.raises(ProgrammingError):
        comprar(motor_app, ana, estado="pagada")
    ref = comprar(motor_app, ana)
    with sesion_de(motor_app, ana) as s:
        sql = text("select confirmar_compra(:r, 'cs_1', 'pi_1', 1299)")
        assert s.execute(sql, {"r": ref}).scalar_one() is None
        assert s.execute(text("update compras set estado = 'pagada'")).rowcount == 0
    assert filas(motor_migrador, "select id from pases") == []


@pytest.mark.parametrize("producto, estado", [("bono", "pendiente"), ("pase", "regalada")])
def test_el_producto_y_el_estado_estan_acotados(usuarias, motor_app, producto, estado):
    with pytest.raises(IntegrityError), sesion_sistema(motor_app) as s:
        s.execute(INSERTAR, {"u": usuarias[0], "p": producto, "i": 1, "n": 1, "s": "x", "e": estado})


def test_los_precios_de_fabrica_y_los_lee_cualquiera(bd_limpia, motor_app):
    with sesion_sistema(motor_app) as s:
        filas_ = dict(s.execute(text("select clave, valor::int from ajustes_sistema "
                                     "where clave like 'precio_%_cent'")).all())
    assert filas_ == {"precio_pase_cent": 1299, "precio_paquete_cent": 399}
    with sesion_sistema(motor_app) as s:   # van en Admin › Costes, no con los de la ingesta
        assert not [a for a in repo_ingesta.ajustes_sistema(s) if a["clave"].startswith("precio_")]


def test_confirmar_activa_el_pase_una_sola_vez_y_encadena_el_siguiente(usuarias, motor_app, motor_migrador):
    ana, _ = usuarias
    uno, dos = comprar(motor_app, ana), comprar(motor_app, ana, sesion="cs_2")
    assert confirmar(motor_app, uno) == "pagada"
    assert confirmar(motor_app, uno) == "ya"
    assert confirmar(motor_app, dos, sesion="cs_2") == "pagada"
    pases = filas(motor_migrador, "select id, desde, hasta, origen from pases order by desde")
    assert [p["origen"] for p in pases] == ["compra", "compra"]
    assert pases[1]["desde"] == pases[0]["hasta"]
    assert pases[0]["hasta"] - pases[0]["desde"] == timedelta(days=30)
    compra = filas(motor_migrador, "select estado, pase_id, stripe_pago, pagada_en from compras "
                                   "order by id")[0]
    assert (compra["estado"], compra["pase_id"], compra["stripe_pago"]) == ("pagada", pases[0]["id"], "pi_1")
    assert compra["pagada_en"] is not None


def test_confirmar_suma_el_paquete_tambien_si_la_compra_habia_caducado(usuarias, motor_app, motor_migrador):
    ana, _ = usuarias
    ref = comprar(motor_app, ana, producto="paquete", importe=399)
    with motor_migrador.begin() as c:
        c.execute(text("update compras set estado = 'caducada'"))
    assert confirmar(motor_app, ref, importe=399) == "pagada"   # Stripe ha cobrado: manda el pago
    assert [p["candidaturas"] for p in filas(motor_migrador, "select candidaturas from paquetes")] == [5]


@pytest.mark.parametrize("cambios", [{"importe": 399}, {"sesion": "cs_otra"}])
def test_con_otro_importe_u_otra_sesion_no_activa_nada(usuarias, motor_app, motor_migrador, cambios):
    ref = comprar(motor_app, usuarias[0])
    assert confirmar(motor_app, ref, **cambios) == "no_coincide"
    assert filas(motor_migrador, "select id from pases") == []
    assert filas(motor_migrador, "select estado from compras")[0]["estado"] == "pendiente"


def test_una_compra_que_no_existe_se_dice(usuarias, motor_app):
    assert confirmar(motor_app, "00000000-0000-0000-0000-000000000000") == "no_existe"
