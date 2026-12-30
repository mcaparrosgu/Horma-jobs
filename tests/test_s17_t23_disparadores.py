"""017, T23 (RF-17.39, 17.39b y 17.42): los dos disparadores de los lotes de las usuarias, las ofertas del día y
abrir Ofertas. Base real, proveedor y cliente de lotes simulados: sin red y sin gasto."""
# ruff: noqa: F811, E501 - fixtures importadas
import json

import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, matches, ofertas, perfil_hecho, usuaria  # noqa: F401

from horma import config
from horma.llm.proveedor import Respuesta
from horma.web.db import sesion_de
from horma.web.queue import worker
from horma.web.services import lotes_usuarias, presupuesto, recomendaciones

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


class Vivo:
    """El proveedor en vivo: puntúa lo que le piden y cuenta las ofertas de cada llamada."""

    def __init__(self):
        self.llamadas: list[int] = []

    def generar(self, **kw):
        ids = [o["oferta_id"] for o in json.loads(kw["usuario"])["ofertas"]]
        self.llamadas.append(len(ids))
        return Respuesta(json.dumps(matches(ids)), 1000, 400, factor=0.5)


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


def _tareas(motor, tipo):
    return _sql(motor, "select estado, sola, limite from tareas where tipo = :t order by id", t=tipo)


def _lotes_usuarias(monkeypatch, encendido: bool):
    monkeypatch.setenv("LOTES_USUARIAS", "true" if encendido else "false")
    monkeypatch.setenv("HORMA_INGESTA_LOTES", "false")
    config.ajustes.cache_clear()


@pytest.fixture
def lotes_encendidos(monkeypatch):
    _lotes_usuarias(monkeypatch, True)


@pytest.fixture
def con_pase(app, motor_app, motor_migrador, lotes_encendidos):
    """Una usuaria con pase, perfil y 40 ofertas del catálogo ya analizadas, sin nota."""
    entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    _sql(motor_migrador, "insert into pases (usuaria_id, desde, hasta, origen) "
                         "values (:u, now() - interval '1 day', now() + interval '29 days', 'migracion')", u=u)
    ids = ofertas(motor_migrador, 40)
    _sql(motor_migrador, "update ofertas set analisis = 'hecho', procesada_en = now()")
    return u, ids


# ── ofertas del día ──────────────────────────────────────────────────────────────────────────────────

def test_con_las_del_dia_llegadas_encola_un_lote_sola_para_quien_tiene_pase_y_ha_entrado(motor_app, motor_migrador, con_pase):
    assert lotes_usuarias.encolar_del_dia(motor_app) == 1
    assert _tareas(motor_migrador, "puntuar_lote") == [("pendiente", True, None)]
    # el worker la arma y la manda: las 40 van en un lote
    cliente = Lotes()
    assert worker.procesar_una(motor_app, Vivo(), cliente_lotes=cliente) == "en_lote"
    assert len(cliente.enviados) == 1


def test_no_se_encola_otro_con_uno_en_marcha_ni_sin_ofertas_nuevas_tras_la_ultima_vez(motor_app, motor_migrador, con_pase):
    lotes_usuarias.encolar_del_dia(motor_app)
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0   # ya hay uno pendiente
    worker.procesar_una(motor_app, Vivo(), cliente_lotes=Lotes())
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0   # y otro esperando su vuelta
    _sql(motor_migrador, "update tareas set estado = 'hecha', lote = null")
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0   # ninguna oferta analizada después de la última
    _sql(motor_migrador, "update ofertas set procesada_en = now() + interval '1 minute' where id = (select min(id) from ofertas)")
    assert lotes_usuarias.encolar_del_dia(motor_app) == 1


def test_una_tarea_que_acabo_en_error_no_cuenta_como_la_ultima_vez(motor_app, motor_migrador, con_pase):
    lotes_usuarias.encolar_del_dia(motor_app)
    _sql(motor_migrador, "update tareas set estado = 'error'")
    assert lotes_usuarias.encolar_del_dia(motor_app) == 1


@pytest.mark.parametrize("pendiente", [
    "insert into ejecuciones_ingesta (fuente_id, estado) select min(id), 'pendiente' from fuentes",
    "insert into ejecuciones_ingesta (fuente_id, estado) select min(id), 'en_curso' from fuentes",
    "update ofertas set analisis = 'pendiente' where id = (select min(id) from ofertas)",
    "update ofertas set analisis = 'en_lote' where id = (select min(id) from ofertas)",
])
def test_sin_haber_llegado_todas_las_del_dia_no_se_encola(motor_app, motor_migrador, con_pase, pendiente):
    _sql(motor_migrador, "insert into fuentes (nombre, web, url, mapeo) values ('f', 'https://f.es', 'https://f.es/a', '{}') on conflict do nothing")
    _sql(motor_migrador, pendiente)
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0


@pytest.mark.parametrize("cambio", [
    "delete from pases",   # sin pase
    "update usuarias set ultima_entrada = now() - interval '4 days'",   # lleva más de 3 días sin entrar
    "update usuarias set baja_pedida_en = now()",   # con la baja pedida
    "delete from perfiles",   # sin perfil
    "update ajustes_sistema set valor = 0 where clave = 'puntuar_dias_activa'",   # 0: solo al abrir Ofertas
])
def test_no_se_encola_a_quien_no_cumple(motor_app, motor_migrador, con_pase, cambio):
    _sql(motor_migrador, cambio)
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0
    assert _tareas(motor_migrador, "puntuar_lote") == []


