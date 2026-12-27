"""El navegador pide /favicon.ico en la raíz: tiene que existir, sin sesión."""

import json
import re
from pathlib import Path

ICO = Path(__file__).parent.parent / "horma" / "web" / "static" / "iconos" / "favicon.ico"


def test_favicon_es_un_ico_y_se_sirve_en_la_raiz():
    assert ICO.read_bytes()[:4] == b"\x00\x00\x01\x00"
    main = (Path(__file__).parent.parent / "horma" / "web" / "main.py").read_text(encoding="utf-8")
    assert '@app.get("/favicon.ico"' in main


def test_los_iconos_llevan_version_y_es_la_misma_en_todas_partes():
    """Sin versión, el navegador y la app instalada siguen con el icono antiguo (RF-21.1b)."""
    estaticos = ICO.parent.parent
    manifiesto = json.loads((estaticos / "manifest.webmanifest").read_text(encoding="utf-8"))
    versiones = {i["src"].partition("?v=")[2] for i in manifiesto["icons"]}
    assert len(versiones) == 1 and "" not in versiones
    v = versiones.pop()
    svg = f'<link rel="icon" href="/static/iconos/icono.svg?v={v}" type="image/svg+xml" sizes="any">'
    iphone = f'<link rel="apple-touch-icon" href="/static/iconos/apple-touch-icon.png?v={v}">'
    for html in estaticos.glob("*.html"):
        if html.name == "offline.html":
            continue
        t = html.read_text(encoding="utf-8")
        assert svg in t and t.count('rel="icon"') == 1, html.name
        assert iphone in t, html.name
    sw = (estaticos / "sw.js").read_text(encoding="utf-8")
    assert re.findall(r"icono-192\.png[^\"]*", sw) == [f"icono-192.png?v={v}"]


def test_el_icono_es_vectorial_y_el_ico_trae_cada_tamano_dibujado():
    """Sin pixelar (RF-21.1b): SVG en la pestaña y en la app; el .ico, para quien no lo admite."""
    from PIL import Image

    marca = re.search(r' d="([^"]+)"', (ICO.parent / "marca.svg").read_text(encoding="utf-8"))[1]
    for nombre in ("icono.svg", "icono-app.svg"):
        svg = (ICO.parent / nombre).read_text(encoding="utf-8")
        assert marca in svg and "#2BDFE1" in svg and "#FBFBFB" in svg and "<image" not in svg, nombre
    manifiesto = json.loads((ICO.parent.parent / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert [i["sizes"] for i in manifiesto["icons"] if i["type"] == "image/svg+xml"] == ["any"]
    assert {(n, n) for n in (16, 24, 32, 48, 64, 128, 256)} == Image.open(ICO).info["sizes"]
