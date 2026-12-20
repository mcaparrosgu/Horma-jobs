"""Spec 020, T13 (RF-20.14): «Cómo escribes» es la de hoy, en su vista."""
from pathlib import Path

from tests.test_s16_t06_dictado import _js

ESTATICO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def test_como_escribes_conserva_sus_controles_en_su_vista_y_no_queda_vacia():
    html = (ESTATICO / "perfil.html").read_text(encoding="utf-8")
    vista = html.split('data-vista="como-escribes"')[1].split('data-vista="entrevista"')[0]
    for ident in ("estilo-estado", "estilo-guia", "estilo-editar", "estilo-reanalizar", "sin-estilo"):
        assert f'id="{ident}"' in vista
    assert '$("sin-estilo").hidden = !$("estilo").hidden' in _js("perfil.js")
