# ruff: noqa: E501
"""Spec 014 · T46 (RF-14.29 y 14.30): el vigía saca candidatas de sus semillas y pide hasta 10 calificaciones al día,
con el tope de 0,30 USD. No activa nada. Sin red ni modelo: solo se crean las calificaciones y sus tareas."""
import json

import httpx
import pytest
from sqlalchemy import text

from horma.web.db import sesion_sistema
from horma.web.services import vigia as servicio

pytestmark = pytest.mark.bd


def _cliente():
    return httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(404)))


def _candidatas(n):
    return [{"url": f"https://empresa{i:02d}.example/empleo", "nombre": f"Empresa {i}", "semilla": "prueba"}
            for i in range(n)]


def _revisar(motor, candidatas, hoy="2026-12-01"):
    servicio.revisar(motor, _cliente(), dormir=lambda s: None, hoy=hoy, candidatas=candidatas)
    with sesion_sistema(motor) as s:
        return s.execute(text("select contenido from informes_vigia order by id desc limit 1")).scalar_one()


def _cuenta(motor, consulta):
    with sesion_sistema(motor) as s:
        return s.execute(text(consulta)).scalar_one()


@pytest.mark.usefixtures("bd_limpia")
def test_con_25_candidatas_califica_10_y_no_activa_nada(motor_app):
    antes = _cuenta(motor_app, "select count(*) from fuentes where activa")
    informe = _revisar(motor_app, _candidatas(25))
    assert informe["candidatas"] == {"nuevas": 25, "calificadas": 10, "pendientes": 15, "tope_alcanzado": False}
    assert _cuenta(motor_app, "select count(*) from calificaciones_fuente where dominio like 'empresa%'") == 10
    assert _cuenta(motor_app, "select count(*) from tareas where tipo = 'calificar_fuente'") == 10
    assert _cuenta(motor_app, "select count(*) from fuentes where activa") == antes


@pytest.mark.usefixtures("bd_limpia")
def test_al_llegar_al_tope_del_dia_para(motor_app):
    with sesion_sistema(motor_app) as s:  # una calificación de hoy que ya costó el tope entero (0,30 USD)
        s.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, coste_acumulado, estado, creada_en) "
                       "values (null, 'calificar_fuente', 0, 0.5, 0.30, 'hecha', '2026-12-01 12:00+01')"))
    informe = _revisar(motor_app, _candidatas(5))
    assert informe["candidatas"]["calificadas"] == 0 and informe["candidatas"]["tope_alcanzado"] is True
    assert _cuenta(motor_app, "select count(*) from calificaciones_fuente where dominio like 'empresa%'") == 0


@pytest.mark.usefixtures("bd_limpia")
def test_las_ya_calificadas_no_se_repiten_y_al_dia_siguiente_siguen_las_pendientes(motor_app):
    _revisar(motor_app, _candidatas(14))
    informe = _revisar(motor_app, _candidatas(14), hoy="2026-12-02")
    assert informe["candidatas"] == {"nuevas": 4, "calificadas": 4, "pendientes": 0, "tope_alcanzado": False}
    assert _cuenta(motor_app, "select count(distinct dominio) from calificaciones_fuente where dominio like 'empresa%'") == 14


@pytest.mark.usefixtures("bd_limpia")
def test_sin_candidatas_el_informe_no_cambia(motor_app):
    informe = _revisar(motor_app, None)
    assert "candidatas" not in informe


def test_las_semillas_del_repo_son_urls_validas():
    from horma.web.services.vigia_candidatas import cargar
    semillas = cargar()
    assert semillas and all(c["url"].startswith("https://") and c["semilla"] for c in semillas)
    json.dumps(semillas)


@pytest.mark.parametrize(("activa", "esperado"), [(False, None), (True, "lista")])
def test_el_worker_solo_pasa_candidatas_si_el_ajuste_esta_encendido(monkeypatch, activa, esperado):
    import contextlib

    from horma.web.queue import worker
    pedidas = []
    monkeypatch.setattr(worker.servicio_vigia, "revisar", lambda engine, **kw: pedidas.append(kw["candidatas"]))
    monkeypatch.setattr(worker, "periodica", lambda *_: contextlib.nullcontext(True))
    monkeypatch.setattr(worker, "ajustes", lambda: type("A", (), {"apify_token": "", "vigia_candidatas": activa})())
    monkeypatch.setattr(worker.vigia_candidatas, "cargar", lambda: "lista")
    worker.comprobar("vigia", None, None, 1000.0)
    assert pedidas == [esperado]


@pytest.mark.usefixtures("bd_limpia")
def test_el_resumen_del_panel_lleva_el_ultimo_informe_del_vigia(motor_app):
    from horma.web.services import ingesta as servicio_ingesta
    assert servicio_ingesta.resumen(motor_app)["vigia"] is None
    _revisar(motor_app, _candidatas(3))
    v = servicio_ingesta.resumen(motor_app)["vigia"]
    assert v["fecha"] == "2026-12-01" and v["contenido"]["candidatas"]["calificadas"] == 3
