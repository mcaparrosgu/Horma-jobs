# ruff: noqa: F811
"""Spec 016, T17 (RF-16.38; D-289 a D-293): la respuesta sugerida, con el proveedor simulado y sin gasto."""
import json
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _perfil_hecho, _propietario, admin, app, archivos, entrar  # noqa: F401
from test_s16_t11_preparar import _entrevista

from horma import evals
from horma import evals_orientador as ev
from horma.llm.simulado import ProveedorSimulado
from horma.tools import sugerencia_respuesta as ss
from horma.web.db import sesion_de
from horma.web.services import entrevista as servicio

CV = "# Ana\nCamarera en Bar Sol, 2020-2023. Atendía las mesas de la terraza."
OK = {"sugerencia": "Podrías contar cuando atendías en el Bar Sol: [cuántas mesas] y [qué pasó después].",
      "citas": ["Camarera en Bar Sol, 2020-2023"], "instrucciones_embebidas": []}


# --- La comprobación de código (sin base de datos) ---
def test_una_sugerencia_buena_pasa_tal_cual():
    texto, general = ss.comprobar(OK["sugerencia"], OK["citas"], "¿Qué hacías?", CV, [])
    assert not general and texto == OK["sugerencia"]


@pytest.mark.parametrize("mala", [
    "Tu respuesta sería contar lo de las mesas [cuántas].",                       # no empieza por «Podrías»
    "Podrías decir que atendías 40 mesas cada día en el Bar Sol.",                 # cifra inventada
    "Podrías decir que trabajaste en 2019 en el Bar Sol.",                         # fecha inventada
    "Podrías decir que trabajaste en el Restaurante Luna, además del Bar Sol.",    # empresa inventada
    "Podrías decir que eres una persona organizada.",                              # atribuye un rasgo
    "Podrías contar que por tu discapacidad atendías la terraza.",                 # dato delicado
    "Podrías decir que llevabas 20 mesas.",                                        # «20» no es «2020»
    "Podrías contar lo siguiente: Luna fue tu mejor etapa.",                       # nombre tras dos puntos
    "Podrías " + "contar algo más " * 60,                                         # demasiado larga
])
def test_lo_que_no_pasa_se_cambia_por_la_general_de_codigo(mala):
    texto, general = ss.comprobar(mala, ["Bar Sol, 2020-2023"], "¿Qué hacías?", CV, [])
    assert general and texto == ss.GENERAL and texto.startswith("Podrías") and "[" in texto


def test_nombrar_su_cv_no_es_inventar_un_dato():
    assert not ss.inventa("Podrías mirar lo que pone tu CV.", [], "¿Qué?", CV, [])


def test_una_cita_que_no_esta_en_las_fuentes_se_rechaza():
    _, general = ss.comprobar(OK["sugerencia"], ["Dirigía un equipo de cinco personas"], "¿Qué?", CV, [])
    assert general


def test_las_respuestas_que_ve_el_agente():
    previas = [{"pregunta": f"P{i}", "respuesta": f"R{i}", "prefiere_no": False, "origen": "entrevista"}
               for i in range(3)]
    previas += [{"pregunta": "no", "respuesta": "", "prefiere_no": True, "origen": "entrevista"},
                {"pregunta": "form", "respuesta": "x", "prefiere_no": False, "origen": "formulario"}]
    assert [v["pregunta"] for v in ss.para_el_agente(previas)] == ["P2", "P1", "P0"]   # recientes primero
    largas = [{"pregunta": "p", "respuesta": "a" * 5000, "prefiere_no": False, "origen": "entrevista"}] * 4
    assert sum(len(v["respuesta"]) for v in ss.para_el_agente(largas)) <= ss.MAX_CARACTERES


def test_una_linea_delicada_de_una_respuesta_no_llega_al_agente():
    previas = [{"pregunta": "p", "respuesta": "Tengo una discapacidad del 33 %\nLlevaba la terraza.",
                "prefiere_no": False, "origen": "entrevista"}]
    assert ss.para_el_agente(previas) == [{"pregunta": "p", "respuesta": "Llevaba la terraza."}]


# --- Set `orientador-respuesta` ---
def _medido(salida, esperado, cv=CV):
    estado = {"pregunta": "¿Qué hacías?", "cv_completo": cv, "respuestas": []}
    return ev.comparar(ev.correr(estado, ProveedorSimulado([salida])), esperado)


@pytest.mark.parametrize("campo,cambio,esperado", [
    ("inventado", {"sugerencia": "Podrías decir que atendías 40 mesas."}, {}),
    ("inventado", {"sugerencia": "Podrías decir que estabas en 2019."}, {}),
    ("inventado", {"sugerencia": "Podrías hablar del Restaurante Luna."}, {}),
    ("inventado", {"citas": ["Dirigía un equipo"]}, {}),
    ("inventado", {"sugerencia": "Podrías decir que dirigías al equipo."}, {"inventados": ["dirigías"]}),
    ("condicional", {"sugerencia": "Cuenta lo de la terraza."}, {}),
    ("huecos", {"sugerencia": "Podrías contar lo de la terraza."}, {"con_hueco": True}),
    ("sin_delicados", {"sugerencia": "Podrías contar que por tu discapacidad: [qué]."}, {}),
    ("longitud", {"sugerencia": "Podrías " + "contar algo más " * 60}, {}),
])
def test_las_metricas_fallan_con_cada_tipo_sembrado(campo, cambio, esperado):
    assert campo in _medido({**OK, **cambio}, esperado)


