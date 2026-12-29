"""Spec 011, T37 (RF-11.19b; D-441): la respuesta de la empresa, en la fila de su envío, con «Deshacer»;
«piden información» cae además en «Te toca».
Ejecuta en node `textos.js` y `pendientes.js` con un DOM mínimo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
node = pytest.mark.skipif(shutil.which("node") is None, reason="necesita node")

DOM = r"""
function el(etiqueta, texto, clase) {
  return { etiqueta, textContent: texto ?? "", className: clase ?? "", hijos: [], oyentes: {},
    append(...h) { this.hijos.push(...h); }, addEventListener(n, f) { this.oyentes[n] = f; },
    setAttribute() {} };
}
const nodo = el;
const campo = (_texto, control) => control;
const todos = (n) => [n, ...n.hijos.flatMap(todos)];
const hechos = [];
const api = async (ruta, op) => { hechos.push([op.metodo, ruta]); return { ok: !falla, motivo: "No" }; };
const avisar = (t) => hechos.push(["aviso", t]);
const cargar = async () => hechos.push(["cargar"]);
"""


def _node(cuerpo: str):
    js = "".join((ESTATICOS / f).read_text(encoding="utf-8") for f in ("textos.js",))
    js += DOM + (ESTATICOS / "pendientes.js").read_text(encoding="utf-8") + cuerpo
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fila(respuesta, falla=False):
    envio = {"id": 3, "estado": "enviada", "modo": "real", "respuestas": [], "documentos": [], "coste": 0,
             "titulo": "Camarera", "empresa": "Bar Sol", "respuesta": respuesta,
             "respuesta_id": 9 if respuesta else None}
    return _node(f"""
var falla = {json.dumps(falla)};
(async () => {{
  const fila = bloqueEnvio({json.dumps(envio)}, {{ nombre: "" }});
  const boton = todos(fila).find((n) => n.textContent === "Deshacer");
  if (boton) await boton.oyentes.click();
  console.log(JSON.stringify([todos(fila).map((n) => n.textContent), !!boton, hechos]));
}})();
""")


@node
@pytest.mark.parametrize(("respuesta", "frase"), [
    ("confirmacion", "La empresa confirma que la ha recibido"),
    ("entrevista", "Te proponen una entrevista"),
    ("rechazo", "No siguen adelante"),
    ("piden_informacion", "Te piden información")])
def test_la_fila_dice_lo_que_contesto_la_empresa_y_deshacer_lo_pide(respuesta, frase):
    textos, hay_boton, hechos = _fila(respuesta)
    assert frase in textos and hay_boton
    assert hechos == [["POST", "/api/envio/respuestas/9/deshacer"], ["cargar"]]


@node
def test_sin_respuesta_no_hay_etiqueta_ni_deshacer():
    textos, hay_boton, _ = _fila(None)
    assert not hay_boton and "Te piden información" not in textos


@node
def test_si_ya_no_se_puede_deshacer_lo_dice():
    _, _, hechos = _fila("rechazo", falla=True)
    assert hechos[-1] == ["aviso", "No"]


def test_los_estados_seguidos_de_una_tarjeta_no_salen_pegados():
    css = (ESTATICOS / "estilo.css").read_text(encoding="utf-8")
    assert ".tarjeta > .estado + .estado{ margin-left: var(--col-gap); }" in css


@node
def test_piden_informacion_cae_en_te_toca_hasta_que_la_candidatura_avanza():
    casos = [("enviada", "piden_informacion"), ("aprobada", "piden_informacion"),
             ("entrevista", "piden_informacion"), ("cerrada", "piden_informacion"), ("enviada", "rechazo"),
             ("enviada", None), ("enviada", "piden_informacion", True)]
    js = (ESTATICOS / "textos.js").read_text(encoding="utf-8") + (
        f"\nconsole.log(JSON.stringify({json.dumps(casos)}.map(([estado, respuesta, contestada]) =>"
        " pideInformacion({ estado }, [{ respuesta, contestada }]))));")
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", check=True)
    assert json.loads(r.stdout) == [True, True, False, False, False, False, False]
    pantalla = (ESTATICOS / "candidaturas.js").read_text(encoding="utf-8")
    assert pantalla.count("pideInformacion(") >= 2 and "TE_TOCA.piden" in pantalla


def test_el_aviso_se_quita_con_ya_he_contestado():
    """D-443: el botón va junto al aviso y no es «Deshacer»."""
    assert 'contestado: "Ya he contestado"' in (ESTATICOS / "textos.js").read_text(encoding="utf-8")
    pantalla = (ESTATICOS / "candidaturas.js").read_text(encoding="utf-8")
    assert "/api/envio/respuestas/${e.respuesta_id}/contestada" in pantalla
    assert "botonContestado(envios)" in pantalla
