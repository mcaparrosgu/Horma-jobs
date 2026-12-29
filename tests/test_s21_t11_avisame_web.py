"""021, T11: «Avísame cuando se pueda comprar», las pantallas (RF-21.49, 21.50, 21.52, 21.53, 21.58 y 21.59).

`avisame.js` y `aviso.js` se ejecutan con node sobre un DOM de mentira; lo demás, sobre el texto de los
archivos y la API."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_s21_avisame import (  # noqa: F401
    ORIGEN,
    _fichas,
    _filas,
    _pedir,
    ajuste,
    salida,
    tablas,
    web,
)

from horma.web import legal

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
CON_NODE = pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")

DOM = """
const envios = [];
let foco = "";
const nodos = {};
function nuevo(id) {
  const oyentes = {};
  const ocultos = ["avisame-pase", "avisame-paquete", "avisame-form", "confirmar", "borrar"];
  return { id, hidden: ocultos.includes(id), textContent: "", value: "",
    checked: false, className: "", hijos: [],
    addEventListener(t, f) { oyentes[t] = f; },
    lanzar(t) { return oyentes[t] && oyentes[t]({ preventDefault() {} }); },
    focus() { foco = id; }, setAttribute() {},
    replaceChildren(...h) { this.hijos = h; }, append(...h) { this.hijos.push(...h); } };
}
const $id = (id) => (nodos[id] ||= nuevo(id));
globalThis.document = { getElementById: $id, createElement: (e) => nuevo(e),
  createTextNode: (t) => ({ textContent: t }) };
globalThis.fetch = async (url, o = {}) => {
  const metodo = o.method || "GET";
  if (metodo !== "GET") envios.push([url, JSON.parse(o.body)]);
  const si = SERVIDOR.encendido;
  if (metodo === "GET") return { ok: si, status: si ? 200 : 404, json: async () => SERVIDOR.texto };
  return { ok: SERVIDOR.estado < 300, status: SERVIDOR.estado, json: async () => SERVIDOR.cuerpo };
};
const vuelta = () => new Promise((r) => setTimeout(r, 5));
"""


def _node(script: str, guion: str, servidor: dict | None = None, hash_: str = "") -> dict:
    servidor = {"encendido": True, "texto": legal.AVISAME, "estado": 200, "cuerpo": {"mensaje": "Hecho."}} | (
        servidor or {})
    js = (f"const SERVIDOR = {json.dumps(servidor)};\n"
          f"globalThis.location = {{ hash: {json.dumps(hash_)} }};\n"
          + DOM + (ESTATICOS / script).read_text(encoding="utf-8")
          + f"\n(async () => {{ await vuelta();\n{guion}\n}})();")
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)


ENVIAR = """
$id("avisame-pase").lanzar("click");
$id("avisame-correo").value = "ana@ejemplo.test";
$id("avisame-casilla").checked = %s;
await $id("avisame-form").lanzar("submit"); await vuelta();
console.log(JSON.stringify({ envios, foco, mensaje: $id("avisame-mensaje").textContent }));
"""


@CON_NODE
def test_sin_casilla_no_se_envia_y_dice_por_que():
    r = _node("avisame.js", ENVIAR % "false")
    assert [u for u, _ in r["envios"]] == ["/api/avisame/clic"]
    assert "casilla" in r["mensaje"] and r["foco"] == "avisame-mensaje"


@CON_NODE
def test_con_casilla_se_pide_el_plan_elegido_y_el_foco_va_al_resultado():
    r = _node("avisame.js", ENVIAR % "true", {"cuerpo": {"mensaje": "Te hemos enviado un correo."}})
    pedido = {"correo": "ana@ejemplo.test", "plan": "pase", "consentimiento": True}
    assert r["envios"][-1] == ["/api/avisame", pedido]
    assert r["mensaje"] == "Te hemos enviado un correo." and r["foco"] == "avisame-mensaje"


@CON_NODE
def test_el_clic_se_cuenta_una_vez_por_plan_y_carga():
    r = _node("avisame.js", """
