"""017, T05 (RF-17.11 a 17.13): lo que Horma puntúa sola, con pase y en el gratuito. Base real y proveedor
simulado."""
from dataclasses import replace

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, gasto, matches, notas, ofertas, perfil_hecho, usuaria  # noqa: F401

from horma.llm.simulado import ProveedorSimulado
from horma.web.queue import worker

pytestmark = pytest.mark.bd


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _lista(app, motor_app, motor_migrador, n=12):
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    return c, h, u, ofertas(motor_migrador, n)


def _puntuar(c, h, motivo="abrir"):
    return c.post("/api/recomendar", headers=h, json={"motivo": motivo}).json()


def test_con_pase_solo_lo_que_se_puntua_al_abrir_es_lo_que_hace_sola(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _puntuar(c, h)
    _sql(motor_migrador, "update tareas set estado = 'hecha'")
    _puntuar(c, h, "buscar")  # guardar «Qué buscas»
    assert _sql(motor_migrador, "select sola, tope_coste::float from tareas order by id") == [
        (True, 0.10), (False, 1.0)]


def test_con_el_tope_propio_agotado_abrir_no_lanza_y_lo_que_ella_pide_sigue(app, motor_app, motor_migrador):
    c, h, u, ids = _lista(app, motor_app, motor_migrador)
    gasto(motor_migrador, u, 0.10)
    _sql(motor_migrador, "update tareas set sola = true, creada_en = now() - interval '2 hours' "
                         "where (creada_en at time zone 'Europe/Madrid')::date = "
                         "((now() - interval '2 hours') at time zone 'Europe/Madrid')::date")
    assert _puntuar(c, h) == {"tarea_id": None, "motivo": "tope_propio"}
    assert _puntuar(c, h, "buscar")["tarea_id"]
    assert c.post(f"/api/matches/{ids[0]}/puntuar", headers=h).status_code == 202


def test_pasar_del_tope_propio_a_media_tanda_no_deja_error(app, motor_app, motor_migrador):
    c, h, u, ids = _lista(app, motor_app, motor_migrador, 95)
    _sql(motor_migrador, "update planes set puntuar_dia_usd = 0.011 where clave = 'pase'")
    _puntuar(c, h)
    caro = _Caro([matches(ids[::-1][:30]), matches(ids[::-1][30:60])])
    r = worker.procesar_una(motor_app, caro)
    assert r == "hecha", _sql(motor_migrador, "select motivo_error, coste_acumulado, tope_coste, sola from tareas")
    assert len(notas(motor_migrador)) == 30  # la tanda que cruzó el tope se queda; no hay más


class _Caro(ProveedorSimulado):
    def generar(self, **kw):
        return replace(super().generar(**kw), tokens_salida=20_000)


def test_el_gratuito_puntua_sus_10_una_sola_vez(app, motor_app, motor_migrador, sin_pase_de_prueba):
    c, h, u, ids = _lista(app, motor_app, motor_migrador)
    tarea = _puntuar(c, h)["tarea_id"]
    assert tarea and worker.procesar_una(motor_app, ProveedorSimulado([matches(ids[::-1][:10])])) == "hecha"
    assert len(notas(motor_migrador)) == 10
    _sql(motor_migrador, "update tareas set creada_en = now() - interval '2 hours'")
    assert _puntuar(c, h) == {"tarea_id": None, "motivo": "sin_plan"}
    assert _puntuar(c, h, "buscar") == {"tarea_id": None, "motivo": "sin_plan"}


def test_si_la_puntuacion_del_gratuito_falla_sin_guardar_nada_se_vuelve_a_intentar(
        app, motor_app, motor_migrador, sin_pase_de_prueba):
    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    _puntuar(c, h)
    _sql(motor_migrador, "update tareas set tope_reintentos = 1")
    assert worker.procesar_una(motor_app, ProveedorSimulado([RuntimeError("caído")])) == "error"
    assert _sql(motor_migrador, "select puntuadas_gratis_en from usuarias") == [(None,)]


def test_puntuar_ahora_en_el_gratuito_pide_saldo_de_paquete(app, motor_app, motor_migrador, sin_pase_de_prueba):
    c, h, u, ids = _lista(app, motor_app, motor_migrador)
    r = c.post(f"/api/matches/{ids[0]}/puntuar", headers=h)
    assert r.status_code == 409
    assert r.json()["detail"] == "Con un paquete o un pase puntuamos también esta oferta."
    _sql(motor_migrador, "insert into paquetes (usuaria_id, candidaturas, origen) values (:u, 5, 'compra')", u=u)
    assert c.post(f"/api/matches/{ids[0]}/puntuar", headers=h).status_code == 202


def test_en_el_gratuito_sin_paquete_sus_ofertas_propias_no_se_puntuan(app, motor_app, motor_migrador,
                                                                      sin_pase_de_prueba):
    from horma.web.db import sesion_sistema

    c, h, u, _ = _lista(app, motor_app, motor_migrador)
    with sesion_sistema(motor_app) as s:
        worker._encolar_puntuar_propias(s, u)
    assert _sql(motor_migrador, "select count(*) from tareas where tipo = 'puntuar_propias'") == [(0,)]
