"""Spec 020, T09 (RF-20.6, RF-20.8 a RF-20.10, RF-20.16): el menú de apartados y la vista al entrar."""
import re
from pathlib import Path

from tests.test_s16_t06_dictado import _js

ESTATICO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _html() -> str:
    return (ESTATICO / "perfil.html").read_text(encoding="utf-8")


def _css() -> str:
    return (ESTATICO / "estilo.css").read_text(encoding="utf-8")


def test_perfil_tiene_cinco_vistas_en_su_orden_y_cada_una_su_seccion():
    js = _js("perfil.js")
    trozo = js.split("const VISTAS")[1].split("const contadores")[0]
    orden = re.findall(r'\["([a-z-]+)", "[^"]+", "[^"]*"\]', trozo)
    assert orden == ["por-hacer", "tu-perfil", "documentos", "como-escribes", "entrevista"]
    for clave in orden:
        assert f'data-vista="{clave}"' in _html()


def test_el_menu_marca_la_vista_activa_y_los_contadores_a_cero_no_se_ven():
    js = _js("perfil.js")
    assert 'a.setAttribute("aria-current", "page")' in js
    assert "if (n) {" in js
    assert 'nodo("span", ` ${palabra}`, "solo-lector")' in js   # «4 pendientes» al lector
    assert 'nav id="menu-perfil"' in _html() and 'aria-label="Apartados de Perfil"' in _html()


def test_la_vista_de_entrada_es_por_hacer_con_tareas_o_en_el_movil_y_tu_perfil_sin_ellas():
    js = _js("perfil.js")
    assert 'esMovil.matches || contadores["por-hacer"] ? "por-hacer" : "tu-perfil"' in js
    assert 'window.matchMedia("(max-width: 900px)")' in js


def test_el_boton_de_atras_vuelve_a_la_vista_anterior_y_cada_vista_tiene_su_direccion():
    js = _js("perfil.js")
    assert 'history.pushState({}, "", `/perfil/${clave}`)' in js
    assert 'window.addEventListener("popstate", () => mostrarVista(false))' in js
    assert "/^\\/perfil\\/([^/]+)\\/?$/" in js


def test_en_el_movil_cada_vista_lleva_volver_a_perfil_y_el_menu_solo_cuatro_filas():
    assert "← Perfil" in _html()
    css = _css()
    assert 'body:not(.perfil-raiz) .volver-perfil{ display: inline-flex' in css
    assert '.menu-apartados a[data-enlace="por-hacer"]{ display: none; }' in css
    assert "body:not(.perfil-raiz) .menu-apartados{ display: none; }" in css


def test_en_el_escritorio_el_menu_va_a_la_izquierda_con_enlaces_de_44_px_y_linea_de_3_px():
    css = _css()
    assert "grid-template-columns: 14rem minmax(0, 1fr)" in css
    regla = css.split(".menu-apartados a{")[1].split("}")[0]
    assert "min-height: var(--tap)" in regla and "border-left: 3px solid transparent" in regla
    activa = css.split('.menu-apartados a[aria-current="page"]{')[1].split("}")[0]
    assert "font-weight: 700" in activa and "border-left-color: var(--accent-strong)" in activa


def test_corregir_lleva_a_la_vista_del_dato():
    js = _js("perfil.js")
    assert 'irAVista("tu-perfil", { foco: false })' in js and 'irAVista("documentos", { foco: false })' in js
