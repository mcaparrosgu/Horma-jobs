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


# --- T10 (RF-15.25): la cookie no lleva el identificador de Google ---------------------------------------
def _cliente_admin(motor_app, monkeypatch, admins):
    from fastapi.testclient import TestClient
    from test_f1_t10_t15_api_ingesta import IdentidadFalsa

    from horma import config
    from horma.web.main import crear_app

    monkeypatch.setenv("HORMA_ADMINS", admins)
    config.ajustes.cache_clear()
    return TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), follow_redirects=False)


def test_la_cookie_no_lleva_sub_y_quitar_a_una_admin_le_cierra_el_panel(motor_app, bd_limpia, monkeypatch):
    import base64
    import json

    from horma import config

    try:
        with _cliente_admin(motor_app, monkeypatch, "google-admin") as c:
            assert c.get("/auth/google/callback?code=google-admin").status_code == 302
            sesion = json.loads(base64.b64decode(c.cookies["session"].split(".")[0] + "=="))
            assert "sub" not in sesion and "google-admin" not in c.cookies["session"]
            yo = c.get("/api/yo").json()
            assert yo["admin"] is True and "sub" not in yo
            assert c.get("/api/costes").status_code == 200
            monkeypatch.setenv("HORMA_ADMINS", "otra-admin")   # la quitan de la lista
            config.ajustes.cache_clear()
            assert c.get("/api/costes").status_code == 403    # en la siguiente petición, sin volver a entrar
            assert c.get("/api/yo").json()["admin"] is False
    finally:
        config.ajustes.cache_clear()


# --- T11 (RF-15.26): plazos y registros de accesos ------------------------------------------------------
def _sembrar_plazos(motor_migrador):
    with motor_migrador.begin() as c:
        u = c.execute(text("insert into usuarias (google_sub) values ('p') returning id")).scalar_one()
        for meses in (13, 11):
            c.execute(text("insert into llm_llamadas (agente, modelo, tokens_entrada, tokens_salida, coste, "
                           "latencia_ms, resultado, creada_en) values ('x', 'm', 1, 1, 0, 1, 'ok', "
                           "now() - make_interval(months => :m))"), {"m": meses})
        for estado, dias in (("hecha", 91), ("hecha", 89), ("error", 91), ("pendiente", 91),
                             ("en_curso", 91)):
            c.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, creada_en) "
                           "values (:u, 't', 1, :e, 1, now() - make_interval(days => :d))"),
                      {"u": u, "e": estado, "d": dias})
        for estado, dias in (("leida", 91), ("leida", 89), ("pendiente", 91)):
            c.execute(text("insert into importaciones (usuaria_id, url, estado, creada_en) "
                           "values (:u, 'u', :e, now() - make_interval(days => :d))"),
                      {"u": u, "e": estado, "d": dias})


def test_plazos_borran_lo_vencido_y_nunca_lo_pendiente(motor_app, motor_migrador, bd_limpia):
    from horma.web.queue import worker

    _sembrar_plazos(motor_migrador)
    assert worker.comprobar_plazos(motor_app, None, 0.0) == 0.0
    with motor_migrador.begin() as c:
        assert c.execute(text("select count(*) from llm_llamadas")).scalar_one() == 1   # la de 11 meses
        tareas = c.execute(text("select estado from tareas")).scalars()
        assert sorted(tareas) == ["en_curso", "hecha", "pendiente"]
        assert sorted(c.execute(text("select estado from importaciones")).scalars()) == ["leida", "pendiente"]
    assert worker.comprobar_plazos(motor_app, 0.0, 100.0) == 0.0   # no vuelve a correr hasta pasado un día


def test_el_compose_de_produccion_y_caddy_no_guardan_mas_de_lo_debido():
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent
    assert "--no-access-log" in (raiz / "docker-compose.prod.yml").read_text(encoding="utf-8")
    caddy = (raiz / "Caddyfile").read_text(encoding="utf-8")
    assert "roll_keep_for 720h" in caddy and "output file" in caddy
