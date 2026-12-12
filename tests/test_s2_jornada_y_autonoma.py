"""D-325 (jornada fuera de «Tipo de contrato») y D-323 («Autónoma o freelance»)."""
from horma.schemas.filtros import CONTRATOS_ELEGIBLES
from horma.schemas.oferta import OfertaExtraida
from horma.schemas.preferencias import Preferencias
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.evaluar_condiciones import faltas
from horma.tools.normalizar_oferta import normalizar_oferta


def _oferta(contrato):
    return OfertaExtraida(titulo="Camarera", contrato=contrato)


def test_la_jornada_no_se_puede_elegir_y_lo_guardado_se_ignora():
    assert not {"jornada_completa", "media_jornada"} & set(CONTRATOS_ELEGIBLES)
    prefs = Preferencias(contratos=["jornada_completa", "indefinido", "media_jornada"])
    assert prefs.contratos == ["indefinido"]


def test_una_oferta_que_solo_dice_la_jornada_no_dice_el_contrato():
    prefs = Preferencias(contratos=["indefinido"])
    assert faltas(_oferta("Media jornada"), prefs) == ["No dice el tipo de contrato"]
    sql = buscar_ofertas(prefs, None).sql
    assert "jornada_completa" in sql and "media_jornada" in sql


def test_mas_formas_de_trabajo_por_cuenta_propia():
    for texto in ("Por cuenta propia", "Contrato mercantil", "Colaboración mercantil", "B2B"):
        assert normalizar_oferta(_oferta(texto)).tipo_contrato == "freelance", texto
