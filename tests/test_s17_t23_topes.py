"""017, T23 (RF-17.39, 17.40 y 17.42): los topes de un lote. Lo estimado cuenta como gastado en el día, el
periodo y lo que Horma hace sola hasta que el lote vuelve; entonces, lo real. El lote lleva solo las ofertas
que caben. Base real, proveedor y cliente de lotes simulados: sin red y sin gasto."""
# ruff: noqa: F811, E501 - fixtures importadas
import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, ofertas, perfil_hecho, usuaria  # noqa: F401

from horma.web.db import sesion_de, sesion_sistema
from horma.web.queue import worker
from horma.web.repositories import tareas as repo_tareas
from horma.web.services import presupuesto

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


class NoLlama:
    def generar(self, **kw):
        raise AssertionError("puntuar_lote no debe llamar al modelo en vivo")


class Lotes:
    def __init__(self):
        self.enviados: list[list[dict]] = []

    def enviar(self, peticiones):
        self.enviados.append(peticiones)
        return f"lote-{len(self.enviados)}"


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _gastos(motor_app, u):
    """(hoy, periodo, sola) como los ve la usuaria."""
    with sesion_de(motor_app, u) as s:
        p = presupuesto.periodo(s, u)
        return tuple(float(s.execute(text(q), {"u": u, "d": p.desde}).scalar_one()) for q in (
            "select gasto_hoy_usuaria(:u)", "select gasto_periodo_usuaria(:u, :d)",
            "select gasto_sola_hoy(:u)"))


def _tarea_en_lote(motor_migrador, u, estimado: float, coste: float = 0.0, sola: bool = True) -> int:
    return _sql(motor_migrador,
                "insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, tope_reintentos, sola, "
                "coste_acumulado, lote) values (:u, 'puntuar_lote', :u, 'en_lote', 1, 1, :s, :c, "
                "cast(:l as jsonb)) returning id",
                u=u, s=sola, c=coste, l=f'{{"id": "lote-1", "ofertas": [[1]], "estimado": {estimado}}}')[0][0]


@pytest.fixture
def con_perfil(app, motor_app, motor_migrador):
    entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    return u


def test_lo_estimado_cuenta_en_los_tres_topes_hasta_que_vuelve(motor_app, motor_migrador, con_perfil):
    u = con_perfil
    assert _gastos(motor_app, u) == (0.0, 0.0, 0.0)
    tarea = _tarea_en_lote(motor_migrador, u, estimado=0.04)
    assert _gastos(motor_app, u) == pytest.approx((0.04, 0.04, 0.04))
    # al volver cuenta lo real, no lo estimado
    _sql(motor_migrador, "update tareas set estado = 'hecha', coste_acumulado = 0.015 where id = :i", i=tarea)
    assert _gastos(motor_app, u) == pytest.approx((0.015, 0.015, 0.015))


def test_si_el_lote_no_vuelve_y_se_cancela_deja_de_contar(motor_app, motor_migrador, con_perfil):
    u = con_perfil
    tarea = _tarea_en_lote(motor_migrador, u, estimado=0.04)
    _sql(motor_migrador, "update tareas set estado = 'error', lote = null where id = :i", i=tarea)
    assert _gastos(motor_app, u) == (0.0, 0.0, 0.0)


def test_lo_estimado_de_un_lote_que_no_es_de_lo_que_hace_sola_no_cuenta_en_sola(
        motor_app, motor_migrador, con_perfil):
    u = con_perfil
    _tarea_en_lote(motor_migrador, u, estimado=0.04, sola=False)
    assert _gastos(motor_app, u) == pytest.approx((0.04, 0.04, 0.0))


def test_la_otra_usuaria_no_ve_ni_paga_el_lote(app, motor_app, motor_migrador, con_perfil):
    u = con_perfil
    entrar(app, "google-B")
    otra = usuaria(motor_migrador, "google-B")
    _tarea_en_lote(motor_migrador, u, estimado=0.04)
    assert _gastos(motor_app, otra) == (0.0, 0.0, 0.0)


def test_el_margen_descuenta_el_lote_y_sin_margen_para_lo_que_hace_sola_no_sale_otro(
        motor_app, motor_migrador, con_perfil):
    u = con_perfil
    _sql(motor_migrador, "insert into pases (usuaria_id, desde, hasta, origen) "
                         "values (:u, now() - interval '1 day', now() + interval '29 days', 'migracion')", u=u)
    with sesion_de(motor_app, u) as s:
        libre = presupuesto.margen(s, u, "puntuar_lote", sola=True)
    assert libre.motivo is None
    _tarea_en_lote(motor_migrador, u, estimado=float(libre.usd))   # el lote reserva todo lo de «sola»
    with sesion_de(motor_app, u) as s:
        assert presupuesto.margen(s, u, "puntuar_lote", sola=True).motivo == "sola"
        # lo demás (RF-17.42): el día y el periodo siguen con margen, descontado lo reservado
        resto = presupuesto.margen(s, u, "recomendar", sola=False)
    assert resto.motivo is None and resto.usd > 0


def test_ajustes_trae_los_dias_de_actividad_con_su_valor_de_fabrica(motor_migrador):
    valor, fabrica = _sql(motor_migrador, "select valor, fabrica from ajustes_sistema "
                                          "where clave = 'puntuar_dias_activa'")[0]
    assert float(valor) == 3 and float(fabrica) == 3


def test_la_app_puede_anotar_cuando_entra_la_usuaria(motor_app, motor_migrador, con_perfil):
    u = con_perfil
    with sesion_de(motor_app, u) as s:
        s.execute(text("update usuarias set ultima_entrada = now() where id = :u"), {"u": u})
    # y solo esa columna
    with pytest.raises(Exception, match="permission denied"), sesion_de(motor_app, u) as s:
        s.execute(text("update usuarias set creada_en = now() where id = :u"), {"u": u})


def test_el_lote_lleva_solo_las_ofertas_que_caben(motor_app, motor_migrador, con_perfil):
    u = con_perfil
    ofertas(motor_migrador, 40)
    # primero, cuánto cuesta el lote entero
    with sesion_sistema(motor_app) as s:
        repo_tareas.encolar(s, u, "puntuar_lote", u, 1.0, 1, sola=True)
    entero = Lotes()
    worker.procesar_una(motor_app, NoLlama(), cliente_lotes=entero)
    estimado_entero = _sql(motor_migrador, "select (lote ->> 'estimado')::float from tareas")[0][0]
    _sql(motor_migrador, "delete from tareas")
    # con un tope que no llega para todas, manda las más parecidas que caben y su estimado no pasa del tope
    tope = estimado_entero * 0.6
    with sesion_sistema(motor_app) as s:
        repo_tareas.encolar(s, u, "puntuar_lote", u, tope, 1, sola=True)
    parcial = Lotes()
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=parcial) == "en_lote"
    lote = _sql(motor_migrador, "select lote from tareas")[0][0]
    mandadas = sum(len(t) for t in lote["ofertas"])
    assert 0 < mandadas < 40 and lote["estimado"] <= tope + 1e-9
    # y con un tope que no llega ni para una, no manda nada y la tarea no se queda en lote
    _sql(motor_migrador, "delete from tareas")
    with sesion_sistema(motor_app) as s:
        repo_tareas.encolar(s, u, "puntuar_lote", u, 0.0001, 1, sola=True)
    vacio = Lotes()
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=vacio) != "en_lote"
    assert vacio.enviados == []
