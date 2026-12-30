"""Spec 021, T02 (RF-21.10 a 21.16): menú flotante de cinco destinos y la página de la entrevista."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import IdentidadFalsa, _candidatura, _oferta, _perfil, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
DESTINOS = [("Ofertas", "/ofertas"), ("Candidaturas", "/candidaturas"), ("Entrevista", "/entrevista"),
            ("Perfil", "/perfil"), ("Cuenta", "/cuenta")]
CON_MENU = ("ofertas.html", "candidaturas.html", "candidatura.html", "perfil.html", "configuracion.html",
            "entrevista.html", "envio-automatico.html", "alertas-empleo.html")


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _media(css: str, inicio: str) -> str:
    i = css.index(inicio)
    return css[i:css.index("\n}\n", i)]


def test_cinco_destinos_en_orden_con_icono_y_nombre():
    js = _leer("comun.js")
    lista = js[js.index("const PESTANAS"):js.index("];", js.index("const PESTANAS"))]
    assert re.findall(r'\["([^"]+)", "([^"]+)", "[a-z]+"\]', lista) == DESTINOS
    assert 'a.setAttribute("aria-current", "page")' in js
    assert 'a.append(icono(dibujo), nodo("span", etiqueta, "nombre"))' in js


def test_el_menu_esta_en_las_pantallas_de_usuario():
    for nombre in CON_MENU:
        html = _leer(nombre)
        assert 'class="cabecera con-menu"' in html and 'id="pestanas"' in html, nombre
        assert 'id="tema"' not in html, nombre   # el botón lo pone el menú (RF-21.14)


def test_admin_y_el_tema_van_fuera_de_los_cinco_destinos():
    js = _leer("comun.js")
    arrancar = js.split("async function arrancar(")[1].split("async function arrancarAdmin")[0]
    assert 'nodo("div", null, "menu-pie")' in arrancar and "vincularTema(tema)" in arrancar
    assert "pie.append(admin)" in arrancar and "if (yo.admin)" in arrancar
    assert "#tema" not in _leer("configuracion.html")


def test_el_boton_de_tema_es_un_sol_o_una_luna_con_nombre():
    js = _leer("tema.js")
    assert 'esOscuro() ? "Cambiar a tema claro" : "Cambiar a tema oscuro"' in js
    assert 'b.setAttribute("aria-label"' in js and "aria-pressed" not in js
    assert "SOL" in js and "LUNA" in js


def test_el_numero_de_candidaturas_se_lee():
    js = _leer("comun.js")
    assert "yo.te_toca" in js
    assert 'nodo("span", " te toca a ti", "solo-lector")' in js


def test_en_el_ordenador_flota_a_la_izquierda_y_en_el_movil_abajo():
    css = _leer("estilo.css")
    ancho = _media(css, "@media (min-width: 900px){\n  .cabecera.con-menu")
    assert "position: fixed" in ancho and "flex-direction: column" in ancho and "margin-left" in ancho
    movil = _media(css, "@media (max-width: 899.98px){\n  .con-menu nav")
    assert "position: fixed" in movil and "grid-template-columns: repeat(5, minmax(0, 1fr))" in movil
    assert "scroll-padding-bottom" in movil and "padding-bottom" in movil
    assert "body:has(:is(input" in movil and "display: none" in movil   # con el teclado abierto se oculta


def test_con_poca_altura_el_menu_no_va_fijo():
    css = _leer("estilo.css")
    bajo = _media(css, "@media (max-height: 500px){\n  .con-menu")
    assert "position: static" in bajo or "position: absolute" in bajo
    assert "scroll-padding-bottom: 0" in bajo
    # En móvil la fila de la marca sigue en el flujo: `absolute` la montaría sobre el principio de la página
    assert ".cabecera.con-menu" not in bajo
    lateral = _media(css, "@media (max-height: 500px) and (min-width: 900px){")
    assert "position: absolute" in lateral


def test_el_aviso_de_dato_queda_por_encima_de_la_barra():
    assert ".con-menu ~ main .aviso-dato" in _leer("estilo.css")


def test_la_entrevista_tiene_su_pagina_con_la_vista_de_hoy():
    html = _leer("entrevista.html")
    assert 'id="entrevista-cuerpo"' in html and 'id="entrevista-contar"' in html
    assert 'aria-live="polite"' in html and '<h1 class="titulo-pantalla">Tu entrevista</h1>' in html
    for script in ("textos.js", "comun.js", "dictado.js", "uso.js", "ideas.js", "entrevista.js"):
        assert f"/static/{script}" in html
    assert 'arrancar("/entrevista")' in _leer("entrevista.js")
    perfil = _leer("perfil.html")
    assert 'data-vista="entrevista"' not in perfil and "entrevista.js" not in perfil
    assert "/static/ideas.js" in perfil
    assert '"/entrevista"' in _leer("envio-automatico.js")


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.mark.bd
def test_entrevista_con_perfil_se_sirve_y_sin_el_va_a_perfil(app, motor_app):
    c, _h, u = entrar(app, "ana")
    r = c.get("/entrevista")
    assert r.status_code == 302 and r.headers["location"] == "/perfil"
    _perfil(motor_app, u)
    assert c.get("/entrevista").status_code == 200
    sin = TestClient(app, follow_redirects=False).get("/entrevista")
    assert sin.status_code == 302 and sin.headers["location"] == "/"


@pytest.mark.bd
def test_la_direccion_antigua_de_la_entrevista_redirige(app):
    r = TestClient(app, follow_redirects=False).get("/perfil/entrevista")
    assert r.status_code == 308 and r.headers["location"] == "/entrevista"


@pytest.mark.bd
def test_yo_cuenta_lo_que_te_toca(app, motor_app):
    c, _h, u = entrar(app, "ana")
    assert c.get("/api/yo").json()["te_toca"] == 0
    _perfil(motor_app, u)
    for titulo, extra in (("A", {}), ("B", {"preparacion": "pendiente_de_ti"}),
                          ("C", {"estado": "aprobada"}), ("D", {"estado": "enviada"}),
                          ("E", {"preparacion": "en_curso"}), ("F", {"preparacion": "error"})):
        _candidatura(motor_app, u, _oferta(motor_app, titulo), **extra)
    assert c.get("/api/yo").json()["te_toca"] == 4   # por revisar (2), lista (1) y sin preparar (S41)
