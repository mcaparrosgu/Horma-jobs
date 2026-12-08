"""Spec 015, T08 y T09 (RF-15.23 y RF-15.24): los puntos de control solo se ven por el hilo de una candidatura
propia y `llm_llamadas` no se puede leer con la conexión de la app, solo agregar por funciones."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_f4_t05_migracion_checkpointer import _juguete, _usuarias_y_candidatura

from horma.web import checkpointer, db
from horma.web.repositories import costes

pytestmark = pytest.mark.bd
TABLAS_HILOS = ("checkpoints", "checkpoint_blobs", "checkpoint_writes")


def _cfg(hilo):
    return {"configurable": {"thread_id": hilo}}


def test_una_usuaria_no_lee_ni_toca_el_hilo_de_otra(motor_app, bd_limpia):
    a, b, cid = _usuarias_y_candidatura(motor_app)
    hilo = checkpointer.hilo_de(cid)
    with checkpointer.del_saver(motor_app, a) as de_a:
        _juguete(de_a).run({}, hilo=hilo)
    with checkpointer.del_saver(motor_app, b) as de_b:
        assert de_b.get_tuple(_cfg(hilo)) is None
        de_b.delete_thread(hilo)                       # no borra nada: no lo ve
        with pytest.raises(Exception):  # noqa: B017 - ni escribe en un hilo ajeno (la RLS lo rechaza)
            _juguete(de_b).run({}, hilo=hilo)
    with checkpointer.del_saver(motor_app, a) as de_a:
        assert de_a.get_tuple(_cfg(hilo)) is not None   # el suyo sigue intacto


def test_sin_usuaria_puesta_no_se_ve_ningun_hilo(motor_app, bd_limpia):
    a, _, cid = _usuarias_y_candidatura(motor_app)
    hilo = checkpointer.hilo_de(cid)
    with checkpointer.del_saver(motor_app, a) as de_a:
        _juguete(de_a).run({}, hilo=hilo)
    with db.sesion_sin_usuaria(motor_app) as s:
        for t in TABLAS_HILOS:
            assert s.execute(text(f"select count(*) from {t}")).scalar_one() == 0


def test_la_conexion_del_checkpointer_se_cierra_al_salir(motor_app):
    with checkpointer.del_saver(motor_app, 1) as saver:
        assert not saver.conn.closed
    assert saver.conn.closed


def test_la_app_no_puede_leer_llm_llamadas_pero_si_insertar(motor_app, bd_limpia):
    with db.sesion_sistema(motor_app) as s:
        s.execute(text("insert into llm_llamadas (agente, modelo, tokens_entrada, tokens_salida, coste, "
                       "latencia_ms, resultado) values ('x', 'm', 1, 1, 0.5, 10, 'ok')"))
    with pytest.raises(DBAPIError):
        with db.sesion_sistema(motor_app) as s:
            s.execute(text("select count(*) from llm_llamadas"))


def test_los_agregados_dan_las_cifras_y_ningun_identificador(motor_app, bd_limpia):
    with db.sesion_sistema(motor_app) as s:
        for coste, res in ((0.5, "ok"), (1.5, "ok"), (1.0, "error")):
            s.execute(text("insert into llm_llamadas (tarea_id, agente, modelo, tokens_entrada, "
                           "tokens_salida, coste, latencia_ms, resultado) "
                           "values (7, 'adaptador', 'mayor', 100, 50, :c, 200, :r)"),
                      {"c": coste, "r": res})
    with db.sesion_sistema(motor_app) as s:
        (dia,) = costes.por_dia(s)
        (agente,) = costes.por_agente(s)
        (modelo,) = costes.por_modelo(s)
        gasto = s.execute(text("select gasto_del_dia((now() at time zone 'Europe/Madrid')::date)")
                          ).scalar_one()
    assert dia["llamadas"] == 3 and dia["coste"] == pytest.approx(3.0) and dia["tokens_entrada"] == 300
    assert dia["latencia_media_ms"] == 200 and dia["tasa_errores"] == pytest.approx(1 / 3)
    assert agente["agente"] == "adaptador" and modelo["modelo"] == "mayor"
    assert float(gasto) == pytest.approx(3.0)
    for fila in (dia, agente, modelo):
        assert not {"id", "tarea_id", "usuaria_id"} & set(fila)