for (const p of ["pase", "pase", "paquete", "pase", "paquete"]) $id(`avisame-${p}`).lanzar("click");
console.log(JSON.stringify({ envios, abierto: !$id("avisame-form").hidden }));""")
    assert [c["plan"] for _, c in r["envios"]] == ["pase", "paquete"] and r["abierto"]


@CON_NODE
def test_apagado_no_hay_botones_y_encendido_se_ensena_el_texto_del_servidor():
    ver = """console.log(JSON.stringify({ botones: [$id("avisame-pase").hidden,
      $id("avisame-paquete").hidden],
      texto: $id("avisame-texto").hijos.map((h) => h.textContent).join("") }));"""
    html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    assert html.count('type="button" hidden>Avísame cuando se pueda comprar</button>') == 2
    assert _node("avisame.js", ver, {"encendido": False})["botones"] == [True, True]
    r = _node("avisame.js", ver)
    assert r["botones"] == [False, False] and r["texto"] == legal.AVISAME["texto"]


VER_AVISO = """console.log(JSON.stringify({ envios, foco, mensaje: $id("mensaje").textContent,
  visibles: ["confirmar", "borrar"].filter((i) => !$id(i).hidden) }));"""


@CON_NODE
@pytest.mark.parametrize("uso", ["confirmar", "borrar"])
def test_abrir_el_enlace_no_hace_nada_hasta_pulsar(uso):
    abrir = _node("aviso.js", VER_AVISO, hash_=f"#{uso}=ficha-1")
    assert abrir["envios"] == [] and abrir["visibles"] == [uso]
    pulsar = _node("aviso.js", f'await $id("{uso}").lanzar("click"); await vuelta();\n' + VER_AVISO,
                   hash_=f"#{uso}=ficha-1")
    ruta = "baja" if uso == "borrar" else "confirmar"
    assert pulsar["envios"] == [[f"/api/avisame/{ruta}", {"token": "ficha-1"}]]
    assert pulsar["mensaje"] == "Hecho." and pulsar["foco"] == "mensaje" and pulsar["visibles"] == []


@CON_NODE
def test_un_enlace_roto_o_con_avisame_apagado_dice_que_ya_no_vale():
    assert _node("aviso.js", VER_AVISO, hash_="#otra")["mensaje"] == "Este enlace ya no vale."
    r = _node("aviso.js", 'await $id("confirmar").lanzar("click"); await vuelta();\n' + VER_AVISO,
              {"estado": 404, "cuerpo": {"detail": "No encontrado"}}, "#confirmar=x")
    assert r["mensaje"] == "Este enlace ya no vale."


def test_los_textos_de_la_portada_y_del_enlace_son_los_de_la_spec():
    index = " ".join((ESTATICOS / "index.html").read_text(encoding="utf-8").split())
    for frase in ("Todavía no se vende", "Pase de 30 días",
                  "{precio_pase} (IVA incluido) · 20 candidaturas · No se renueva solo.",
                  "Paquete de 5 candidaturas", "{precio_paquete} (IVA incluido) · No caduca.", "Tu correo",
                  "No es una reserva ni te compromete a nada. Puedes borrarte cuando quieras.",
                  '<script src="/static/avisame.js"></script>'):
        assert frase in index
    assert 'type="checkbox" id="avisame-casilla">' in index   # sin marcar
    aviso = (ESTATICOS / "aviso.html").read_text(encoding="utf-8")
    assert "Sí, avisadme" in aviso and "Borrar mi correo" in aviso


def test_la_politica_lo_explica_con_version_nueva_y_amazon_lleva_la_finalidad():
    politica = " ".join((ESTATICOS / "privacidad.html").read_text(encoding="utf-8").split())
    parrafo = (
        "<h2>Si pides que te avisemos</h2> <p>Si dejas tu correo en la portada para saber cuándo se puede "
        "comprar, lo usamos solo para eso, con tu consentimiento. No lo guardamos hasta que lo confirmas "
        "desde el correo que te enviamos. Va cifrado, y lo borramos al avisarte, cuando te des de baja "
        "o, como mucho, "
        "a los 6 meses; en las copias de seguridad desaparece 14 días después. Lo envía Amazon, en Irlanda. "
        "También contamos cuántas veces se pulsa cada botón, sin saber quién lo pulsa.</p>")
    assert parrafo in politica
    assert legal.POLITICA["version"] > "2026-12-12" and "avis" in legal.POLITICA["cambios"]
    proveedores = (ESTATICOS / "proveedores.html").read_text(encoding="utf-8")
    assert "avisemos" in proveedores.split("Amazon Web Services")[1].split("</tr>")[0]


@pytest.mark.bd
def test_la_pagina_del_enlace_abre_sin_sesion_tambien_apagado(web, ajuste):  # noqa: F811
    ajuste(HORMA_AVISAME="false")
    assert web.get("/aviso").status_code == 200


@pytest.mark.bd
def test_el_plan_elegido_y_la_version_ensenada_llegan_a_la_fila_y_a_costes(web, salida, tablas):  # noqa: F811
    from horma.web.services import costes

    ensenado = web.get("/api/avisame").json()
    web.post("/api/avisame/clic", json={"plan": "paquete"})
    assert _pedir(web, plan="paquete").status_code == 200
    ficha = _fichas(salida.enviados[-1])["confirmar"]
    assert web.post("/api/avisame/confirmar", json={"token": ficha}).status_code == 200
    fila = _filas(tablas)[0]
    assert (fila["plan"], fila["version_consentimiento"]) == ("paquete", ensenado["version"])
    assert costes.resumen(web.app.state.engine)["avisame"] == [
        {"plan": "pase", "clics": 0, "correos": 0, "confirmados": 0},
        {"plan": "paquete", "clics": 1, "correos": 1, "confirmados": 1}]


@pytest.mark.bd
def test_apagado_la_portada_ensena_los_precios_sin_boton(web, ajuste):  # noqa: F811
    ajuste(HORMA_AVISAME="false")
    assert web.get("/api/avisame").status_code == 404   # así los botones siguen con `hidden`
    portada = web.get("/").text
    for precio in ("Todavía no se vende", "12,99 € (IVA incluido)", "3,99 € (IVA incluido)"):
        assert precio in portada
    assert portada.count('type="button" hidden>Avísame cuando se pueda comprar') == 2


def test_costes_los_ensena_y_dice_que_son_clics():
    assert "Son clics, no personas" in (ESTATICOS / "costes.html").read_text(encoding="utf-8")
    assert "r.avisame" in (ESTATICOS / "costes.js").read_text(encoding="utf-8")
