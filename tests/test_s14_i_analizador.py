"""Spec 014, bloque I (T60; RF-14.40): el analizador da la jornada aparte del contrato."""
import pytest
from sqlalchemy import text

from horma.schemas.oferta import OfertaExtraida
from horma.tools.normalizar_oferta import normalizar_oferta
from horma.tools.origen_oferta import DE_LA_FUENTE, con_origen
from horma.web.repositories import ofertas as repo


def _o(**campos):
    return OfertaExtraida(titulo="Camarera", **campos)


def test_la_jornada_del_analizador_vale_aunque_el_contrato_no_la_diga():
    n = normalizar_oferta(_o(contrato="indefinido", jornada="parcial"))
    assert (n.tipo_contrato, n.jornada) == ("indefinido", "parcial")


@pytest.mark.parametrize("linea", ["Jornada completa", "Full-time", "Media jornada", "A tiempo parcial"])
def test_con_origen_conserva_la_jornada_que_el_texto_dice(linea):
    limpia, origenes = con_origen(f"Camarera\n{linea}", _o(jornada="completa"))
    assert limpia.jornada == "completa" and ("jornada", linea) in origenes


def test_con_origen_descarta_la_jornada_que_el_texto_no_dice():
    limpia, origenes = con_origen("Camarera\nTurnos rotativos", _o(jornada="completa"))
    assert limpia.jornada is None and not [x for x in origenes if x[0] == "jornada"]


def test_la_jornada_de_la_fuente_gana_a_la_del_analizador():
    limpia, origenes = con_origen("Camarera\nJornada completa", _o(jornada="completa"),
                                  {"jornada": "parcial"})
    assert limpia.jornada == "parcial" and ("jornada", DE_LA_FUENTE) in origenes


@pytest.mark.bd
def test_la_jornada_guardada_llega_al_flujo_y_a_la_linea_de_condiciones(motor_migrador, bd_limpia):
    with motor_migrador.begin() as c:
        i = c.execute(text("insert into ofertas (texto_crudo, estado, titulo, jornada, fantasma, fraude) "
                           "values ('t', 'procesada', 'Camarera', 'parcial', false, false) "
                           "returning id")).scalar_one()
        assert repo.completas(c, [i])[i].jornada == "parcial"
        assert repo.para_procesar(c, i)["de_fuente"] == {"jornada": "parcial"}
