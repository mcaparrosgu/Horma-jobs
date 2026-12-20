"""Spec 016, T11 (RF-16.5, RF-16.10, RF-16.28): la tarea `preparar_entrevista`, «Empezar» sin duplicar y el
estilo al terminar la inicial."""
# ruff: noqa: F811
import json

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import (  # noqa: F401
    _perfil_hecho,
    _propietario,
    _tareas,
    admin,
    app,
    archivos,
    entrar,
)

from horma.llm.simulado import ProveedorSimulado
from horma.tools import preguntas_entrevista as pe
from horma.web.db import sesion_de
from horma.web.queue import worker

pytestmark = pytest.mark.bd
NORMALES = [p["n"] for p in pe.candidatas(set(), False) if not {"dilema", "incómoda"} & set(p["tipos"])]


def _salida(numeros):
    return {"preguntas": [{"n": n, "texto": next(p["texto"] for p in pe.candidatas(set(), True)
                                                 if p["n"] == n), "experiencia": None} for n in numeros],
            "instrucciones_embebidas": []}


def _preparar(app, motor_app, sub="ana"):
    c, h, u = entrar(app, sub)
    _perfil_hecho(motor_app, u)
    return c, h, u


def _entrevista(motor_app, numeros=None):
    prov = ProveedorSimulado([_salida(numeros or [*NORMALES[:14]])])
    assert worker.procesar_una(motor_app, prov) == "hecha"
    return prov


def _dar_por_terminada(motor):
    """La entrevista se cierra sola al responder la última (RF-16.28); aquí, para partir de una hecha."""
    with admin() as s:
        s.execute(text("update entrevistas set terminada_en = now()"))
        s.commit()


def _responder_todo(c, h):
    r = None
    for p in c.get("/api/entrevista").json()["entrevista"]["preguntas"]["preguntas"]:
        datos = {"origen": "entrevista", "clave": p["clave"], "catalogo": p["n"], "pregunta": p["texto"],
                 "respuesta": "Lo hacía con cuidado y cada día."}
        r = c.post("/api/entrevista/respuestas", json=datos, headers=h)
        assert r.status_code == 201
    return r.json()


def test_sin_perfil_no_se_puede_empezar(app):
    c, h, _ = entrar(app, "ana")
    assert c.post("/api/entrevista", headers=h).status_code == 409


def test_empezar_encola_una_tarea_y_no_dos(app, motor_app):
    c, h, _ = _preparar(app, motor_app)
    r = c.post("/api/entrevista", headers=h)
    assert r.status_code == 202 and r.json()["tarea_id"]
    assert c.post("/api/entrevista", headers=h).status_code == 409
    assert len(_tareas(motor_app, "preparar_entrevista")) == 1


def test_el_worker_deja_la_entrevista_y_no_se_puede_empezar_otra_abierta(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    c.post("/api/entrevista", headers=h)
    prov = _entrevista(motor_app)
    assert len(prov.llamadas) == 1
    with admin() as s:
        fila = s.execute(text(
            "select tipo, catalogo_version, preguntas, terminada_en from entrevistas")).one()
    assert fila.tipo == "inicial" and fila.terminada_en is None and fila.catalogo_version == 1
    preguntas = fila.preguntas["preguntas"]
    assert 10 <= len(preguntas) <= 12 and all(p["clave"] for p in preguntas)
    assert {"huecos", "experiencias", "sin_cifras"} <= set(fila.preguntas["preguntado"])
    assert c.post("/api/entrevista", headers=h).status_code == 409   # sigue abierta


def test_al_responder_todo_la_entrevista_termina_y_se_reanaliza_el_estilo_una_vez(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    ultima = _responder_todo(c, h)
    assert ultima["entrevista_terminada"] is True and ultima["estilo"] == "reanalizando"
    assert len(_tareas(motor_app, "analizar_estilo")) == 1
    with admin() as s:
        assert s.execute(text("select terminada_en from entrevistas")).scalar() is not None
    c.post("/api/entrevista/respuestas", headers=h, json={   # contar algo más no repite el análisis
        "origen": "contado", "pregunta": "Algo más", "respuesta": "Un proyecto."})
    assert len(_tareas(motor_app, "analizar_estilo")) == 1


def test_con_la_guia_editada_no_se_reanaliza_y_se_ofrece_actualizar(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    guia = {"registro": "cercano", "persona": "primera", "longitud_frase": "corta", "vinetas": "",
            "expresiones": [], "evita": []}
    with sesion_de(motor_app, u) as s:
        s.execute(text("insert into estilo (usuaria_id, guia, origen) "
                       "values (:u, cast(:g as jsonb), 'usuaria')"), {"u": u, "g": json.dumps(guia)})
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    ultima = _responder_todo(c, h)
    assert ultima["estilo"] == "actualizar" and _tareas(motor_app, "analizar_estilo") == []


def test_terminar_por_hoy_no_cierra_la_entrevista_a_medias(app, motor_app):
    c, h, _ = _preparar(app, motor_app)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    r = c.post("/api/entrevista/pausar", headers=h)
    assert r.status_code == 200 and "entrevista_terminada" not in r.json()
    with admin() as s:
        assert s.execute(text("select terminada_en from entrevistas")).scalar() is None


def test_un_seguimiento_sin_novedades_no_llama_al_modelo_ni_guarda_nada(app, motor_app):
    c, h, _ = _preparar(app, motor_app)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    _dar_por_terminada(motor_app)
    assert c.post("/api/entrevista", headers=h).status_code == 202
    prov = ProveedorSimulado([])
    assert worker.procesar_una(motor_app, prov) == "hecha"
    assert prov.llamadas == []
    with admin() as s:
        assert s.execute(text("select count(*) from entrevistas")).scalar() == 1
