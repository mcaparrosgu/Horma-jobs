"""«Todas» en «Mostrar» (RF-11.34) y la explicación en motivos (RF-12.18, 29-nov)."""
from pathlib import Path

import pytest

from horma.schemas.match import Match, en_motivos

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _match(explicacion):
    return Match(oferta_id=1, nota=80, condiciones="medio", explicacion=explicacion)


@pytest.mark.parametrize("texto", [
    "Fuiste camarera de 2018 a 2024.\nNo consta inglés.",
    "- Fuiste camarera de 2018 a 2024.\n\n- No consta inglés.\n",
    "Fuiste camarera de 2018 a 2024. No consta inglés.",
])
def test_la_explicacion_queda_con_un_motivo_por_linea(texto):
    assert _match(texto).explicacion == "Fuiste camarera de 2018 a 2024.\nNo consta inglés."


def test_las_siglas_no_parten_un_motivo():
    assert en_motivos("Trabajaste en RR. HH. dos años. No consta inglés.")[-1] == "No consta inglés."


def test_la_frase_de_franja_de_antes_no_se_conserva_al_validar():
    texto = "Te la recomendamos por esto.\nUno consta.\nDos no consta."
    assert _match(texto).explicacion == "Uno consta.\nDos no consta."


@pytest.mark.parametrize("texto", ["Solo un motivo.", "Uno.\nDos.\nTres.\nCuatro."])
def test_ni_uno_ni_cuatro_motivos(texto):
    with pytest.raises(ValueError):
        _match(texto)
