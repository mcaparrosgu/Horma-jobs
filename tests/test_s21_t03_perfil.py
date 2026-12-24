"""Spec 021, T03 (RF-21.17 a 21.20 y 21.60): Perfil en tres pestañas, «Por hacer» corto y «Sube tu CV»."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import IdentidadFalsa, _perfil, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
PESTANAS = [("tu-perfil", "Tu perfil"), ("documentos", "Documentos"), ("como-escribes", "Cómo escribes")]
AVISO_VISTO = "Horma lee tu CV con un modelo de IA (Claude, de Anthropic, en EE. UU.) para crear tu perfil."
AVISO_PLEGADO = (
    "Antes de enviarlo quitamos tu nombre completo, tu contacto y tu dirección, y las líneas con datos "
    "delicados que detectamos (salud, creencias, estado civil, edad, nacionalidad…): te enseñamos cuáles. "
    "Puede escaparse alguna: mejor no los incluyas. Después de leerlo, borramos el archivo, salvo que nos "
    "pidas guardarlo. Puedes borrar tu CV cuando quieras.")


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _funcion(js: str, nombre: str) -> str:
    i = js.index(f"function {nombre}(")
    return js[i:js.index("\n}\n", i) + 3]


def _node(codigo: str) -> str:
    node = shutil.which("node")
    if not node:
        pytest.skip("sin node")
    r = subprocess.run([node, "-e", codigo], capture_output=True, text=True, encoding="utf-8", check=False)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_tres_pestanas_con_su_direccion_y_el_boton_de_atras():
    js = _leer("perfil.js")
    trozo = js.split("const VISTAS")[1].split("];")[0]
    assert re.findall(r'\["([a-z-]+)", "([^"]+)"', trozo) == PESTANAS
    assert 'clave === "tu-perfil" ? "/perfil" : `/perfil/${clave}`' in js
    assert 'window.addEventListener("popstate", () => mostrarVista(false))' in js
    assert 'a.setAttribute("aria-current", "page")' in js
    html = _leer("perfil.html")
    for clave, _ in PESTANAS:
        assert f'data-vista="{clave}"' in html
    assert 'data-vista="por-hacer"' not in html and 'id="volver-perfil"' not in html
    css = _leer("estilo.css")
    assert ".menu-apartados" not in css and ".pantalla-perfil" not in css


def test_por_hacer_va_arriba_en_tu_perfil():
    html = _leer("perfil.html")
    tu = html.index('data-vista="tu-perfil"')
    assert tu < html.index('id="pendientes"') < html.index('id="mi-perfil"')
    assert "Tu perfil está al día." not in html   # sin tareas, no se ve nada (RF-21.18)


_DOM = """
function fila() {
  const clases = new Set();
  const toggle = (c, v) => (v ? clases.add(c) : clases.delete(c));
  const b = { classList: { contains: (c) => clases.has(c), toggle } };
  return { hidden: false, clases, querySelector: () => b };
}
const nodos = {};
const $ = (id) => (nodos[id] = nodos[id] || { hidden: false, textContent: "", hijos: [],
  replaceChildren(...h) { this.hijos = h; } });
const pintarMenu = () => {};
"""


@pytest.mark.parametrize(("cuantas", "todas", "vistas", "texto"),
                         [(5, False, 3, "Ver las demás (2)"), (5, True, 5, None), (2, False, 2, None),
                          (0, False, 0, None)])
def test_se_ven_tres_tareas_y_solo_la_primera_lleva_boton_de_color(cuantas, todas, vistas, texto):
    codigo = _DOM + f"""
let tareaEntrevista = null, verTodas = {json.dumps(todas)};
let filasDelPerfil = Array.from({{ length: {cuantas} }}, fila);
const TAREAS_A_LA_VISTA = 3;
{_funcion(_leer("perfil.js"), "actualizarPorHacer")}
actualizarPorHacer();
console.log(JSON.stringify({{ caja: $("pendientes").hidden, demas: $("ver-demas").hidden,
  texto: $("ver-demas").textContent, vistas: $("lista-tareas").hijos.filter((f) => !f.hidden).length,
  color: $("lista-tareas").hijos.filter((f) => !f.clases.has("secundario")).length }}));
"""
    r = json.loads(_node(codigo))
    assert r["vistas"] == vistas and r["caja"] is (cuantas == 0)
    assert r["color"] == min(cuantas, 1)
    assert r["demas"] is (texto is None) and (texto is None or r["texto"] == texto)


def test_cada_tarea_es_una_frase_sin_etiquetas_internas():
    js = _leer("perfil.js")
    for etiqueta in ('"Hueco"', '"Sin cifras"', '"Sin resumen"', '"Sin descripción"', "ETIQUETA_AVISO",
                     "MOTIVOS"):
        assert etiqueta not in js, etiqueta
    uno = lambda regla, texto="", clave="": {"regla": regla, "texto": texto,   # noqa: E731
                                              "elementos": [{"clave": clave, "texto": texto}]}
    avisos = [uno("hueco", clave="hueco:2019-01:2020-06"),
              uno("sin_cifras", "«Camarero · Bar Sol» no tiene ninguna cifra: cuenta una."),
              uno("sin_descripcion", "«Cajero · Sur» no tiene descripción: cuenta qué hacías."),
              uno("sin_resumen"), uno("sin_contacto"), uno("largo"),
              {"regla": "hueco", "texto": "", "elementos": [{}, {}]},
              {"regla": "sin_cifras", "texto": "", "elementos": [{}, {}, {}]}]
    codigo = f"""{_funcion(js, "fraseDeTarea")}
console.log(JSON.stringify({json.dumps(avisos)}.map(fraseDeTarea)));"""
    assert json.loads(_node(codigo)) == [
        "Cuenta qué hiciste entre enero de 2019 y junio de 2020",
        "Añade una cifra a «Camarero · Bar Sol»",
        "Cuenta qué hacías en «Cajero · Sur»",
        "Escribe tres líneas sobre quién eres y qué buscas",
        "Añade tu correo o tu teléfono a uno de tus CV",
        "Decide si tu CV se acorta: pasa de 1.000 palabras",
        "Cuenta qué hiciste en 2 periodos en los que no consta nada",
        "Añade cifras a 3 experiencias"]


def test_sube_tu_cv_con_el_aviso_completo_plegado_y_antes_del_boton():
    html = _leer("perfil.html")
    bloque = html[html.index('id="sube-cv"'):html.index('id="pantalla"')]
    orden = [bloque.index(x) for x in ('id="tu-nombre"', AVISO_VISTO, "Qué enviamos y qué no", AVISO_PLEGADO,
                                       'id="archivo"')]
    assert orden == sorted(orden)
    assert re.search(r"<details>\s*<summary>Qué enviamos y qué no</summary>\s*<p[^>]*>"
                     + re.escape(AVISO_PLEGADO), bloque)
    assert AVISO_VISTO + "</p>" in bloque[:bloque.index("<details>")]   # la primera frase, a la vista
    assert 'class="entradilla"' not in bloque


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.mark.bd
def test_la_direccion_de_por_hacer_redirige_a_perfil(app):
    r = TestClient(app, follow_redirects=False).get("/perfil/por-hacer")
    assert r.status_code == 308 and r.headers["location"] == "/perfil"


@pytest.mark.bd
def test_documentos_y_como_escribes_dan_la_pagina(app, motor_app):
    c, _h, u = entrar(app, "ana")
    _perfil(motor_app, u)
    base = c.get("/perfil")
    for v in ("documentos", "como-escribes"):
        assert c.get(f"/perfil/{v}").content == base.content
