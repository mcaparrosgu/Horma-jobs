"""Spec 013 · T08: eliminatorios con código, sin modelo (RF-13.21 a RF-13.23)."""
from types import SimpleNamespace

from horma.tools.eliminatorios import eliminatorios, sin_eliminatorios

CV = "# Ana\n## Experiencia\nCamarera · Bar Sol · 2020-2022\n"


def _oferta(*requisitos, idiomas=()):
    return SimpleNamespace(requisitos=list(requisitos), idiomas=list(idiomas))


def test_ingles_c1_sin_ingles_en_el_perfil_es_eliminatorio():
    e = eliminatorios(_oferta("Inglés C1"), {"idiomas": []}, CV)
    assert [x["tipo"] for x in e] == ["falta"]
    assert e[0]["mensaje"] == "Suele ser eliminatorio: la oferta pide inglés C1 y no consta en tu perfil."


def test_con_el_nivel_suficiente_no_lo_es_y_con_menos_si():
    perfil = {"idiomas": [{"idioma": "inglés", "nivel": "B2"}]}
    assert eliminatorios(_oferta("Inglés B2"), perfil, CV) == []
    assert len(eliminatorios(_oferta("Inglés C1"), perfil, CV)) == 1


def test_imprescindible_carne_b_sin_carne_es_eliminatorio_y_con_carne_no():
    assert len(eliminatorios(_oferta("Imprescindible carné B"), {}, CV)) == 1
    assert eliminatorios(_oferta("Imprescindible carné B"), {}, CV + "Carné B\n") == []


def test_el_permiso_de_trabajo_sale_siempre_con_horma_no_lo_sabe():
    perfil = {"otros": [{"valor": "Permiso de trabajo en España"}]}
    e = eliminatorios(_oferta("Permiso de trabajo en España"), perfil, CV)
    assert e[0]["tipo"] == "confirmar" and "Horma no lo sabe" in e[0]["mensaje"]


def test_un_requisito_corriente_no_es_eliminatorio():
    assert eliminatorios(_oferta("Saber manejar el TPV", "Buen trato"), {}, CV) == []


def test_no_consta_no_repite_los_eliminatorios():
    elim = eliminatorios(_oferta("Inglés C1"), {}, CV)
    huecos = [{"requisito": "Inglés C1", "propuesta": "x"}, {"requisito": "Barista", "propuesta": "y"}]
    assert [h["requisito"] for h in sin_eliminatorios(huecos, elim)] == ["Barista"]
