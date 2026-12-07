"""Spec 013 · T19 (RF-13.28): editor con formato. La conversión entre Markdown y bloques corre en node
(sin DOM); el resto (barra, pegado, teclas) se comprueba en el código y en el navegador."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
node = pytest.mark.skipif(shutil.which("node") is None, reason="necesita node")

CV = ("# Ana Pérez\n## Experiencia\n**Camarera de sala** · Bar Sol · 2020-2023\n"
      "- Atendía **40 mesas** al día\n- Cobraba en caja\n\n## Idiomas\nInglés B2 · ñandú")
CARTA = "Estimada Ana:\n\nMe interesa el puesto. Un *asterisco* y ** sueltos.\n\nUn saludo,\nMar"


def _node(cuerpo: str):
    guion = (f'const e = require({json.dumps(str(ESTATICOS / "editor.js"))});\n{cuerpo}\n')
    r = subprocess.run(["node", "-e", guion], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@node
def test_el_markdown_del_cv_vuelve_igual_y_se_reconocen_negrita_lista_y_titulo():
    r = _node(f"const b = e.mdABloques({json.dumps(CV)}, 'cv');"
              f"console.log(JSON.stringify({{md: e.bloquesAMd(b, 'cv'), tipos: b.map((x) => x.tipo)}}));")
    assert r["md"] == CV
    assert r["tipos"][:5] == ["h1", "h2", "p", "li", "li"] and "p" in r["tipos"][5:]


@node
def test_la_carta_son_solo_parrafos_y_vuelve_igual_con_sus_asteriscos():
    r = _node(f"const b = e.mdABloques({json.dumps(CARTA)}, 'carta');"
              f"console.log(JSON.stringify({{md: e.bloquesAMd(b, 'carta'),"
              f" tipos: [...new Set(b.map((x) => x.tipo))],"
              f" negritas: b.some((x) => x.partes.some((p) => p.b))}}));")
    assert r == {"md": CARTA, "tipos": ["p"], "negritas": False}


@node
def test_una_negrita_con_espacios_dentro_da_markdown_valido():
    r = _node("console.log(JSON.stringify(e.inlineAMd([{t: 'hola ', b: false}, {t: ' fuerte ', b: true}, "
              "{t: 'x', b: false}])));")
    assert r == "hola  **fuerte** x"


def test_el_editor_pega_sin_formato_y_la_carta_no_ofrece_negrita():
    js = (ESTATICOS / "editor.js").read_text(encoding="utf-8")
    assert 'getData("text/plain")' in js and 'insertText' in js and "preventDefault" in js
    assert 'if (tipo !== "carta")' in js            # la barra (negrita, lista, título) no sale en la carta
    assert 'k === "b" && tipo === "carta"' in js    # ni Ctrl+B
    candidatura = (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")
    assert "editorConFormato" in candidatura and "textarea" not in candidatura
    assert "/static/editor.js" in (ESTATICOS / "candidatura.html").read_text(encoding="utf-8")
