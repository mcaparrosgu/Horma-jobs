"""Spec 014 · T18 (RF-14.14): texto de un lugar → códigos del INE, sin red."""
import pytest

from horma.tools import lugar


def codigos(texto, pais=None):
    r = lugar.reconocer(texto, pais)
    return r.municipio, r.provincia, r.comunidad, r.espana


def test_un_municipio_da_su_provincia_y_su_comunidad():
    assert codigos("Alcobendas") == ("28006", "28", "13", True)


@pytest.mark.parametrize("texto", ["Bizkaia", "Vizcaya", "Provincia de Vizcaya", "Bizkaia, España"])
def test_las_dos_formas_de_un_nombre_valen_lo_mismo(texto):
    assert codigos(texto) == (None, "48", "16", True)


@pytest.mark.parametrize("texto, esperado", [
    ("Madrid", ("28079", "28", "13", True)),  # la capital, no solo la provincia
    ("Comunidad de Madrid", (None, None, "13", True)),
    ("Alcobendas (Madrid), España", ("28006", "28", "13", True)),
    ("28108 Alcobendas, Spain", ("28006", "28", "13", True)),
    ("L'Hospitalet de Llobregat", ("08101", "08", "09", True)),
    ("A Coruña", ("15030", "15", "12", True)),
    ("Donostia / San Sebastián", ("20069", "20", "16", True)),
    ("Illes Balears", (None, "07", "04", True)),
    ("Spain", (None, None, None, True)),
    ("Remote - Spain", (None, None, None, True)),
    ("Valencia, ES", ("46250", "46", "10", True)),
])
def test_formas_habituales(texto, esperado):
    assert codigos(texto) == esperado


@pytest.mark.parametrize("texto", ["", "Planta 3, oficina central", "Berlin", "Guadalajara, Mexico",
                                   "Córdoba, Argentina"])
def test_lo_que_no_es_un_lugar_de_espana_queda_sin_codigos(texto):
    assert codigos(texto)[:3] == (None, None, None) and not lugar.reconocer(texto).espana


def test_el_pais_de_la_fuente_manda():
    assert lugar.reconocer("Santiago", "CL").espana is False
    assert lugar.reconocer("Polígono norte", "ES").espana is True


def test_un_nombre_repetido_no_se_adivina():
    r = lugar.reconocer("Sada")  # hay uno en A Coruña y otro en Navarra
    assert (r.municipio, r.provincia, r.comunidad, r.espana) == (None, None, None, True)
    assert lugar.reconocer("Sada, Navarra").provincia == "31"
