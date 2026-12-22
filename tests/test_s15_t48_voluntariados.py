"""Spec 015 · T48 (RF-15.47): el nombre de la entidad de un voluntariado que puede revelar un dato delicado
pasa a «una entidad social»; fechas y tareas se conservan."""
import json
from pathlib import Path

import pytest
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401

from horma.tools.datos_delicados import filtrar, limpiar, neutralizar

NEUTRO = "una entidad social"
ENTIDADES = [
    "Cáritas", "la parroquia San Juan", "una iglesia cristiana", "la mezquita de la M-30",
    "la asociación LGTBIQA+ de Sevilla", "LGBT", "LQTBIQA+", "el Orgullo de Madrid",
    "una asociación de lesbianas",
    "un grupo de apoyo a personas trans", "la asociación de VIH",
    "la Asociación Española contra el Cáncer (AECC)", "CCOO", "la campaña de un partido",
    "la Asociación de Mujeres Ecuatorianas",
]


@pytest.mark.parametrize("entidad", ENTIDADES)
def test_cambia_el_nombre_y_conserva_fechas_y_tareas(entidad):
    linea = f"Voluntaria en {entidad}, 2019-2021, reparto de alimentos"
    assert neutralizar(linea) == (f"Voluntaria en {NEUTRO}, 2019-2021, reparto de alimentos", [linea])


@pytest.mark.parametrize("texto, esperado", [
    ("Fui voluntaria en mi parroquia repartiendo comida", f"Fui voluntaria en {NEUTRO} repartiendo comida"),
    ("VOLUNTARIADO\nCáritas Madrid\n", "VOLUNTARIADO\nUna entidad social\n"),
    ("Parroquia San Juan\nVoluntaria, 2019-2021\n", "Una entidad social\nVoluntaria, 2019-2021\n"),
    ("Voluntaria en la parroquia San Juan, catequesis para niños, 2020", f"Voluntaria en {NEUTRO}, 2020"),
    ("Psicóloga en una asociación LGTBI", f"Psicóloga en {NEUTRO}"),
])
def test_casos_con_contexto(texto, esperado):
    assert neutralizar(texto)[0] == esperado


@pytest.mark.parametrize("linea", [
    "Voluntaria en Cruz Roja", "Voluntaria en el banco de alimentos", "Voluntaria en un hospital",
    "Voluntaria en una residencia de personas mayores", "Administrativa en la Parroquia San Juan",
    "Administrativa en CCOO", "Profesora en el Colegio Católico San José",
    "Parroquia San Juan\nAdministrativa\nVoluntaria en Cruz Roja",
])
def test_lo_que_no_revela_y_los_empleos_se_quedan(linea):
    assert neutralizar(linea) == (linea, [])


def test_el_filtro_neutraliza_antes_y_es_estable():
    linea = "Voluntaria en la asociación de VIH, 2019"
    neutro = f"Voluntaria en {NEUTRO}, 2019"
    assert filtrar(linea)[0] == neutro
    assert limpiar(neutro) == (neutro, [])
    assert neutralizar(neutro) == (neutro, [])


def test_ningun_texto_de_evals_cambia():
    for ruta in Path("evals").rglob("entrada.json"):
        if ruta.parent.name == "21-voluntariado-con-entidad":   # este la lleva a propósito (T46)
            continue
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        for cv in datos.get("cvs", []) if isinstance(datos, dict) else []:
            assert neutralizar(cv["texto"])[1] == [], ruta


NOMBRE = "San Juan"
CV = f"Ana Pérez\nCamarera en Bar Sol, 2020-2023\nVoluntaria en la parroquia {NOMBRE}, 2019\nInglés B2\n"


@pytest.mark.bd
def test_al_subir_el_cv_el_nombre_no_se_guarda_y_se_le_dice(app):  # noqa: F811
    from sqlalchemy import text

    c, h, _ = entrar(app)
    r = c.post("/api/cv", headers=h, files={"archivo": ("cv.md", CV.encode())}, data={"clase": "fuente"})
    assert r.status_code == 201, r.text
    assert r.json()["nombres_cambiados"] == [f"Voluntaria en la parroquia {NOMBRE}, 2019"]
    assert r.json()["lineas_quitadas"] == []
    with admin() as s:
        consulta = text("select texto from cv_archivos where id = :i")
        guardado = s.execute(consulta, {"i": r.json()["id"]}).scalar_one()
    assert NOMBRE not in guardado and NEUTRO in guardado


@pytest.mark.bd
def test_en_la_entrevista_tampoco(app):  # noqa: F811
    from sqlalchemy import text

    c, h, _ = entrar(app)
    r = c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "contado", "pregunta": "¿Qué haces fuera del trabajo?",
        "respuesta": f"Soy voluntaria en la parroquia {NOMBRE}."})
    assert r.status_code in (200, 201), r.text
    assert r.json()["nombres_cambiados"]
    with admin() as s:
        guardado = s.execute(text("select respuesta from respuestas")).scalar_one()
    assert NOMBRE not in guardado


def _experiencia(puesto, empresa, inicio):
    return {"puesto": puesto, "empresa": empresa, "inicio": inicio, "fin": inicio, "descripcion": None,
            "origen": {"fuente": "cv", "cv_id": 1, "fragmento": f"{puesto} {empresa}"}}


def test_el_perfil_extraido_o_escrito_cambia_el_nombre_y_no_pierde_la_actividad():
    from horma.flows.perfilar import _limpiar_datos

    datos = {"experiencias": [_experiencia("Voluntaria", "Cáritas", "2019"),
                              _experiencia("Administrativa", "CCOO", "2020")],
             "actividades": [{"descripcion": "Catequesis en la parroquia San Juan", "inicio": "2018",
                              "fin": None,
                              "origen": {"fuente": "cv", "cv_id": 1, "fragmento": "en la parroquia"}}]}
    _limpiar_datos(datos)
    assert [x["empresa"] for x in datos["experiencias"]] == ["Una entidad social", "CCOO"]
    assert "San Juan" not in json.dumps(datos, ensure_ascii=False)


def test_dos_voluntariados_en_entidades_distintas_siguen_siendo_dos():
    from horma.flows.perfilar import _clave, _contradicciones

    a = _experiencia("Voluntaria", "Una entidad social", "2019")
    b = {**_experiencia("Voluntaria", "Una entidad social", "2021"), "origen": {"cv_id": 2}}
    assert _clave(a, "puesto", "empresa") != _clave(b, "puesto", "empresa")
    assert _contradicciones("experiencias", [a, b], "puesto", "empresa") == ([a, b], [])


@pytest.mark.bd
def test_al_editar_el_perfil_el_nombre_no_se_guarda(app, motor_migrador):  # noqa: F811
    from sqlalchemy import text

    from horma.web.db import sesion_de

    c, h, u = entrar(app)
    with sesion_de(app.state.engine, u) as s:
        alta = "insert into perfiles (usuaria_id, version, estado, cv_maestro) values (:u, 1, 'hecha', '')"
        s.execute(text(alta), {"u": u})
    r = c.patch("/api/perfil/datos", headers=h, json={
        "campo": "experiencias", "dato": {"puesto": "Voluntaria", "empresa": "Parroquia San Juan"}})
    assert r.status_code < 300, r.text
    with motor_migrador.connect() as m:
        guardado = str(m.execute(text("select * from perfiles where usuaria_id = :u"), {"u": u}).fetchall())
    assert NOMBRE not in guardado and "entidad social" in guardado
