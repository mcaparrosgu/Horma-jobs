"""015, T23 (D-322): al subir un CV, «baja por …» pasa a «Periodo cubierto»; el motivo no se guarda."""
import pytest

from horma.flows.perfilar import _periodos_del_texto
from horma.tools.datos_delicados import cubrir_bajas, filtrar


@pytest.mark.parametrize("linea, esperada", [
    ("Baja por enfermedad, 2019-2020", "Periodo cubierto, 2019-2020"),
    ("- Baja por ansiedad (2019 - 2020)", "- Periodo cubierto (2019 - 2020)"),
    ("2019-2020: baja por una operación de rodilla", "2019-2020: Periodo cubierto"),
    ("Baja laboral por depresión desde marzo de 2019", "Periodo cubierto desde marzo de 2019"),
    ("Camarera. Estuve de baja por un ictus en 2020", "Camarera. Periodo cubierto en 2020"),
    ("Baja médica 2019-2020", "Periodo cubierto 2019-2020"),
    ("Baja de maternidad, 2021", "Periodo cubierto, 2021"),
    ("Luego pasé por una baja por depresión, 2020", "Luego pasé por una Periodo cubierto, 2020"),
])
def test_el_motivo_desaparece_y_queda_el_resto(linea, esperada):
    assert cubrir_bajas(linea) == esperada
    assert filtrar(cubrir_bajas(linea))[1] == []


@pytest.mark.parametrize("linea", [
    "Gestión de altas y bajas por enfermedad de 40 empleados",
    "Reduje la tasa de baja por impago un 20 %",
    "Limpieza de planta baja por las mañanas",
])
def test_lo_que_es_trabajo_no_se_toca(linea):
    assert cubrir_bajas(linea) == linea


def test_perfilar_apunta_las_fechas_como_periodo_cubierto():
    texto = ("Periodo cubierto, 2019-2020\nPeriodo cubierto (marzo de 2021 - 06/2022)\n"
             "Periodo cubierto desde 2023 hasta la actualidad\nPeriodo cubierto")
    assert _periodos_del_texto(texto) == [
        {"inicio": "2019", "fin": "2020"}, {"inicio": "2021-03", "fin": "2022-06"},
        {"inicio": "2023", "fin": "actual"}]


@pytest.mark.parametrize("linea", ["Estuve de baja por ansiedad", "Baja por depresión",
                                   "He estado de baja por un problema de espalda"])
def test_el_motivo_sale_tambien_cuando_siguen_mas_lineas(linea):
    """En un CV entero la línea no es la última: el final de línea también cierra el motivo."""
    solo = cubrir_bajas(linea)
    for salto in ("\n", "\r\n"):
        assert cubrir_bajas(f"{linea}{salto}Camarera en Bar Sol") == f"{solo}{salto}Camarera en Bar Sol"
