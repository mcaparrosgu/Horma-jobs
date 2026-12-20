"""Spec 020, T19 (RF-20.27): por debajo de 900 px la cabecera de la usuaria tiene dos filas (marca y pestañas,
unos 100 px) y `scroll-padding-top` a su alto; por debajo de 500 px de alto no va fija. Las capturas, en
`capturas.js`."""
import re
from pathlib import Path

ESTILO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static" / "estilo.css"
CSS = ESTILO.read_text(encoding="utf-8")


def _bloque(inicio: str) -> str:
    i = CSS.index(inicio)
    j = CSS.index("\n}\n", i)
    return CSS[i:j]


def test_la_cabecera_del_movil_son_dos_filas_y_el_foco_no_queda_debajo():
    movil = _bloque("@media (max-width: 900px){\n  html{ scroll-padding-top")
    assert ".cabecera:not(.cabecera-admin){ padding: 4px var(--pad-page-m) 0; min-height: 0; }" in movil
    px = int(re.search(r"html\{ scroll-padding-top: (\d+)px; \}", movil).group(1))
    assert 100 <= px <= 120          # el alto de la cabecera (unos 100 px) y un respiro
    assert "html:has(.cabecera-admin){ scroll-padding-top: 160px; }" in movil   # la de admin, como antes


def test_con_poca_altura_la_cabecera_no_va_fija():
    bajo = _bloque("@media (max-height: 500px){")
    assert ".cabecera{ position: static; }" in bajo and "html{ scroll-padding-top: 0; }" in bajo
