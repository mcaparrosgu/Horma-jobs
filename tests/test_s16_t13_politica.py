# ruff: noqa: F811
"""Spec 016, T13 (RF-16.33, RF-16.34): política y proveedores con la entrevista y el dictado; las respuestas
llegan a los redactores sin datos delicados ni contacto."""
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _perfil_hecho, _propietario, admin, app, archivos, entrar  # noqa: F401
from test_nfr04_prompts import CORREO, NOMBRE, TELEFONO

from horma.web import legal
from horma.web.db import sesion_de
from horma.web.repositories import entrevista as repo

ESTATICOS = Path("horma/web/static")


def test_la_politica_explica_la_entrevista_y_el_dictado_con_version_nueva():
    t = (ESTATICOS / "privacidad.html").read_text(encoding="utf-8")
    assert "Tu entrevista y el dictado" in t
    for frase in ("aparte de tu perfil", "hasta que las borres", "Prefiero no contarlo", "tu navegador",
                  "nunca el audio"):
        assert frase in t
    assert legal.POLITICA["version"] > "2026-12-08" and "entrevista" in legal.POLITICA["cambios"]


def test_proveedores_nombra_al_fabricante_del_navegador_solo_si_dictas_en_la_nube():
    t = (ESTATICOS / "proveedores.html").read_text(encoding="utf-8")
    assert "fabricante de tu navegador" in t and "Solo si dictas en la nube" in t


@pytest.mark.bd
def test_una_respuesta_con_datos_delicados_o_contacto_no_llega_a_las_fuentes(app, motor_app):
    c, h, u = entrar(app, "ana")
    _perfil_hecho(motor_app, u)
    cuerpo = (f"Dirigí un equipo de 5 personas en 2022.\nTengo una discapacidad reconocida del 33 %\n"
              f"Me llamo {NOMBRE}, escríbeme a {CORREO} o al {TELEFONO}.")
    r = c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "contado", "pregunta": "Contar algo más", "respuesta": cuerpo})
    assert r.status_code == 201 and r.json()["lineas_quitadas"]
    with sesion_de(motor_app, u) as s:
        fuentes = "\n".join(f["respuesta"] for f in repo.para_fuentes(s))
        guardado = s.execute(text("select string_agg(respuesta, ' ') from respuestas")).scalar_one()
    assert "discapacidad" not in fuentes and "discapacidad" not in guardado
    assert "Dirigí un equipo de 5 personas" in fuentes
