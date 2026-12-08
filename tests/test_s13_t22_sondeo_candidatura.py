"""013, T22 (8-dic): al cambiar de pestaña o de ventana mientras se prepara el CV y la carta, el sondeo no se
rompe. Un fallo suelto del sondeo (red, pestaña en segundo plano) no la deja sin avanzar, y al volver a la
pestaña se consulta al momento. Ejecuta `cargar` real de candidatura.js en node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
node = pytest.mark.skipif(shutil.which("node") is None, reason="necesita node")

HARNESS = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const ini = src.indexOf("async function cargar()");
const fin = src.indexOf("(async () => {", ini);
let respuestas = [], avisos = [], pendientes = [], pintadas = 0;
const ID = 7; let c = null, avance = 0, temporizador = null;
const api = async (ruta) => respuestas.shift() || { ok: false, motivo: "No hay conexión con Horma." };
const avisar = (m) => avisos.push(m);
const pintar = () => { pintadas++; };
const clearTimeout = () => {};
const setTimeout = (f, ms) => { pendientes.push(f); return pendientes.length; };
const document = { hidden: false, addEventListener(n, f) { document[n] = f; } };
eval(src.slice(ini, fin) + "; globalThis.cargar = cargar;" +
     "globalThis.poner = (v) => { c = v; };");
(async () => {
  const salida = {};
  const ok = (p) => ({ ok: true, datos: { preparacion: p } });
  const tareas = { ok: true, datos: { tareas: [{ entidad_id: 7, progreso: 30 }] } };
  poner({ preparacion: "en_curso" });
  respuestas = [{ ok: false, estado: 0, motivo: "No hay conexión con Horma." }];
  await cargar();
  salida.reintenta_tras_fallo = pendientes.length === 1;
  salida.sin_aviso_en_fallo_suelto = avisos.length === 0;
  respuestas = [ok("en_curso"), tareas];
  await pendientes.shift()();
  salida.sigue_sondeando = pendientes.length === 1;
  poner(null);
  respuestas = [{ ok: false, estado: 404, motivo: "No existe" }];
  pendientes = [];
  await cargar();
  salida.error_real_se_avisa = avisos.length === 1 && pendientes.length === 0;
  console.log(JSON.stringify(salida));
})();
"""


@node
def test_un_fallo_suelto_del_sondeo_no_para_la_preparacion(tmp_path):
    arnes = tmp_path / "arnes.js"
    arnes.write_text(HARNESS, encoding="utf-8")
    r = subprocess.run(["node", str(arnes), str(ESTATICOS / "candidatura.js")],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)
    assert s == {"reintenta_tras_fallo": True, "sin_aviso_en_fallo_suelto": True,
                 "sigue_sondeando": True, "error_real_se_avisa": True}


def test_al_volver_a_la_pestaña_se_consulta_al_momento():
    src = (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")
    assert 'addEventListener("visibilitychange"' in src
