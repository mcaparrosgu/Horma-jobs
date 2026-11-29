"""«Todas» en «Mostrar» (RF-11.34) y la explicación en motivos (RF-12.18, 29-nov)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from horma.schemas.match import Match, con_frase_de_franja, en_motivos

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


def test_la_frase_de_franja_va_en_su_linea_y_se_conserva_al_validar():
    texto = con_frase_de_franja(80, "Uno consta.\nDos no consta.")
    assert texto == "Te la recomendamos por esto.\nUno consta.\nDos no consta."
    assert _match(texto).explicacion == texto


@pytest.mark.parametrize("texto", ["Solo un motivo.", "Uno.\nDos.\nTres.\nCuatro."])
def test_ni_uno_ni_cuatro_motivos(texto):
    with pytest.raises(ValueError):
        _match(texto)


def test_todas_es_la_primera_y_no_trae_descartadas():
    src = (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")
    assert 'const ESTADOS_VISTA = [["todas", "Todas"], ["nuevas", "Nuevas"]' in src
    assert 'estado: "nuevas"' in src   # sigue por defecto
    node = shutil.which("node")
    if not node:
        pytest.skip("node no disponible")
    fn = "".join(re.search(rf"function {n}\(.*?\n\}}", src, re.S).group(0) for n in ("estadoDe", "enVista"))
    codigo = fn + """
let vista = { estado: "todas" };
const todas = [{ id: 1 }, { id: 2, candidatura: { id: 9 } }, { id: 3, descartada: true }];
console.log(JSON.stringify(todas.filter((o) => enVista(o)).map((o) => o.id)));"""
    salida = subprocess.run([node, "-e", codigo], capture_output=True, text=True, check=True).stdout
    assert json.loads(salida) == [1, 2]
