"""Spec 013, T25: buscador de texto en Ofertas y en Candidaturas (cliente, sin migración)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parents[1] / "horma" / "web" / "static"


def leer(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _coincide_en_node(consulta, campos):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    js = leer("comun.js")
    fn = re.search(r"function coincideBusqueda\(.*?\n\}\n", js, re.S).group(0)
    llamada = f"coincideBusqueda({json.dumps(consulta)}, {json.dumps(campos)})"
    salida = subprocess.run([node, "-e", fn + f"console.log(JSON.stringify({llamada}))"],
                            capture_output=True, text=True, check=True).stdout
    return json.loads(salida)


@pytest.mark.parametrize("pagina", ["ofertas", "candidaturas"])
def test_cada_pantalla_lleva_su_buscador_con_etiqueta(pagina):
    html = leer(f"{pagina}.html")
    assert 'id="busqueda"' in html and 'type="search"' in html
    # En Ofertas va en una sola fila (spec 021, RF-21.25): el nombre lo da `aria-label`.
    assert re.search(r'<label[^>]*>\s*Buscar|<input id="busqueda"[^>]*aria-label="Buscar"', html)
    assert "busqueda" in leer(f"{pagina}.js")


def test_la_busqueda_ignora_mayusculas_y_tildes_y_pide_todas_las_palabras():
    assert _coincide_en_node("CAMARERA", ["Camarera de sala", "Bar Sol"]) is True
    assert _coincide_en_node("cafeteria", ["Ayudante", "Cafetería Sol"]) is True
    assert _coincide_en_node("camarera sol", ["Camarera de sala", "Bar Sol"]) is True
    assert _coincide_en_node("camarera luna", ["Camarera de sala", "Bar Sol"]) is False
    assert _coincide_en_node("  ", ["x"]) is True
    assert _coincide_en_node("x", [None, ""]) is False
