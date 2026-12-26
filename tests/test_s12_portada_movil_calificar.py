"""Arreglo a 390 px: sin «Calificar todas» cuando no hay perfil."""

from pathlib import Path

ESTATICOS = Path(__file__).parent.parent / "horma" / "web" / "static"


def test_sin_perfil_no_se_ofrece_calificar_todas():
    js = (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")
    assert '|| !$("sin-perfil").hidden' in js
    assert '"contador", "calificar-todas"]' in js
