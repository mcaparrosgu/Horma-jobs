"""015, T14 (RF-15.15, RT-22): toda tabla con datos de una usuaria está en el registro y tiene RLS."""
import pytest
from sqlalchemy import text

from horma.web.privacidad import registro

pytestmark = pytest.mark.bd


def test_el_registro_cubre_la_base_de_hoy(motor_migrador):
    with motor_migrador.connect() as c:
        assert registro.incumplimientos(c) == []
        assert {"candidaturas", "perfiles", "checkpoints", "consentimientos"} <= registro.NOMBRES


def test_una_tabla_con_usuaria_id_sin_registrar_hace_fallar_el_test(motor_migrador):
    with motor_migrador.begin() as c:
        c.execute(text("create table prueba_con_duena (id serial primary key, usuaria_id integer)"))
    try:
        with motor_migrador.connect() as c:
            assert registro.incumplimientos(c) == ["prueba_con_duena tiene dueña y no está en el registro"]
    finally:
        with motor_migrador.begin() as c:
            c.execute(text("drop table prueba_con_duena"))


def test_una_tabla_con_clave_hacia_una_con_dueña_sin_registrar_tambien_falla(motor_migrador):
    with motor_migrador.begin() as c:
        c.execute(text("create table prueba_cuelga (id serial primary key, "
                       "candidatura_id integer references candidaturas(id))"))
    try:
        with motor_migrador.connect() as c:
            assert registro.incumplimientos(c) == ["prueba_cuelga tiene dueña y no está en el registro"]
    finally:
        with motor_migrador.begin() as c:
            c.execute(text("drop table prueba_cuelga"))


def test_el_orden_de_borrado_pone_las_hojas_antes_que_su_raiz():
    orden = [t.nombre for t in registro.TABLAS]
    assert orden.index("candidatura_eventos") < orden.index("candidaturas") < orden.index("ofertas")
    assert orden.index("cv_base_versiones") < orden.index("cv_base")
    assert orden.index("checkpoints") < orden.index("candidaturas")
