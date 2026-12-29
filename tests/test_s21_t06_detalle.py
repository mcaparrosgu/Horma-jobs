"""Spec 021, T06 (RF-21.29 a 21.32): el detalle de una oferta y «Añadir oferta». Las funciones reales de
`ofertas.js` y `uso` se ejecutan en node con un DOM mínimo; el teclado, en `tests/ofertas_peticiones.js`."""
import json
import re

import pytest

from tests.test_s21_t05_ofertas import _fn, _leer, _node

DOM = """
const nodo = (tag, texto, clase) => ({ tag, texto: texto || "", clase: clase || "", hijos: [], dataset: {},
  append(...h) { this.hijos.push(...h); }, after(...h) { this.hijos.push(...h); },
  replaceChildren(...h) { this.hijos = h; }, setAttribute() {}, addEventListener() {} });
const todos = (n) => [n, ...n.hijos.flatMap(todos)];
const texto = (n) => todos(n).map((x) => x.texto).filter(Boolean);
const botones = (n) => todos(n).filter((x) =>
  x.tag === "button" || (x.tag === "a" && x.clase.includes("boton")));
const deColor = (n) => botones(n).filter((b) => !/secundario|boton-texto/.test(b.clase)).map((b) => b.texto);
const TEXTOS = { sinCarta: "Sin carta, solo el CV", teFalta: "Te falta o no consta",
  deDondeSale: "De dónde sale",
  porqueTitulo: (n) => (n >= 50 ? "Por qué te la recomendamos" : "Por qué no te la recomendamos"),
  tambienPide: (r) => `También pide «${r}»`, envio: { enviala: "Envíala por mí" } };
const USO = { guardarOferta: "Guardar oferta" };
const botonDePreparar = (u) => (u.aviso === "dia" ? "Preparar mañana"
  : u.aviso === "agotadas" ? "Guardar oferta" : "Preparar candidatura");
const textoJuntoAPreparar = () => "";
let usoActual = null, preguntarPerfil = null;
"""

DETALLE = ["faltasDe", "pintarMotivos", "detalle", "accionCandidatura", "accionesCandidatura", "botonEnviala",
           "botonDescartar"]


def _detalle(oferta: dict, uso: str = "null") -> dict:
    codigo = DOM + "".join(_fn(f) for f in DETALLE) + f"""
usoActual = {uso};
const d = detalle({json.dumps(oferta)});
const [porque, acciones] = d.hijos;
const mas = todos(acciones).find((x) => x.tag === "details");
const fuera = {{ ...acciones, hijos: acciones.hijos.filter((h) => h !== mas) }};
console.log(JSON.stringify({{ porque: texto(porque), color: deColor(acciones),
  fuera: botones(fuera).map((b) => b.texto),
  mas: botones(mas).map((b) => b.texto), resumen: mas.hijos[0].texto,
  casillas: todos(d).filter((x) => x.tag === "input").length,
  motivos: texto(todos(porque).find((x) => x.clase === "motivos") || nodo("ul")) }}));"""
    return _node(codigo)


OFERTA = {"id": 1, "nota": 80, "explicacion": "Ha trabajado en sala.\nHabla inglés.", "candidatura": None,
          "cita_perfil": "Camarera", "cita_oferta": "sala"}


@pytest.mark.parametrize("uso,color", [
    ("null", "Preparar candidatura"),
    ('{"aviso":"dia"}', "Preparar mañana"),
    ('{"aviso":"agotadas"}', "Guardar oferta"),
    ('{"aviso":"sin_plan"}', "Preparar candidatura"),
])
def test_un_solo_boton_de_color_por_estado_de_uso(uso, color):
    d = _detalle(OFERTA, uso)
    assert d["color"] == [color]
    assert d["fuera"] == [color, "Ver oferta original"]
    assert d["casillas"] == 0, "«Sin carta» se elige al preparar, no antes (RF-21.31)"


def test_con_candidatura_el_color_es_ver_candidatura():
    d = _detalle({**OFERTA, "candidatura": {"id": 7, "estado": "lista"}})
    assert d["color"] == ["Ver candidatura"]
    assert d["mas"] == ["Corregir explicación", "Envíala por mí"]


def test_las_acciones_de_mas():
    d = _detalle(OFERTA, '{"aviso":"sin_plan"}')
    assert d["resumen"] == "Más"
    assert d["mas"] == ["Guardar", "Descartar", "Corregir explicación", "Envíala por mí"]
    # «Guardar» es el de RF-17.21: con margen no hay nada que guardar (S6).
    assert _detalle(OFERTA)["mas"] == ["Descartar", "Corregir explicación", "Envíala por mí"]


def test_te_falta_junta_los_tres_origenes_sin_repetir():
    codigo = DOM + _fn("faltasDe") + """
console.log(JSON.stringify([faltasDe({
  eliminatorios: [{ mensaje: "Suele ser eliminatorio: «carné B»" }],
  no_consta: [{ requisito: "carné B" }, { requisito: "francés" }],
  faltas: ["No dice el sueldo", "No dice el sueldo"] }), faltasDe({})]));"""
    con, sin = _node(codigo)
    assert con == ["Suele ser eliminatorio: «carné B»", "También pide «francés»", "No dice el sueldo"]
    assert sin == []


def test_un_motivo_negativo_no_queda_bajo_un_titulo_que_diga_lo_contrario():
    d = _detalle({**OFERTA, "nota": 30, "faltas": ["No dice el sueldo"]})
    assert d["porque"][0] == "Por qué no te la recomendamos"
    bien = _detalle({**OFERTA, "faltas": ["No dice el sueldo"]})
    assert bien["motivos"] == ["Ha trabajado en sala.", "Habla inglés."]
    p = bien["porque"]
    assert p.index("Te falta o no consta") < p.index("No dice el sueldo") < p.index("De dónde sale")
    assert "Te falta o no consta" not in _detalle(OFERTA)["porque"], "no sale vacía"


def test_sin_carta_se_elige_al_preparar():
    assert "elegirCarta(" in _fn("accionesCandidatura") and "elegirCarta(" in _fn("botonEnviala")
    assert "TEXTOS.sinCarta" in _fn("elegirCarta")
    assert "casilla-carta" not in _leer("ofertas.js") + _leer("estilo.css")
    assert "eligeCv" not in _leer("ofertas.js") + _leer("textos.js")


def test_anadir_pide_una_cosa_y_el_aviso_va_entero_encima_del_boton():
    html = _leer("ofertas.html")
    url = re.search(r'<form id="formulario-url".*?</form>', html, re.S).group(0)
    assert len(re.findall(r"<(input|textarea|select)\b", url)) == 1
    assert url.index('id="url"') < url.index('id="anadir-url-ayuda"') < url.index('id="enviar-url"')
    # La primera frase la fija D-434 (RF-14.49): el servicio externo ya solo entra a veces.
    assert ('anadirUrl: "Horma lee la página; si no puede, envía la dirección a un servicio externo. '
            'LinkedIn, Indeed, Glassdoor e InfoJobs no se pueden leer: pega su texto."') in _leer("textos.js")
    assert "<details" not in html[html.index('id="ventana-anadir"'):]
