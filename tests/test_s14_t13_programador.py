"""Spec 014 · T13 (RF-14.8): el programador crea las ejecuciones vencidas, y nunca dos a la vez con un host
compartido."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import threading
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import activar

from horma import ingesta
from horma.web.db import sesion_sistema
from horma.web.queue import programador
from horma.web.services import ingesta as servicio

pytestmark = pytest.mark.bd

AHORA = datetime.now(UTC)


def _ejecuciones(motor):
    with sesion_sistema(motor) as s:
        return [tuple(f) for f in s.execute(text(
            "select f.nombre, e.estado, e.limite from ejecuciones_ingesta e join fuentes f on "
            "f.id=e.fuente_id "
            "order by e.id")).all()]


def _terminar(motor, hace: timedelta, estado="hecha", embudo="{}"):
    with sesion_sistema(motor) as s:
        s.execute(text("update ejecuciones_ingesta set estado=:e, creada_en=:c, embudo=cast(:m as jsonb) "
                       "where estado in ('pendiente', 'en_curso')"),
                  {"e": estado, "c": AHORA - hace, "m": embudo})


@pytest.mark.usefixtures("bd_limpia")
def test_tras_tres_dias_dormido_crea_una_sola_por_fuente(motor_app):
    activar(motor_app)
    assert programador.comprobar(motor_app, AHORA) == 1
    _terminar(motor_app, timedelta(days=3))
    assert programador.comprobar(motor_app, AHORA) == 1
    assert programador.comprobar(motor_app, AHORA) == 0  # ya hay una pendiente
    assert _ejecuciones(motor_app) == [("arbeitnow", "hecha", None), ("arbeitnow", "pendiente", None)]


@pytest.mark.usefixtures("bd_limpia")
def test_respeta_el_intervalo_con_una_hora_de_margen(motor_app):
    activar(motor_app)  # sin `cada_horas`: 24 h
    programador.comprobar(motor_app, AHORA)
    _terminar(motor_app, timedelta(hours=22), "error")  # un error tampoco se repite cada cinco minutos
    assert programador.comprobar(motor_app, AHORA) == 0
    _terminar(motor_app, timedelta(0))
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ejecuciones_ingesta set creada_en=:c"), {"c": AHORA - timedelta(hours=23,
            minutes=5)})
    assert programador.comprobar(motor_app, AHORA) == 1


@pytest.mark.usefixtures("bd_limpia")
def test_una_pasada_cortada_por_tiempo_se_sigue_enseguida(motor_app):
    activar(motor_app)
    programador.comprobar(motor_app, AHORA)
    _terminar(motor_app, timedelta(minutes=25), embudo='{"cortada": true}')
    assert programador.comprobar(motor_app, AHORA) == 1


@pytest.mark.usefixtures("bd_limpia")
def test_sin_calificacion_o_inactiva_no_se_programa(motor_app):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true where nombre='arbeitnow'"))
    assert programador.comprobar(motor_app, AHORA) == 0


@pytest.mark.usefixtures("bd_limpia")
def test_dato_abierto_con_licencia_se_programa_sin_calificacion(motor_app):
    """D-104: la licencia abierta vale como calificación apta, también para el programador."""
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true, licencia_abierta=true where nombre='lanbide'"))
    assert programador.comprobar(motor_app, AHORA) == 1
    assert _ejecuciones(motor_app) == [("lanbide", "pendiente", None)]


@pytest.mark.usefixtures("bd_limpia")
def test_no_se_reclaman_a_la_vez_dos_fuentes_con_un_host_comun(motor_app):
    activar(motor_app)
    activar(motor_app, "jobicy")
    activar(motor_app, "himalayas")
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set hosts='{comun.es}' where nombre in ('arbeitnow', 'jobicy')"))
    assert programador.comprobar(motor_app, AHORA) == 3
    reclamadas = []
    while encargo := servicio.reclamar_ejecucion(motor_app):
        reclamadas.append(encargo["fuente"]["nombre"])
    assert sorted(reclamadas) == ["arbeitnow", "himalayas"]


def test_el_ingestor_lleva_hasta_cuatro_pasadas_a_la_vez(monkeypatch):
    soltar, en_marcha, maximo = threading.Event(), [], []

    class Api:
        pendientes = list(range(6))

        def reclamar(self):
            if self.pendientes:
                return {"ejecucion": {"id": self.pendientes.pop(0)}}
            raise KeyboardInterrupt

    def correr(api, encargo):
        en_marcha.append(encargo)
        maximo.append(len(en_marcha))
        soltar.wait(5)
        en_marcha.remove(encargo)

    monkeypatch.setattr(ingesta, "en_subproceso", correr)
    temporizador = threading.Timer(0.3, soltar.set)
    temporizador.start()
    with pytest.raises(KeyboardInterrupt):
        ingesta.escuchar(Api(), espera=0.05)
    assert max(maximo) == 4
