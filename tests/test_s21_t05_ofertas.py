"""Spec 021, T05 (RF-21.25 a 21.28): la fila de arriba, los chips, el panel «Filtros» y la tarjeta de Ofertas.
Las funciones reales de `ofertas.js` se ejecutan en node; la pantalla, en el navegador, la cubre
`tests/ofertas_peticiones.js`."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _fn(nombre: str) -> str:
    m = re.search(rf"^(?:async )?function {nombre}\(.*?\n\}}", _leer("ofertas.js"), re.S | re.M)
    assert m, f"falta la función {nombre}"
    return m.group(0)


def _const(nombre: str) -> str:
    m = re.search(rf"^const {nombre} = .*?;(?=[ \t]*(?://[^\n]*)?$)", _leer("ofertas.js"), re.S | re.M)
    assert m, f"falta la constante {nombre}"
    return m.group(0)


def _node(codigo: str):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no disponible")
    r = subprocess.run([node, "-e", codigo], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- La fila de arriba y los chips (RF-21.25) ----------------------------------------------------
def test_una_sola_fila_con_buscador_filtros_orden_y_anadir():
    html = _leer("ofertas.html")
    fila = re.search(r'<form id="vista".*?</form>', html, re.S).group(0)
    orden = [fila.index(f'id="{i}"') for i in ("busqueda", "abrir-filtros", "orden", "abrir-anadir")]
    assert orden == sorted(orden)
    assert html.index("</form>") < html.index('id="chips"') < html.index('id="filtros-puestos"')


def test_los_cuatro_chips_y_las_guardadas_fuera_de_con_candidatura():
    codigo = _const("ESTADOS_VISTA") + _fn("estadoDe") + """
const c = (preparacion, espera) => ({ candidatura: { id: 1, preparacion, espera } });
console.log(JSON.stringify({ chips: ESTADOS_VISTA.map((x) => x[1]), estados: [
  {}, c("en_espera", "guardada"), c("en_espera", "manana"), c("lista", null),
  { descartada: true, ...c("en_espera", "guardada") }].map(estadoDe) }));"""
    s = _node(codigo)
    assert s["chips"] == ["Nuevas", "Guardadas", "Con candidatura", "Descartadas"]
    assert s["estados"] == ["nuevas", "guardadas", "candidatura", "candidatura", "descartadas"]


@pytest.mark.parametrize("guardada,esperada", [
    ('{"estado":"propias","min":50}', {"estado": "nuevas", "propias": True, "publico": False, "min": 50}),
    ('{"estado":"publico"}', {"estado": "nuevas", "propias": False, "publico": True, "min": 40}),
    ('{"estado":"todas"}', {"estado": "nuevas", "propias": False, "publico": False, "min": 40}),
    ('{"estado":"descartadas"}', {"estado": "descartadas", "propias": False, "publico": False, "min": 40}),
])
def test_una_vista_guardada_con_un_estado_que_ya_no_existe_cae_en_nuevas(guardada, esperada):
    codigo = (f"const localStorage = {{ getItem: () => {json.dumps(guardada)} }};\n"
              + "".join(_const(c) for c in ("CLAVE_VISTA", "VISTA_POR_DEFECTO", "ESTADOS_VISTA"))
              + _fn("leerVista") + "console.log(JSON.stringify(leerVista()));")
    s = _node(codigo)
    assert {k: s[k] for k in esperada} == esperada


def test_anadidas_por_mi_y_empleo_publico_son_filtros():
    codigo = _fn("enFiltros") + """
const todas = [{ id: 1 }, { id: 2, propia: true }, { id: 3, empleo_publico: true }];
let vista;
const ids = (v) => { vista = v; return todas.filter(enFiltros).map((o) => o.id); };
console.log(JSON.stringify([ids({}), ids({ propias: true }), ids({ publico: true })]));"""
    assert _node(codigo) == [[1, 2, 3], [2], [3]]


def test_los_filtros_que_esconden_se_ven_con_quitar():
    codigo = _fn("filtrosQueEsconden") + """
