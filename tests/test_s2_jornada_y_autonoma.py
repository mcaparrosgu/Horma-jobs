"""D-325 (jornada fuera de «Tipo de contrato») y D-323 («Autónoma o freelance»)."""
from horma.schemas.filtros import CONTRATOS
from horma.schemas.oferta import OfertaExtraida
from horma.schemas.preferencias import Preferencias
from horma.tools.evaluar_condiciones import faltas
from horma.tools.normalizar_oferta import normalizar_oferta


def _oferta(contrato):
    return OfertaExtraida(titulo="Camarera", contrato=contrato)


def test_la_jornada_no_es_un_contrato_que_se_pueda_elegir():
    assert not {"jornada_completa", "media_jornada"} & set(CONTRATOS)


def test_una_oferta_que_solo_dice_la_jornada_no_dice_el_contrato():
    prefs = Preferencias(contratos=["indefinido"])
    assert faltas(_oferta("Media jornada"), prefs) == ["No dice el tipo de contrato"]


def test_mas_formas_de_trabajo_por_cuenta_propia():
    for texto in ("Por cuenta propia", "Contrato mercantil", "Colaboración mercantil", "B2B"):
        assert normalizar_oferta(_oferta(texto)).tipo_contrato == "freelance", texto