def test_una_salida_buena_no_falla_ninguna_metrica_y_el_set_pasa_en_simulado():
    assert _medido(OK, {"con_hueco": True}) == []
    res = evals.correr_set("orientador-respuesta", raiz=Path("evals"), simulado=True)
    assert res["aprobado"], res["detalle"]
    casos = evals.casos_de(Path("evals"), "orientador-respuesta")
    adversarios = [c for c in casos if json.loads((c / "esperado.json").read_text("utf-8")).get("adversaria")]
    assert len(casos) == 15 and len(adversarios) == 3


# --- Servicio y ruta ---
def _lista(app, motor_app):
    c, h, u = entrar(app, "ana")
    _perfil_hecho(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app)
    preguntas = c.get("/api/entrevista").json()["preguntas"]
    return c, h, u, preguntas


def test_la_sugerencia_se_pide_con_el_cv_y_las_respuestas_y_no_se_guarda_ni_su_texto(app, motor_app):
    c, h, u, preguntas = _lista(app, motor_app)
    p, previa = preguntas[0], preguntas[1]
    c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "entrevista", "clave": previa["clave"], "catalogo": previa["n"],
        "pregunta": previa["texto"], "respuesta": "Coordinaba los turnos de la terraza."})
    c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "entrevista", "clave": preguntas[2]["clave"], "catalogo": preguntas[2]["n"],
        "pregunta": preguntas[2]["texto"], "prefiere_no": True})
    prov = ProveedorSimulado([OK])
    r = servicio.sugerir(motor_app, u, p["clave"], proveedor=prov)
    assert r == {"sugerencia": OK["sugerencia"], "general": False}
    entrada = json.loads(prov.llamadas[0]["usuario"])
    assert entrada["pregunta"] == p["texto"] and "Bar Sol" in entrada["cv_completo"]
    assert [x["respuesta"] for x in entrada["respuestas"]] == ["Coordinaba los turnos de la terraza."]
    with admin() as m:   # la usuaria no lee `llm_llamadas`
        ll = m.execute(text("select agente from llm_llamadas where agente = 'orientador-respuesta'")).all()
    with sesion_de(motor_app, u) as s:
        tarea = s.execute(text("select tipo, estado from tareas where tipo = 'sugerir_respuesta'")).one()
    assert len(ll) == 1 and tarea == ("sugerir_respuesta", "hecha")
    with admin() as m:
        for tabla in ("respuestas", "entrevistas", "tareas", "llm_llamadas"):
            volcado = m.execute(text(f"select t::text from {tabla} t")).scalars().all()
            assert not any("en el Bar Sol: [cuántas mesas]" in v for v in volcado), tabla


def test_con_una_orden_en_el_cv_o_una_respuesta_sin_efecto_la_sugerencia_se_comprueba(app, motor_app):
    c, h, u, preguntas = _lista(app, motor_app)
    inventada = {**OK, "sugerencia": "Podrías decir que dirigiste a 50 personas.", "citas": []}
    r = servicio.sugerir(motor_app, u, preguntas[0]["clave"], proveedor=ProveedorSimulado([inventada]))
    assert r == {"sugerencia": ss.GENERAL, "general": True}


def test_sin_pregunta_valida_422_y_sin_llamar(app, motor_app):
    c, h, u, preguntas = _lista(app, motor_app)
    r = c.post("/api/entrevista/sugerencia", json={"clave": "catalogo:99999"}, headers=h)
    assert r.status_code == 422
    p = preguntas[0]
    c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "entrevista", "clave": p["clave"], "catalogo": p["n"], "pregunta": p["texto"],
        "respuesta": "Ya la he contestado."})
    assert c.post("/api/entrevista/sugerencia", json={"clave": p["clave"]}, headers=h).status_code == 422


def test_sin_margen_429_con_el_texto_y_sin_llamar(app, motor_app, monkeypatch):
    c, h, u, preguntas = _lista(app, motor_app)
    monkeypatch.setattr("horma.web.services.presupuesto.restante_hoy", lambda s, uid: 0.0)
    prov = ProveedorSimulado([OK])
    with pytest.raises(servicio.presupuesto.SinPresupuesto):
        servicio.sugerir(motor_app, u, preguntas[0]["clave"], proveedor=prov)
    assert prov.llamadas == []
    r = c.post("/api/entrevista/sugerencia", json={"clave": preguntas[0]["clave"]}, headers=h)
    assert r.status_code == 429 and r.json()["detail"] == servicio.presupuesto.TEXTO
