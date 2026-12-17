"""Fase 5 · T22: juez ampliado (RF-5.4b, RF-5.7b, RF-5.7d)."""
import re
from pathlib import Path

import pytest

from horma.agents.juez_candidatura.schemas import (
    EntradaJuezCandidatura,
    SalidaJuezCandidatura,
    sin_carta,
)
from horma.schemas.candidatura import TEXTOS_PROBLEMA, Problema, aviso_de_problema

pytestmark = pytest.mark.usefixtures("limites_reales")

# --- esquemas ----------------------------------------------------------------------------------
def test_los_dos_tipos_nuevos_existen_y_tienen_texto_en_llano():
    for tipo in ("incoherente", "suena_a_ia"):
        p = Problema(documento="cv", tipo=tipo, frase="x", motivo="y")
        assert aviso_de_problema(p).mensaje == TEXTOS_PROBLEMA[tipo]


def test_el_juez_acepta_solo_el_cv_sin_carta_ni_oferta():
    e = EntradaJuezCandidatura(cv="## Experiencia\nx", cv_maestro="m")
    assert e.carta == "" and e.oferta is None and e.cv_base == ""


def test_sin_carta_el_veredicto_de_la_carta_es_aprobado():
    s = SalidaJuezCandidatura.model_validate({
        "veredicto_cv": "aprobado", "veredicto_carta": "corregir",
        "problemas": [{"documento": "carta", "tipo": "suena_a_ia", "frase": "x", "motivo": "y"}]})
    limpia = sin_carta(s)
    assert (limpia.veredicto_cv, limpia.veredicto_carta, limpia.problemas) == ("aprobado", "aprobado", [])


def test_el_prompt_del_juez_explica_los_tipos_nuevos_y_el_caso_sin_carta():
    prompt = Path("horma/agents/juez_candidatura/prompt.md").read_text(encoding="utf-8")
    assert "`incoherente`" in prompt and "`suena_a_ia`" in prompt and "llega vacía" in prompt


# --- RF-5.7d: ningún detector externo ------------------------------------------------------------
def test_ninguna_llamada_sale_a_un_detector_de_ia_externo():
    detectores = re.compile(r"gptzero|originality\.ai|copyleaks|zerogpt|turnitin|sapling\.ai|winston\s?ai|"
                            r"contentatscale|crossplag|writer\.com/ai-content-detector", re.IGNORECASE)
    for ruta in Path("horma").rglob("*"):
        if ruta.suffix in {".py", ".json", ".md"} and ruta.is_file():
            assert not detectores.search(ruta.read_text(encoding="utf-8")), ruta