def test_sin_margen_en_lo_que_hace_sola_no_se_encola_y_no_falla(motor_app, motor_migrador, con_pase):
    u, _ = con_pase
    _sql(motor_migrador, "insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, tope_reintentos, sola, coste_acumulado) "
                         "values (:u, 'recomendar', 1, 'hecha', 1, 1, true, 50)", u=u)
    _sql(motor_migrador, "update ofertas set procesada_en = now() + interval '1 minute'")
    assert lotes_usuarias.encolar_del_dia(motor_app) == 0


def test_el_worker_solo_lo_hace_con_los_lotes_de_usuarias_encendidos(motor_app, motor_migrador, con_pase, monkeypatch):
    monkeypatch.setattr(worker.lotes, "cliente_por_defecto", lambda: Lotes())
    _lotes_usuarias(monkeypatch, False)
    worker._lotes(motor_app, None)
    assert _tareas(motor_migrador, "puntuar_lote") == []
    _lotes_usuarias(monkeypatch, True)
    worker._lotes(motor_app, None)
    assert len(_tareas(motor_migrador, "puntuar_lote")) == 1


# ── abrir Ofertas ────────────────────────────────────────────────────────────────────────────────────

def test_al_abrir_anota_la_entrada_puntua_10_en_vivo_sin_ser_sola_y_manda_el_resto_por_lote(motor_app, motor_migrador, con_pase):
    u, _ = con_pase
    _sql(motor_migrador, "update usuarias set ultima_entrada = now() - interval '9 days'")
    r = recomendaciones.recomendar(motor_app, u, "abrir")
    assert r["tarea_id"]
    assert _sql(motor_migrador, "select ultima_entrada > now() - interval '1 minute' from usuarias")[0][0]
    assert _tareas(motor_migrador, "recomendar") == [("pendiente", False, 10)]
    assert _tareas(motor_migrador, "puntuar_lote") == [("pendiente", True, None)]
    vivo, cliente = Vivo(), Lotes()
    assert worker.procesar_una(motor_app, vivo, cliente_lotes=cliente) == "hecha"
    assert vivo.llamadas == [10] and _sql(motor_migrador, "select count(*) from matches")[0][0] == 10
    assert worker.procesar_una(motor_app, vivo, cliente_lotes=cliente) == "en_lote"
    enviadas = sum(len(json.loads(p["usuario"])["ofertas"]) for p in cliente.enviados[0])
    assert enviadas == 30   # el lote ya no ve las 10 en vivo


def test_con_el_lote_sin_volver_puntua_10_en_vivo_una_sola_vez_por_lote(motor_app, motor_migrador, con_pase):
    u, _ = con_pase
    lotes_usuarias.encolar_del_dia(motor_app)
    worker.procesar_una(motor_app, Vivo(), cliente_lotes=Lotes())   # el lote sale: 40 en lote
    assert recomendaciones.recomendar(motor_app, u, "abrir")["tarea_id"]
    assert _tareas(motor_migrador, "recomendar") == [("pendiente", False, 10)]
    assert _tareas(motor_migrador, "puntuar_lote") == [("en_lote", True, None)]   # sin otro lote
    assert _sql(motor_migrador, "select lote ->> 'vivo' from tareas where tipo = 'puntuar_lote'") == [("true",)]
    _sql(motor_migrador, "update tareas set estado = 'hecha', creada_en = now() - interval '2 hours' "
                         "where tipo = 'recomendar'")
    r = recomendaciones.recomendar(motor_app, u, "abrir")   # otra vez, mismo lote
    assert r["tarea_id"] is None and r["motivo"] == "en_lote"


def test_si_el_lote_reserva_todo_lo_de_sola_las_10_en_vivo_siguen_saliendo(motor_app, motor_migrador, con_pase):
    u, _ = con_pase
    with sesion_de(motor_app, u) as s:
        libre = presupuesto.margen(s, u, "puntuar_lote", sola=True).usd
    _sql(motor_migrador, "insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, tope_reintentos, sola, lote) "
                         "values (:u, 'puntuar_lote', :u, 'en_lote', 1, 1, true, cast(:l as jsonb))",
         u=u, l=json.dumps({"id": "lote-1", "ofertas": [[1]], "estimado": float(libre)}))
    with sesion_de(motor_app, u) as s:
        assert presupuesto.margen(s, u, "puntuar_lote", sola=True).motivo == "sola"
    assert recomendaciones.recomendar(motor_app, u, "abrir")["tarea_id"]   # solo cuentan en el día y el periodo
    assert _tareas(motor_migrador, "recomendar") == [("pendiente", False, 10)]
    assert len(_tareas(motor_migrador, "puntuar_lote")) == 1   # y no sale otro lote


def test_con_los_lotes_apagados_o_sin_pase_abrir_sigue_como_antes(app, motor_app, motor_migrador, con_pase, monkeypatch):
    u, _ = con_pase
    _lotes_usuarias(monkeypatch, False)
    assert recomendaciones.recomendar(motor_app, u, "abrir")["tarea_id"]
    assert _tareas(motor_migrador, "recomendar") == [("pendiente", True, None)]
    assert _tareas(motor_migrador, "puntuar_lote") == []
