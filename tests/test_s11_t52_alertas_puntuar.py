"""Spec 011, T52 (RF-11.36e, RF-17.11 a 17.12): las ofertas de alertas se puntúan dentro del tope de lo que
Horma puntúa sola y, en el gratuito, las que llegan después de su única pasada quedan «Sin puntuar»."""
# ruff: noqa: F811 - fixtures importadas
import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, gasto, matches, notas, ofertas, perfil_hecho, usuaria  # noqa: F401
from test_s17_t05_puntuar_sola import _puntuar, _sql

from horma.llm.simulado import ProveedorSimulado
from horma.tools.alertas.base import OfertaAlerta
from horma.web.queue import worker
from horma.web.services import alertas

pytestmark = pytest.mark.bd

ALERTA = OfertaAlerta("indeed", "Auxiliar administrativa", "Gestiones Ficticias", "Zaragoza",
                      id_externo="0123456789abcdef")


def _con_alerta(app, motor_app, motor_migrador, n=0):
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    ids = ofertas(motor_migrador, n) if n else []
    alertas.guardar(motor_app, u, [ALERTA])
    with motor_migrador.connect() as s:
        alerta = s.execute(text("select id from ofertas where alerta_portal is not null")).scalar_one()
    return c, h, u, ids, alerta


def test_al_abrir_se_puntua_con_el_tope_de_lo_que_hace_sola(app, motor_app, motor_migrador):
    c, h, _, _, alerta = _con_alerta(app, motor_app, motor_migrador)
    assert _puntuar(c, h)["tarea_id"]
    assert _sql(motor_migrador, "select sola, tope_coste::float from tareas") == [(True, 0.10)]
    assert worker.procesar_una(motor_app, ProveedorSimulado([matches([alerta])])) == "hecha"
    assert list(notas(motor_migrador)) == [alerta]


def test_con_el_tope_propio_agotado_queda_sin_puntuar(app, motor_app, motor_migrador):
    c, h, u, _, _ = _con_alerta(app, motor_app, motor_migrador)
    gasto(motor_migrador, u, 0.10)
    # De hoy y de hace más de 1 h, para que no la pare el «reciente» (misma sentencia que en la 017, T05).
    _sql(motor_migrador, "update tareas set sola = true, creada_en = now() - interval '2 hours' "
                         "where (creada_en at time zone 'Europe/Madrid')::date = "
                         "((now() - interval '2 hours') at time zone 'Europe/Madrid')::date")
    assert _puntuar(c, h) == {"tarea_id": None, "motivo": "tope_propio"}
    assert notas(motor_migrador) == {}


def test_en_el_gratuito_la_que_llega_despues_queda_sin_puntuar(app, motor_app, motor_migrador,
                                                               sin_pase_de_prueba):
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    ids = ofertas(motor_migrador, 12)
    assert _puntuar(c, h)["tarea_id"]
    assert worker.procesar_una(motor_app, ProveedorSimulado([matches(ids[::-1][:10])])) == "hecha"
    _sql(motor_migrador, "update tareas set creada_en = now() - interval '2 hours'")
    alertas.guardar(motor_app, u, [ALERTA])
    alerta = _sql(motor_migrador, "select id from ofertas where alerta_portal is not null")[0][0]
    assert _puntuar(c, h) == {"tarea_id": None, "motivo": "sin_plan"}
    assert c.post(f"/api/matches/{alerta}/puntuar", headers=h).status_code == 409
    assert alerta not in notas(motor_migrador)
    assert _sql(motor_migrador, "select count(*) from tareas") == [(1,)]
