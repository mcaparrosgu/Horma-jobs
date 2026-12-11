"""Spec 016, T07 (RF-16.25 a 16.27): las respuestas de la entrevista como fuente de CV, carta y juez,
«Volver a preparar» con respuestas nuevas y el documento «entrevista» del estilo. Sin modelo real."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _perfil_hecho
from test_f3_t08_t09_flujos import APROBADO, CARTA, MAESTRO, OFERTA
from test_f3_t14_t17_api import _candidatura, _oferta, app, archivos, entrar

from horma.agents.analizador_estilo.schemas import DocumentoEstilo
from horma.flows.candidatura import TITULO_RESPUESTAS, maestro_con_informacion
from horma.flows.registry import IMPLEMENTACIONES, crear_flujo
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_de
from horma.web.queue import worker

RESP = "Coordiné a cinco personas en la barra durante dos veranos."
SITUACIONAL = "Pediría ayuda a mi responsable antes de decidir."
RESPUESTAS = [
    {"catalogo": 54, "pregunta": "¿Qué hiciste cuando tu responsable no estaba?", "respuesta": RESP},
    {"catalogo": 51, "pregunta": "Te llegan a la vez dos encargos urgentes. ¿Qué haces?",
     "respuesta": SITUACIONAL},
]
CV_CON_RESP = {
    "contenido": f"## Experiencia\nCamarera en Bar Sol, 2020-2023\nManejo de TPV\n{RESP}",
    "traza": [{"frase": "Camarera en Bar Sol, 2020-2023", "fragmento": "Camarera en Bar Sol, 2020-2023"},
              {"frase": "Manejo de TPV", "fragmento": "Manejo de TPV"},
              {"frase": RESP, "fragmento": RESP}],
    "huecos": []}


def _estado(**extra):
    return {"usuaria_id": 7, "perfil_version": 2, "oferta": OFERTA, "cv_maestro": MAESTRO, **extra}


def test_la_seccion_va_tras_la_informacion_con_pregunta_respuesta_y_marca_de_situacional():
    texto = maestro_con_informacion(MAESTRO, "Carné de carretillera", RESPUESTAS)
    assert f"## {TITULO_RESPUESTAS}" in texto and "Lo que contaste en tu entrevista" in TITULO_RESPUESTAS
    assert texto.index("Carné de carretillera") < texto.index(TITULO_RESPUESTAS)
    assert f"Pregunta: ¿Qué hiciste cuando tu responsable no estaba?\nRespuesta: {RESP}" in texto
    situacional = texto.split("Te llegan a la vez dos encargos urgentes")[1]
    assert "(situacional: lo que haría, no lo que hizo)" in situacional.split("Respuesta:")[0]
    assert "(situacional" not in texto.split("Te llegan a la vez")[0]   # la otra no lleva la marca


def test_sin_respuestas_la_entrada_es_identica_a_la_de_hoy():
    assert maestro_con_informacion(MAESTRO, None, None) == maestro_con_informacion(MAESTRO, None) == MAESTRO
    assert maestro_con_informacion(MAESTRO, None, []) == MAESTRO
    assert maestro_con_informacion(MAESTRO, "x", []) == maestro_con_informacion(MAESTRO, "x")


def test_las_de_prefiero_no_contarlo_y_las_vacias_no_entran():
    solo = [{"catalogo": 4, "pregunta": "¿Dónde?", "respuesta": ""},
            {"catalogo": 4, "pregunta": "¿Dónde?", "respuesta": "  ", "prefiere_no": True},
            {"catalogo": 4, "pregunta": "¿Dónde?", "respuesta": "No la usar", "prefiere_no": True}]
    assert maestro_con_informacion(MAESTRO, None, solo) == MAESTRO


@pytest.mark.parametrize("impl", IMPLEMENTACIONES)
def test_redactores_y_juez_las_reciben_y_una_frase_que_las_cita_pasa_la_trazabilidad(impl):
    prov = ProveedorSimulado([CV_CON_RESP, CARTA, APROBADO])
    e = crear_flujo("candidatura", impl, proveedor=prov).run(_estado(respuestas_entrevista=RESPUESTAS))
    for llamada in prov.llamadas:   # redactor del CV, redactor de la carta y juez
        assert RESP in llamada["usuario"] and TITULO_RESPUESTAS in llamada["usuario"]
    assert e["preparacion"] == "lista" and e["avisos"] == []


@pytest.mark.parametrize("impl", IMPLEMENTACIONES)
def test_una_frase_que_no_esta_en_ninguna_fuente_no_pasa(impl):
    sin_arreglo = {"trozos": [{"id": "t1", "texto": "-", "sin_arreglo": "No hay de dónde."}]}
    prov = ProveedorSimulado([CV_CON_RESP, CARTA, APROBADO, sin_arreglo])
    e = crear_flujo("candidatura", impl, proveedor=prov).run(_estado())   # sin respuestas
    assert all(TITULO_RESPUESTAS not in x["usuario"] for x in prov.llamadas)
    assert e["preparacion"] == "pendiente_de_ti"
    assert any(a["documento"] == "cv" and RESP in (a.get("frase") or "") for a in e["avisos"])


def test_los_prompts_de_los_redactores_no_cambian():
    from pathlib import Path
    agentes = Path(__file__).resolve().parent.parent / "horma" / "agents"
    for agente in ("redactor_cv", "redactor_carta", "juez_candidatura"):
        prompt = (agentes / agente / "prompt.md").read_text(encoding="utf-8")
        assert "contaste en tu entrevista" not in prompt and "respuestas_entrevista" not in prompt


def test_el_estilo_admite_el_documento_entrevista():
    d = DocumentoEstilo(tipo="entrevista", texto="Hola, así lo cuento yo.", escrito_por_ella=True)
    assert d.tipo == "entrevista"


# --- Con base de datos -----------------------------------------------------------------------------
def _responder(motor, u, **campos):
    datos = {"origen": "entrevista", "catalogo": 4, "pregunta": "¿Dónde?", "pn": "donde",
             "respuesta": "Aquí.", "prefiere_no": False, "clave": None, **campos}
    with sesion_de(motor, u) as s:
        return s.execute(text(
            "insert into respuestas (usuaria_id, origen, clave, catalogo, pregunta, pregunta_normalizada, "
            "respuesta, prefiere_no) values (:u, :origen, :clave, :catalogo, :pregunta, :pn, :respuesta, "
            ":prefiere_no) returning id"), {"u": u, **datos}).scalar_one()


@pytest.mark.bd
def test_el_worker_carga_las_respuestas_guardadas_sin_las_de_no_contarlo_ni_las_borradas(app, motor_app):
    c, h, u = entrar(app, "google-A")
    _perfil_hecho(motor_app, u)
    oferta = _oferta(motor_app)
    cid = _candidatura(motor_app, u, oferta)
    _responder(motor_app, u, catalogo=54, pregunta="Uno", respuesta=RESP, clave="catalogo:54")
    _responder(motor_app, u, catalogo=9, pregunta="Dos", respuesta="", prefiere_no=True, clave="catalogo:9")
    borrada = _responder(motor_app, u, catalogo=8, pregunta="Tres", respuesta="Borrada", clave="catalogo:8")
    with sesion_de(motor_app, u) as s:
        s.execute(text("delete from respuestas where id = :i"), {"i": borrada})
        carga = worker._Candidatura().cargar(s, {"entidad_id": cid, "usuaria_id": u})
    assert [r["pregunta"] for r in carga["respuestas_entrevista"]] == ["Uno"]
    primera = carga["respuestas_entrevista"][0]
    assert primera["respuesta"] == RESP and primera["catalogo"] == 54


@pytest.mark.bd
def test_una_respuesta_nueva_deja_volver_a_preparar_y_borrar_una_no_cambia_nada(app, motor_app):
    c, h, u = entrar(app, "google-A")
    _perfil_hecho(motor_app, u)
    oferta = _oferta(motor_app)
    cid = _candidatura(motor_app, u, oferta, estado="borrador", preparada_en="2026-01-01T00:00:00+00")
    detalle = c.get(f"/api/candidaturas/{cid}").json()
    assert detalle["respuestas_nuevas"] is False and detalle["desfasada"] is False
    assert c.post(f"/api/candidaturas/{cid}/reintentar", headers=h).status_code == 409
    rid = _responder(motor_app, u, respuesta="Una respuesta nueva.", clave="catalogo:4")
    assert c.get(f"/api/candidaturas/{cid}").json()["respuestas_nuevas"] is True
    otra = _responder(motor_app, u, prefiere_no=True, respuesta="", catalogo=5, clave="catalogo:5")
    assert otra
    r = c.post(f"/api/candidaturas/{cid}/reintentar", headers=h)
    assert r.status_code in (200, 202), r.text
    with sesion_de(motor_app, u) as s:   # tras volver a prepararla, borrar la respuesta no la marca
        s.execute(text("update candidaturas set preparada_en = now() where id = :i"), {"i": cid})
        s.execute(text("delete from respuestas where id = :i"), {"i": rid})
    assert c.get(f"/api/candidaturas/{cid}").json()["respuestas_nuevas"] is False


@pytest.mark.bd
def test_solo_las_respuestas_de_prefiero_no_no_marcan_el_borrador(app, motor_app):
    c, h, u = entrar(app, "google-A")
    _perfil_hecho(motor_app, u)
    cid = _candidatura(motor_app, u, _oferta(motor_app), estado="borrador",
                       preparada_en="2026-01-01T00:00:00+00")
    _responder(motor_app, u, prefiere_no=True, respuesta="", clave="catalogo:5")
    assert c.get(f"/api/candidaturas/{cid}").json()["respuestas_nuevas"] is False


@pytest.mark.bd
def test_el_estilo_recibe_las_respuestas_como_un_documento_entrevista_escrito_por_ella(app, motor_app):
    from horma.web.repositories import estilo as repo_estilo
    c, h, u = entrar(app, "google-A")
    with sesion_de(motor_app, u) as s:
        assert repo_estilo.documentos_con_entrevista(s) == []
    _responder(motor_app, u, respuesta="Así lo cuento yo.", clave="catalogo:4")
    _responder(motor_app, u, respuesta="", prefiere_no=True, clave="catalogo:5")
    _responder(motor_app, u, respuesta="Y esto otro.", clave="catalogo:6")
    with sesion_de(motor_app, u) as s:
        docs = repo_estilo.documentos_con_entrevista(s)
        assert docs == [{"tipo": "entrevista", "texto": "Así lo cuento yo.\n\nY esto otro.",
                         "escrito_por_ella": True}]
        assert repo_estilo.documentos(s) == []   # la condición de «hay documentos» no cambia
    prompt = (Path(__file__).resolve().parent.parent / "horma" / "agents" / "analizador_estilo"
              / "prompt.md").read_text(encoding="utf-8")
    assert "entrevista" in prompt
