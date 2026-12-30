"""Spec 019, T16 (RF-19.26): borrar la cuenta y descargar los datos cuando hay compras."""
import io
import json
import zipfile
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma.web.db import sesion_sistema
from horma.web.main import crear_app
from horma.web.services import cuenta, presupuesto

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
AVISO = 'Si compraste hace menos de 14 días, puedes desistir antes en «Tus compras».'

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def comprar(motor, usuaria_id, producto):
    """Una compra pagada, como la deja el aviso de Stripe."""
    with sesion_sistema(motor) as s:
        ref = s.execute(text(
            "insert into compras (usuaria_id, producto, importe_cent, candidaturas, casillas, "
            "condiciones_version) values (:u, :p, 399, :n, '{}', 'v') returning ref"),
            {"u": usuaria_id, "p": producto, "n": 20 if producto == "pase" else 5}).scalar_one()
        s.execute(text("select confirmar_compra(:r, :s, :s, 399)"), {"r": ref, "s": str(ref)})


def pierdes(cliente):
    return cliente.get("/api/cuenta/baja").json()["pierdes"]


def test_la_confirmacion_dice_lo_que_se_pierde(app, motor_app, motor_migrador):
    c, _, u = entrar(app, "ana")
    assert pierdes(c) is None
    comprar(motor_app, u, "paquete")
    assert pierdes(c) == f"Si borras tu cuenta, pierdes las 5 candidaturas que te quedan del paquete. {AVISO}"
    comprar(motor_app, u, "pase")
    with motor_migrador.connect() as m:
        sql = "select (max(hasta) at time zone 'Europe/Madrid')::date from pases"
        hasta = m.execute(text(sql)).scalar_one()
    dia = presupuesto.fecha(hasta)
    assert pierdes(c) == (f"Si borras tu cuenta, pierdes tu pase, activo hasta el {dia}, "
                          f"y las 5 candidaturas que te quedan del paquete. {AVISO}")
    with motor_migrador.begin() as m:
        m.execute(text("delete from paquetes"))
    assert pierdes(c) == f"Si borras tu cuenta, pierdes tu pase, activo hasta el {dia}. {AVISO}"
    with motor_migrador.begin() as m:
        m.execute(text("insert into paquetes (usuaria_id, candidaturas, origen) "
                       "values (:u, 1, 'compra')"), {"u": u})
    assert pierdes(c) == (f"Si borras tu cuenta, pierdes tu pase, activo hasta el {dia}, "
                          f"y la candidatura que te queda del paquete. {AVISO}")
    with motor_migrador.begin() as m:
        m.execute(text("delete from pases"))
    assert pierdes(c) == f"Si borras tu cuenta, pierdes la candidatura que te queda del paquete. {AVISO}"


def test_un_pase_de_codigo_no_cuenta_como_perdida(app, motor_migrador):
    c, _, u = entrar(app, "ana")
    with motor_migrador.begin() as m:
        m.execute(text("insert into pases (usuaria_id, desde, hasta, origen) "
                       "values (:u, now(), now() + interval '30 days', 'codigo')"), {"u": u})
    assert pierdes(c) is None


def test_descargar_lleva_sus_compras_y_borrar_las_quita(app, motor_app, motor_migrador):
    _, _, ana = entrar(app, "ana")
    _, _, bea = entrar(app, "bea")
    comprar(motor_app, ana, "pase")
    comprar(motor_app, bea, "paquete")
    with zipfile.ZipFile(io.BytesIO(cuenta.descargar(motor_app, ana))) as z:
        compras = json.loads(z.read("datos/compras.json"))
        datos = json.loads(z.read("cuenta.json"))
    assert [(f["producto"], f["usuaria_id"]) for f in compras] == [("pase", ana)]
    assert datos["avisos_fin_pase"] is True
    cuenta.borrar(motor_app, ana)
    with motor_migrador.connect() as m:
        assert m.execute(text("select usuaria_id from compras")).scalars().all() == [bea]


def test_la_pantalla_de_cuenta_lo_ensena_al_pedir_borrar():
    assert 'id="pierdes"' in (ESTATICOS / "configuracion.html").read_text(encoding="utf-8")
    js = (ESTATICOS / "configuracion.js").read_text(encoding="utf-8")
    assert '$("pierdes")' in js and '"/api/cuenta/baja"' in js
