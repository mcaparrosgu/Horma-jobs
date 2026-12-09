"""Spec 013 · T17 (RF-13.18, RF-13.19, RF-13.22): «Cómo lo leerán». Sin modelo."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
import json

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _escenario, app, archivos, entrar

from horma.tools.como_leeran import LEEN_BIEN, NADA_QUE_MEJORAR, linea_ia, linea_persona, linea_programas
from horma.web.db import sesion_de

LECTURA = [{"criterio": "Atención al cliente", "muestra": True, "cita": "Atención al cliente"},
           {"criterio": "Manejo de TPV", "muestra": False, "cita": ""},
           {"criterio": "Inglés B2", "muestra": False, "cita": ""}]
PREGUNTAS = [{"id": "E1", "respuesta": "si", "motivo": ""},
             {"id": "E2", "respuesta": "no", "motivo": "Las viñetas no dicen el alcance."}]


# --- código puro ----------------------------------------------------------------------------------
def test_programas_dice_leen_bien_o_que_falla_y_como_arreglarlo():
    assert linea_programas([])["texto"] == LEEN_BIEN
    f = linea_programas([("cv", "orden", "Las líneas no salen en orden.")])
    assert f["estado"] == "falla" and "Deja cada puesto seguido" in f["fallos"][0]["texto"]
    assert linea_programas(None)["estado"] == "sin_comprobar"
    nota = "Añade tu teléfono en Perfil."
    tel = linea_programas([("cv", "sin_telefono", nota)])   # no es un fallo de lectura
    assert tel["estado"] == "bien" and tel["texto"] == LEEN_BIEN and tel["notas"] == [nota]


def test_ia_cuenta_los_criterios_y_dice_si_el_que_falta_consta_en_el_perfil():
    r = linea_ia(LECTURA, ["Camarera. Manejo de TPV en Bar Sol"], editada=False)
    assert r["texto"] == "1 de 3 requisitos con prueba en tu CV" and not r["leido_antes"]
    assert r["faltan"] == [{"criterio": "Manejo de TPV", "en_perfil": True},
                           {"criterio": "Inglés B2", "en_perfil": False}]
    assert linea_ia(LECTURA, [], editada=True)["leido_antes"] is True
    assert linea_ia([], [], editada=False) is None


def test_persona_da_las_mejoras_o_nada_que_mejorar():
    r = linea_persona(PREGUNTAS, editada=False)
    assert r["mejoras"] == ["Las viñetas no dicen el alcance."]
    assert linea_persona([PREGUNTAS[0]], editada=True) == {"texto": NADA_QUE_MEJORAR, "mejoras": [],
                                                            "leido_antes": True}


# --- API ------------------------------------------------------------------------------------------
def _leido(motor, u, cid):
    with sesion_de(motor, u) as s:
        s.execute(text("update candidaturas set lectura_ia = cast(:l as jsonb), "
                       "preguntas_persona = cast(:p as jsonb) where id = :i"),
                  {"l": json.dumps(LECTURA), "p": json.dumps(PREGUNTAS), "i": cid})


@pytest.mark.bd
def test_la_api_da_las_tres_lineas_y_tras_editar_dos_dicen_leido_antes(app, motor_app):
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    _leido(motor_app, u, cid)
    d = c.get(f"/api/candidaturas/{cid}").json()
    linea = d["como_lo_leeran"]
    assert linea["programas"]["estado"] in ("bien", "falla")
    assert linea["ia"]["texto"] == "1 de 3 requisitos con prueba en tu CV" and not linea["ia"]["leido_antes"]
    assert linea["persona"]["mejoras"] and not linea["persona"]["leido_antes"]
    assert "lectura_ia" not in d and "preguntas_persona" not in d
    nuevo = d["cv_contenido"] + "\nOtra línea escrita por mí"
    assert c.patch(f"/api/candidaturas/{cid}", headers=h, json={"cv_contenido": nuevo}).status_code == 200
    despues = c.get(f"/api/candidaturas/{cid}").json()["como_lo_leeran"]
    assert despues["ia"]["leido_antes"] and despues["persona"]["leido_antes"]
    assert despues["programas"]["estado"] in ("bien", "falla")
    assert despues["programas"]["con_cambios"] and not linea["programas"]["con_cambios"]


@pytest.mark.bd
def test_con_un_eliminatorio_aprobar_y_descargar_funciona(app, motor_app):
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    from horma.web.db import sesion_sistema
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ofertas set requisitos = cast('[\"Inglés C1\"]' as jsonb) where id = :i"),
                  {"i": oferta})
    assert c.get(f"/api/candidaturas/{cid}").json()["eliminatorios"]
    assert c.post(f"/api/candidaturas/{cid}/aprobar", headers=h).status_code == 200
    assert c.get(f"/api/candidaturas/{cid}/cv.pdf").status_code == 200


@pytest.mark.bd
def test_la_preparacion_guarda_lo_que_leyeron_la_ia_y_la_persona_y_reinicia_lo_editado(app, motor_app):
    from horma.web.repositories import candidaturas as repo
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    c.patch(f"/api/candidaturas/{cid}", headers=h, json={"cv_contenido": "# Otro\n- cambio"})
    with sesion_de(motor_app, u) as s:
        f = repo.fila(s, cid)
        assert f["editada"] is True
        r = {k: f[k] for k in ("cv_base_id", "cv_base_motivo", "cv_contenido", "cv_traza", "carta_contenido",
                               "carta_traza", "huecos", "avisos", "cobertura_ats", "redacciones_cv",
                               "redacciones_carta", "problemas_juez", "instrucciones_embebidas",
                               "preparacion")}
        repo.guardar_preparacion(s, cid, 1, {**r, "lectura_ia": LECTURA, "preguntas_persona": PREGUNTAS})
        g = repo.fila(s, cid)
    assert g["lectura_ia"] == LECTURA and g["preguntas_persona"] == PREGUNTAS and g["editada"] is False


def test_las_mejoras_sin_motivo_se_dicen_como_algo_que_hacer_y_sin_jerga():
    from horma.agents.juez_candidatura.schemas import MEJORA_PREGUNTA, TEXTO_PREGUNTA
    assert set(MEJORA_PREGUNTA) == set(TEXTO_PREGUNTA)
    jerga = ("viñeta", "nominal", "registro")
    assert not any(p in t.casefold() for t in MEJORA_PREGUNTA.values() for p in jerga)
    r = linea_persona([{"id": "E2", "respuesta": "no", "motivo": ""}], editada=False)
    assert r["mejoras"] == [MEJORA_PREGUNTA["E2"]]


@pytest.mark.bd
def test_la_vista_previa_da_el_pdf_en_el_diseno_pedido_sin_aprobar_ni_recordarlo(app, motor_app):
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    r = c.get(f"/api/candidaturas/{cid}/vista-previa/cv.pdf?diseno=4:limon")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"] == "inline" and r.content.startswith(b"%PDF")
    assert c.get(f"/api/candidaturas/{cid}").json()["estado"] == "borrador"
    assert c.get(f"/api/candidaturas/{cid}/vista-previa/cv.pdf?diseno=4:cobalto").status_code == 422
    assert c.get(f"/api/candidaturas/{cid}/cv.pdf").status_code == 403   # sigue sin descarga hasta aprobar
