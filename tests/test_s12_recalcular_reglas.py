"""Spec 012 · RF-12.35 (11 y 12) y RF-12.37: recalcular sin modelo aplica las mismas reglas que puntuar."""
from types import SimpleNamespace

import pytest

from horma.schemas.preferencias import Preferencias
from horma.web.services import recalcular_notas as R


@pytest.mark.parametrize("titulo, modelo, relacion, nota", [
    ("Gestor de siniestros", 80, "mismo_puesto", 29),   # cargo que ni ha tenido ni busca: máximo 29
    ("Fontanero / Camarero", 5, "otro_oficio", 30),     # título mixto con un puesto que busca: mínimo 30
])
def test_recalcular_aplica_titulo_mixto_y_cargo_ajeno(monkeypatch, titulo, modelo, relacion, nota):
    perfil = SimpleNamespace(taxonomia=None, experiencias=[SimpleNamespace(puesto="Camarero")],
                             model_dump=lambda **_: {})
    fila = {"oferta_id": 1, "perfil_version": 1, "nota": nota, "nota_modelo": modelo,
            "marcas": [], "relacion": relacion, "explicacion": "",
            "titulo": titulo, "requisitos": [], "familia": None, "nivel": None}
    cambios = []
    monkeypatch.setattr(R.perfiles, "vigente", lambda s: {"x": 1})
    monkeypatch.setattr(R.perfiles, "perfil_modelo", lambda v: perfil)
    monkeypatch.setattr(R.perfiles, "preferencias", lambda s: Preferencias(puestos=["Camarero"]))
    monkeypatch.setattr(R.matches, "recalculables", lambda s: [fila])
    monkeypatch.setattr(R.matches, "cambiar_nota", lambda s, o, v, n, e: cambios.append(n))

    R.recalcular(None)

    assert cambios == []  # la nota guardada al puntuar ya es la buena
