"""Spec 017, bloque X, T21 (RF-17.48), con Postgres (en la CI): el registro llega a la base."""
import pytest
from sqlalchemy import text

from horma.llm.metricas import Llamada
from horma.llm.proveedor import Respuesta
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_de
from horma.web.queue import lotes, worker
from horma.web.repositories import tareas as repo_tareas
from tests.test_f8_e_puntuar import app, entrar, matches, ofertas, perfil_hecho, usuaria  # noqa: F401,F811
from tests.test_s14_t23_lotes import Lotes, catalogo  # noqa: F401,F811


def _llamada(**kw):
    return Llamada(agente="matcher", modelo="m", tokens_entrada=100, tokens_salida=1500, coste=0.01,
                   latencia_ms=5, resultado="ok", **kw)


def _tarea(motor_migrador, u):
    with motor_migrador.begin() as c:
        return c.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, estado) "
                              "values (:u, 'recomendar', 1, 1, 'en_curso') returning id"),
                     {"u": u}).scalar_one()


@pytest.mark.bd
def test_las_llamadas_guardan_pensamiento_y_ofertas_o_nulo(app, motor_app, motor_migrador):  # noqa: F811
    entrar(app)
    u = usuaria(motor_migrador)
    t = _tarea(motor_migrador, u)
    with sesion_de(motor_app, u) as s:
        repo_tareas.registrar_llamadas(s, t, [_llamada(tokens_pensamiento=700, ofertas=10), _llamada()])
    with motor_migrador.connect() as con:
        filas = con.execute(text("select tokens_salida, tokens_pensamiento, ofertas from llm_llamadas "
                               "where tarea_id = :t order by id"), {"t": t}).all()
    assert [tuple(f) for f in filas] == [(1500, 700, 10), (1500, None, None)]


@pytest.mark.bd
def test_primeras_notas_es_la_de_la_primera_tanda_y_no_cambia_con_la_segunda(  # noqa: F811
        app, motor_app, motor_migrador):  # noqa: F811
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    ids = ofertas(motor_migrador, 45)[::-1]
    c.post("/api/recomendar", headers=h, json={"motivo": "buscar"}).json()["tarea_id"]
    visto = []
    original = worker.repo_tareas.avanzar

    def espia(s, tarea_id, p):
        original(s, tarea_id, p)
        visto.append(s.execute(text("select primeras_notas_en from tareas where id=:i"),
                               {"i": tarea_id}).scalar_one())

    worker.repo_tareas.avanzar = espia
    try:
        prov = ProveedorSimulado([matches(ids[:10]), matches(ids[10:40]), matches(ids[40:])])
        assert worker.procesar_una(motor_app, prov) == "hecha"
    finally:
        worker.repo_tareas.avanzar = original
    assert len(visto) == 3 and visto[0] is not None and len(set(visto)) == 1


@pytest.mark.bd
def test_una_tarea_sin_notas_deja_primeras_notas_nula(app, motor_app, motor_migrador):  # noqa: F811
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    ofertas(motor_migrador, 3)
    t = c.post("/api/recomendar", headers=h, json={"motivo": "buscar"}).json()["tarea_id"]
    assert worker.procesar_una(motor_app, ProveedorSimulado([])) is not None  # sin respuestas: sin notas
    with motor_migrador.connect() as c2:
        pendiente = c2.execute(text("select primeras_notas_en from tareas where id=:i"),
                               {"i": t}).scalar_one()
    assert pendiente is None


class _LotesConPensamiento(Lotes):
    def recoger(self, lote_id):
        return {i: Respuesta(r.texto, r.tokens_entrada, r.tokens_salida, tokens_pensamiento=150)
                for i, r in super().recoger(lote_id).items()}


@pytest.mark.bd
@pytest.mark.lotes
def test_en_un_lote_del_catalogo_tambien_se_guarda_el_pensamiento(  # noqa: F811
        motor_app, motor_migrador, catalogo):  # noqa: F811
    api = _LotesConPensamiento()
    lotes.avanzar(motor_app, api)
    lotes.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    with motor_migrador.connect() as con:
        filas = con.execute(text("select tokens_pensamiento, ofertas from llm_llamadas")).all()
    assert [tuple(f) for f in filas] == [(150, None)] * 3
