"""Spec 013 · T12: el extractor del perfil no recorta las descripciones (RF-13.33)."""
import json
from pathlib import Path

from horma.evals import correr_set
from horma.tools.lineas_conservadas import lineas_del_cv, lineas_perdidas

RAIZ = Path(__file__).resolve().parent.parent / "evals"
CV = ("Ana\n\nEXPERIENCIA\nCamarera en Bar Sol, 2021-2024\n- Atendía 12 mesas por turno\n- Cobraba en caja\n\n"
      "FORMACIÓN\n- Curso")


def test_solo_cuentan_las_vinetas_de_la_experiencia():
    assert lineas_del_cv(CV) == ["Atendía 12 mesas por turno", "Cobraba en caja"]


def test_una_linea_recortada_se_detecta_y_la_entera_no():
    entera = {"experiencias": [{"descripcion": "Atendía 12 mesas por turno\nCobraba en caja"}]}
    recortada = {"experiencias": [{"descripcion": "Atendía mesas\nCobraba en caja"}]}
    assert lineas_perdidas([CV], entera) == []
    assert lineas_perdidas([CV], recortada) == ["Atendía 12 mesas por turno"]


def test_el_caso_del_recorte_existe_y_el_prompt_lo_exige():
    caso = RAIZ / "perfil/casos/19-descripciones-sin-recortar"
    texto = json.loads((caso / "entrada.json").read_text(encoding="utf-8"))["cvs"][0]["texto"]
    assert len(lineas_del_cv(texto)) == 5
    prompt = (RAIZ.parent / "horma/agents/extractor_perfil/prompt.md").read_text(encoding="utf-8")
    assert "CADA línea o viñeta" in prompt


def test_el_set_perfil_mide_las_lineas_y_pasa_en_simulado():
    r = correr_set("perfil", raiz=RAIZ, simulado=True)
    assert "lineas_conservadas" in r["campos"] and r["campos"]["lineas_conservadas"] == 1.0
    assert r["aprobado"]
