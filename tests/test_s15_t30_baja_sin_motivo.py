"""015, T30 (D-333): «estar de baja» sin motivo también sale, de la entrevista y del CV."""
import pytest

from horma.flows.perfilar import _periodos_del_texto
from horma.tools.datos_delicados import cubrir_bajas, filtrar


@pytest.mark.parametrize("frase", [
    "He estado de baja.", "En 2023 estuve de baja y luego volví a la barra.", "Estoy de baja ahora mismo.",
    "Estuve casi un año de baja.", "Cuando estaba de baja hice un curso.", "Cogí la baja en marzo.",
    "Volví de la baja con jornada reducida.", "Me dieron la baja.", "Tuve que estar de baja.",
    "He estado de baja laboral."])
def test_en_la_entrevista_se_quita(frase):
    assert filtrar(frase, contado=True) == ("", [frase])


@pytest.mark.parametrize("frase", [
    "Sustituí a una compañera que estaba de baja.", "Gestionaba las bajas del equipo.",
    "Estuve revisando las solicitudes de baja.", "Di de baja a varios clientes.",
    "Estuve en la sección de baja tensión.", "Los precios estaban de baja temporada."])
def test_en_la_entrevista_el_trabajo_se_queda(frase):
    assert filtrar(frase, contado=True) == (frase, [])


@pytest.mark.parametrize("linea, esperada", [
    ("Estuve de baja en 2020", "Periodo cubierto en 2020"),
    ("2019-2020: he estado de baja", "2019-2020: Periodo cubierto"),
    ("Estuve un año de baja (2019-2020)", "Periodo cubierto (2019-2020)"),
    ("De baja desde 2019 hasta 2020", "Periodo cubierto desde 2019 hasta 2020"),
    ("- Periodo de baja, 2021", "- Periodo cubierto, 2021"),
    ("Estuve un año de baja por depresión, 2020", "Periodo cubierto, 2020"),
])
def test_en_el_cv_pasa_a_periodo_cubierto(linea, esperada):
    assert cubrir_bajas(linea) == esperada


@pytest.mark.parametrize("linea", [
    "Dependienta, 2018-2019. Sustituí a quien estaba de baja",
    "Cubrí los turnos de una compañera que había estado de baja",
    "Tramité las solicitudes de baja, 2020",
    "Estuve en la sección de baja tensión",
])
def test_en_el_cv_el_trabajo_no_se_toca(linea):
    assert cubrir_bajas(linea) == linea


def test_las_fechas_quedan_como_periodo_cubierto():
    texto = cubrir_bajas("Estuve de baja, 2019-2020")
    assert _periodos_del_texto(texto) == [{"inicio": "2019", "fin": "2020"}]