let vista = { min: 40, max: 100, propias: false, publico: false };
const enRango = (o) => o.nota >= vista.min && o.nota <= vista.max;
const textos = (todas) => filtrosQueEsconden(todas).map((f) => f.texto);
const a = textos([{ nota: 80 }]);
const b = textos([{ nota: 80 }, { nota: 10 }]);
vista = { min: 0, max: 100, propias: true, publico: true };
const c = textos([{ nota: 80 }]);
console.log(JSON.stringify([a, b, c]));"""
    assert _node(codigo) == [[], ["Compatibilidad de 40 a 100"], ["Añadidas por mí", "Empleo público"]]
    assert '"Quitar"' in _fn("pintarFiltrosPuestos")


# --- El panel «Filtros» (RF-21.26) ---------------------------------------------------------------
SECCIONES = ["Puestos y sector", "Lugar", "Contrato y jornada", "Nivel e idiomas", "Condiciones", "Excluir"]


def test_el_panel_tiene_las_seis_secciones_con_todos_los_grupos_de_hoy():
    html = _leer("ofertas.html")
    panel = re.search(r'<dialog id="que-buscas".*?</dialog>', html, re.S).group(0)
    trozos = re.split(r'<details class="seccion-filtros"', panel)[1:]
    assert [re.search(r"<summary>([^<]+)", t).group(1).strip() for t in trozos] == SECCIONES
    repartidos = " ".join(re.findall(r'data-grupos="([^"]+)"', panel)).split()
    grupos = re.search(r"const GRUPOS = \[(.*?)\];", _leer("comun.js"), re.S).group(1)
    assert sorted(repartidos) == sorted(re.findall(r'\["(\w+)",', grupos))   # incluida «jornadas»
    donde = dict(zip(SECCIONES, trozos, strict=True))
    for seccion, ids in [("Puestos y sector", ["grupo-puestos"]), ("Lugar", ["grupo-lugares"]),
                         ("Condiciones", ["solo-remoto", "solo-salario", "incluir-propias", "sueldo-minimo"]),
                         ("Excluir", ["grupo-excluidos"])]:
        for i in ids:
            assert f'id="{i}"' in donde[seccion], i
    assert all("data-cuenta" in t for t in trozos)
    assert "Solo las que lo dicen" in _leer("ofertas.js")
    # Debajo de las seis: la compatibilidad y los dos filtros que salen de «Mostrar».
    debajo = panel[panel.index("</form>"):]
    for i in ("rango-compat", "ver-propias", "ver-publico"):
        assert f'id="{i}"' in debajo, i


def test_guardar_manda_lo_mismo_que_antes():
    js = _leer("ofertas.js")
    desde = js.index('$("formulario-busca").addEventListener("submit"')
    envio = js[desde:js.index("// La vista cambia en el navegador")]
    for trozo in ("...guardadas", "for (const [clave] of GRUPOS)", '[data-grupo="${clave}"] > .casillas',
                  "for (const [, campo] of DICHAS)", "nuevas.familias = []", "nuevas.puestos",
                  "nuevas.excluidos", "nuevas.lugares", "nuevas.solo_remoto", "nuevas.solo_salario",
                  "nuevas.incluir_propias",
                  "nuevas.sueldo_minimo",
                  '"/api/preferencias", { metodo: "PUT"',
                  'lanzarPuntuacion("buscar")'):
        assert trozo in envio, trozo


def test_la_pregunta_del_envio_solo_con_el_envio_activo():
    html = _leer("ofertas.html")
    assert 'id="envio-cambiado"' not in re.search(r"<dialog.*</dialog>", html, re.S).group(0)
    assert html.index('id="envio-cambiado"') < html.index('id="filas"')
    codigo = """
