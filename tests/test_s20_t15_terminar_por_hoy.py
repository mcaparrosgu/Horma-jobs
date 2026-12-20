"""Spec 020, T15 (RF-20.19, D-332): «Terminar por hoy» guarda y vuelve, y rehace «Cómo escribes» solo si hay
respuestas nuevas; la entrevista sigue en curso."""
# ruff: noqa: F811
import json

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, _tareas, admin, app, archivos, entrar  # noqa: F401
from test_s16_t11_preparar import _entrevista, _preparar, _responder_todo  # noqa: F401

from horma.web.db import sesion_de

pytestmark = pytest.mark.bd
GUIA = {"registro": "cercano", "persona": "primera", "longitud_frase": "corta", "vinetas": "",
        "expresiones": [], "evita": []}


def _responder(c, h, n=1):
    preguntas = c.get("/api/entrevista").json()["entrevista"]["preguntas"]["preguntas"]
    for p in preguntas[:n]:
        r = c.post("/api/entrevista/respuestas", headers=h, json={
            "origen": "entrevista", "clave": p["clave"], "catalogo": p["n"], "pregunta": p["texto"],
            "respuesta": "Lo hacía con cuidado y cada día."})
        assert r.status_code == 201


def _con_cv_escrito(motor, u):
    with sesion_de(motor, u) as s:
        s.execute(text("insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, "
                       "tamano, texto) "
                       "values (:u, 'cv', 'cv.pdf', 'x.pdf', 'pdf', 'fuente', 6, 'Soy camarera.')"),
                  {"u": u})


def test_con_respuestas_nuevas_y_la_guia_sin_editar_encola_el_analisis_una_vez(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    _con_cv_escrito(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    _responder(c, h)
    r = c.post("/api/entrevista/pausar", headers=h)
    assert r.status_code == 200 and r.json()["estilo"] == "reanalizando"
    assert len(_tareas(motor_app, "analizar_estilo")) == 1
    c.post("/api/entrevista/pausar", headers=h)   # otra vez, sin respuestas nuevas: no encola otra
    assert len(_tareas(motor_app, "analizar_estilo")) == 1


def test_sin_respuestas_nuevas_no_encola_nada(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    _con_cv_escrito(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    r = c.post("/api/entrevista/pausar", headers=h)
    assert r.json()["estilo"] is None and _tareas(motor_app, "analizar_estilo") == []


def test_si_ya_se_analizo_despues_de_la_ultima_respuesta_no_se_repite(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    _con_cv_escrito(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    _responder(c, h)
    with sesion_de(motor_app, u) as s:   # el análisis es posterior a la respuesta
        s.execute(text("insert into estilo (usuaria_id, guia, origen, analizada_en) "
                       "values (:u, cast(:g as jsonb), 'modelo', now() + interval '1 minute')"),
                  {"u": u, "g": json.dumps(GUIA)})
    assert c.post("/api/entrevista/pausar", headers=h).json()["estilo"] is None
    assert _tareas(motor_app, "analizar_estilo") == []


def test_con_la_guia_editada_ofrece_actualizar_y_no_encola(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    with sesion_de(motor_app, u) as s:
        s.execute(text("insert into estilo (usuaria_id, guia, origen, analizada_en) "
                       "values (:u, cast(:g as jsonb), 'usuaria', now() - interval '1 day')"),
                  {"u": u, "g": json.dumps(GUIA)})
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    _responder(c, h)
    assert c.post("/api/entrevista/pausar", headers=h).json()["estilo"] == "actualizar"
    assert _tareas(motor_app, "analizar_estilo") == []


def test_la_entrevista_sigue_en_curso_y_al_responder_la_ultima_pasa_a_hecha(app, motor_app):
    c, h, u = _preparar(app, motor_app)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    _responder(c, h, 2)
    c.post("/api/entrevista/pausar", headers=h)
    e = c.get("/api/entrevista").json()
    assert e["estado"] == "en_curso" and e["sin_responder"] > 0
    _responder_todo(c, h)
    assert c.get("/api/entrevista").json()["estado"] == "hecha"


def test_sin_entrevista_da_404_y_ya_no_existe_he_terminado(app, motor_app):
    c, h, _ = _preparar(app, motor_app)
    assert c.post("/api/entrevista/pausar", headers=h).status_code == 404
    assert c.post("/api/entrevista/terminar", headers=h).status_code in (404, 405)
