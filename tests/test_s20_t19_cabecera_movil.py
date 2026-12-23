"""Spec 020, T19 (RF-20.27), con los cambios de la 021: la cabecera sin menú va fija y la de usuario, con el menú
abajo (RF-21.12); por debajo de 500 px de alto no va nada fijo. Las capturas, en `capturas.js`."""
import re
from pathlib import Path

ESTILO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static" / "estilo.css"
CSS = ESTILO.read_text(encoding="utf-8")


def _bloque(inicio: str) -> str:
    i = CSS.index(inicio)
    j = CSS.index("\n}\n", i)
    return CSS[i:j]


def test_sin_menu_la_cabecera_va_fija_y_con_menu_no():
    movil = _bloque("@media (max-width: 900px){\n  html{ scroll-padding-top")
    assert ".cabecera:not(.cabecera-admin){ padding: 4px var(--pad-page-m) 0; min-height: 0; }" in movil
    assert ".cabecera:not(.con-menu){ position: sticky;" in movil
    assert "html:has(.con-menu){ scroll-padding-top: 0; }" in movil   # con menú, la barra va abajo (RF-21.12)
    assert "html:has(.cabecera-admin){ scroll-padding-top: 160px; }" in movil   # la de admin, como antes


def test_con_poca_altura_la_cabecera_no_va_fija():
    bajo = _bloque("@media (max-height: 500px){")
    assert ".cabecera{ position: static; }" in bajo and "html{ scroll-padding-top: 0; }" in bajo
