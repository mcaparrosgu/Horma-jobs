"""Spec 015 · T44 (RF-15.5, RF-15.44): lo suyo se ve también sin etiqueta ni palabra clave."""
import time

import pytest

from horma.tools.datos_delicados import filtrar, limpiar, tiene_dato_delicado

EN_CUALQUIER_LINEA = [
    "Lugar de nacimiento: Quito (Ecuador)", "Soy de etnia gitana", "Delegada sindical de CCOO",
    "Simpatizante de Podemos", "Testigo de Jehová", "Celiaca", "Tengo TDAH", "En tratamiento oncológico",
    "Discapacidad 33%", "Soy ecuatoriana", "Tengo 42 años y mucha energía", "33 % de discapacidad",
    "Superé un cáncer en 2019", "Miembro del comité de empresa", "Concejala de Podemos",
    "Permiso de trabajo en vigor", "Nationality: Spanish", "Date of birth: 12/03/1985",
    "Data de naixement: 12/03/1985", "Camarera | Natural de Quito | 600 000 000", "Edad: 27 años",
]
SOLO_EN_LA_CABECERA = ["Edad: 42 años", "12/03/1985", "Española", "42 años"]
SE_QUEDAN = [
    "Tengo 20 años de experiencia", "Concejala de Cultura", "Administrativa en CCOO",
    "Formación en autismo y TDAH", "Español, inglés B2", "Permiso de conducir B",
    "Certificado de manipulación, 12/03/2019", "Madrid, 12/03/2025",
]


@pytest.mark.parametrize("linea", EN_CUALQUIER_LINEA)
def test_se_quita_en_cualquier_linea(linea):
    assert filtrar(linea)[1] == [linea]


@pytest.mark.parametrize("linea", SE_QUEDAN)
def test_se_queda_tambien_en_la_cabecera(linea):
    assert not tiene_dato_delicado(linea)
    assert limpiar(f"Ana Pérez\n{linea}\n") == (f"Ana Pérez\n{linea}\n", [])


@pytest.mark.parametrize("dato", SOLO_EN_LA_CABECERA[1:])
def test_un_dato_suelto_solo_se_quita_en_la_cabecera(dato):
    cv = f"Ana Pérez\n{dato}\n\nExperiencia\n{dato}\n"
    assert limpiar(cv) == (f"Ana Pérez\n\nExperiencia\n{dato}\n", [dato])
    assert filtrar(dato) == (dato, [])   # un texto suelto no tiene cabecera


def test_tambien_bajo_datos_personales():
    cv = ("Ana\n## Experiencia\nCamarera\n## Datos personales\nEspañola · 42 años\n"
          "## Idiomas\nEspañol nativo\n")
    assert limpiar(cv)[1] == ["Española · 42 años"]


def test_un_cv_largo_se_filtra_en_menos_de_un_segundo():
    linea = "Camarera en la asociación de vecinos, atención a personas mayores y caja, 2019-2021.\n"
    cv = (linea * 340)[:28000]
    inicio = time.perf_counter()
    limpiar(cv)
    assert time.perf_counter() - inicio < 1
