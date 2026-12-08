# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T05 (RF-15.5, RF-15.6): los datos delicados se quitan por líneas antes de guardar el texto."""
import json
from pathlib import Path

import pytest
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401

from horma.tools.datos_delicados import filtrar

UNA_POR_CATEGORIA = [
    "Estado de salud: sin problemas de salud en la actualidad",
    "Tengo una discapacidad reconocida del 33 %",
    "Religión: católica",
    "Afiliada al sindicato CCOO desde 2015",
    "Orientación sexual: heterosexual",
    "Estado civil: soltera",
    "Tengo dos hijos y vivo con mi pareja",
    "Fecha de nacimiento: 14/03/1990",
    "Nacionalidad: colombiana",
    "DNI 12345678Z",
    "NIE X-1234567-L",
    "Pasaporte AB123456",
]
SE_QUEDAN = [
    "Camarera con 5 años de experiencia en sala",
    "Voluntaria en Cruz Roja (2019-2021)",
    "Auxiliar en el Centro de Salud de Burjassot",
    "Monitora de personas con discapacidad en la asociación Aspadis",
    "Profesora de Religión en primaria",
    "Gestión de nóminas para el Sindicato de Hostelería",
    "Inglés B2 · Idiomas: español nativo",
]


def test_quita_una_linea_de_cada_categoria_y_las_devuelve():
    texto = "\n".join(["Ana Pérez", *UNA_POR_CATEGORIA, *SE_QUEDAN])
    limpio, quitadas = filtrar(texto)
    assert quitadas == UNA_POR_CATEGORIA
    assert limpio.splitlines() == ["Ana Pérez", *SE_QUEDAN]


def test_sin_nada_delicado_el_texto_no_cambia():
    texto = "# Ana\n\n- Camarera\n- Bar Sol, 2020-2023\n"
    assert filtrar(texto) == (texto, [])


def test_en_los_cv_de_prueba_solo_quita_lo_delicado():
    """Las líneas que quita en `evals/perfil` se listan para revisarlas: ninguna es útil para el perfil."""
    quitadas = {}
    for ruta in sorted(Path("evals/perfil/casos").glob("*/entrada.json")):
        for cv in json.loads(ruta.read_text(encoding="utf-8")).get("cvs", []):
            if q := filtrar(cv["texto"])[1]:
                quitadas[ruta.parent.name] = q
    assert quitadas == {
        "01-camarera-hosteleria": ["Fecha de nacimiento: 14/05/1996", "Nacionalidad: española"],
        "02-enfermera-sanidad": ["Estado civil: casada"],
        "06-conductor-logistica": ["Estado de salud: excelente"],
    }


CV = "Ana Pérez\nCamarera en Bar Sol, 2020-2023\nEstado civil: soltera\nNacionalidad: española\nInglés B2\n"


@pytest.mark.bd
def test_al_subir_el_cv_pierde_esas_lineas_y_se_las_ensena_a_ella(app):  # noqa: F811
    c, h, _ = entrar(app)
    r = c.post("/api/cv", headers=h, files={"archivo": ("cv.md", CV.encode())}, data={"clase": "fuente"})
    assert r.status_code == 201, r.text
    cv_id = r.json()["id"]
    with admin() as s:
        from sqlalchemy import text
        guardado = s.execute(text("select texto, lineas_quitadas from cv_archivos where id = :i"), {"i": cv_id}).one()
    assert "soltera" not in guardado[0] and "Camarera" in guardado[0]
    assert guardado[1] == ["Estado civil: soltera", "Nacionalidad: española"]
    fila = next(x for x in c.get("/api/cv").json() if x["id"] == cv_id)
    assert fila["lineas_quitadas"] == ["Estado civil: soltera", "Nacionalidad: española"]


@pytest.mark.bd
def test_el_lote_hace_lo_mismo(app):  # noqa: F811
    c, h, _ = entrar(app)
    r = c.post("/api/cv/lote", headers=h, files=[("archivos", ("cv.md", CV.encode()))], data={"clases": "fuente"})
    assert r.status_code == 201, r.text
    assert c.get("/api/cv").json()[0]["lineas_quitadas"] == ["Estado civil: soltera", "Nacionalidad: española"]


@pytest.mark.bd
def test_la_nota_pierde_las_lineas_delicadas(app):  # noqa: F811
    from horma.web.routers.recomendaciones import Correccion

    n = Correccion(comentario="No encaja el sueldo\nSoy católica practicante", informacion="Hablo inglés\nTengo dos hijos")
    assert n.comentario == "No encaja el sueldo" and n.informacion == "Hablo inglés"


def test_la_pantalla_enseña_las_lineas_quitadas_en_un_bloque_plegado():
    js = Path("horma/web/static/perfil.js").read_text(encoding="utf-8")
    assert "lineas_quitadas" in js and "Líneas que no hemos enviado" in js and "details" in js