const caja = { hidden: null, replaceChildren() {} };
const $ = () => caja;
const nodo = () => ({ addEventListener() {} });
const TEXTOS = { envio: {} };
let datos;
const api = async () => ({ ok: true, datos });
""" + _fn("pintarEnvio") + """
(async () => {
  const r = [];
  for (const [activo, filtros_cambiados] of [[false, true], [true, false], [true, true]]) {
    datos = { activo, filtros_cambiados };
    await pintarEnvio();
    r.push(!caja.hidden);
  }
  console.log(JSON.stringify(r));
})();"""
    assert _node(codigo) == [False, False, True]


# --- La tarjeta (RF-21.27 y 21.28) ---------------------------------------------------------------
DOM = """
const nodo = (tag, texto, clase) => ({ tag, texto: texto || "", clase: clase || "", hijos: [],
  dataset: {}, style: {},
  append(...h) { this.hijos.push(...h); }, setAttribute() {}, addEventListener() {} });
const texto = (n) => [n.texto, ...n.hijos.map(texto)].filter(Boolean).join("|");
const detalle = () => nodo("div");
const abiertas = new Set();
const TEXTOS = { empleoPublico: "Empleo público", sinTextoCompleto: "Sin texto",
  anadidaPorTi: "Añadida por ti", sinCompatibilidad: "Sin compatibilidad", pideMenos: "Pide menos",
  cuentaPropia: "Es trabajo por cuenta propia",
  tuNota: () => "Tu nota: 40" };
const nombreModalidad = () => "";
const nombrePais = () => null;
const fecha = (f) => "el " + f;
const estadoVisible = () => "lista";
const textoFuenteDesconocida = () => "Fuente desconocida";
"""


def _tarjeta(oferta: dict) -> str:
    llamada = f"console.log(JSON.stringify(texto(tarjeta({json.dumps(oferta)}))));"
    codigo = DOM + _fn("notaVista") + _fn("tarjeta") + llamada
    return _node(codigo)


def test_sin_sueldo_ni_fecha_la_tarjeta_no_deja_hueco():
    t = _tarjeta({"id": 1, "titulo": "Camarero", "empresa": "Bar", "nota": 80, "veredicto": "Muy compatible",
                  "explicacion": "Primer motivo\nSegundo motivo"})
    assert t == "Camarero|Bar|80|Muy compatible|Primer motivo"
    con = _tarjeta({"id": 1, "titulo": "Camarero", "empresa": "Bar", "nota": 80, "salario": "20.000 €",
                    "fecha_publicacion": "2026-12-01"})
    assert "20.000 €" in con and "el 2026-12-01" in con


def test_lo_que_nunca_se_pliega_esta_en_la_tarjeta():
    t = _tarjeta({"id": 1, "titulo": "T", "nota": 80, "cuenta_propia": True, "propia": True,
                  "aviso_auditor": "Ojo del auditor", "eliminatorios": [{"mensaje": "Pide carné"}],
                  "atribucion": "Fuente: Portal", "nota_usuaria": 40, "faltas": ["No dice el contrato"],
                  "correccion": {"comentario": "No conduzco"}})
    for trozo in ("Es trabajo por cuenta propia", "Ojo del auditor", "Pide carné", "Fuente: Portal",
                  "Tu nota: 40", "No conduzco", "No dice el contrato"):
        assert trozo in t, trozo
    assert "<details" not in _fn("tarjeta")


def test_lo_sustituido_se_borra():
    js, html, css = _leer("ofertas.js"), _leer("ofertas.html"), _leer("estilo.css")
    for trozo in ("AYUDA", "function cabeceras", "function celda", "tonoDe",
                  '["propias", "Añadidas por mí"]'):
        assert trozo not in js, trozo
    assert "<table" not in html and 'id="estado"' not in html
    assert ".tabla-ofertas" not in css and ".etiqueta-puesto" not in css
