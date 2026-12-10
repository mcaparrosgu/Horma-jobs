"""013, T27: «carné de manipulador» y «certificado de manipulador» son lo mismo; no se marca «no consta»."""
from horma.tools.eliminatorios import eliminatorios
from horma.tools.medir_ats import medir_ats

CV = "## Formación\n- Certificado de manipulador de alimentos, 2021."
PEDIDO = "carné de manipulador de alimentos"


def _huecos(requisito: str, fuentes: str) -> list[str]:
    return medir_ats("", {"requisitos": [requisito]}, fuentes)["ausentes_sin_origen"]


def test_certificado_respalda_carne():
    for requisito in (PEDIDO, "carnet de manipulador de alimentos"):
        assert _huecos(requisito, CV) == []


def test_sigue_marcando_lo_que_falta():
    assert _huecos("carné de carretillero", CV) == ["carné de carretillero"]
    assert _huecos("carnet de conducir", CV) == ["carnet de conducir"]
    assert _huecos(PEDIDO, "He manipulado alimentos en cocina.") == [PEDIDO]


def test_eliminatorio_con_certificado():
    class Oferta:
        requisitos = ["Imprescindible carné de manipulador de alimentos"]
        idiomas: list = []

    assert eliminatorios(Oferta(), {}, CV) == []
    assert eliminatorios(Oferta(), {}, "## Experiencia\n- Camarera.") != []
