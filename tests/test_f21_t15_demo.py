"""Spec 021, T15: la demo pública (RF-21.64 a 21.69). Sin Docker ni navegador: se prueban la
comprobación de lo generado y el fichero que contesta con lo grabado."""
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from horma.schemas.candidatura import TrazaFrase
from horma.schemas.perfil import Perfil
from horma.tools.eliminatorios import eliminatorios

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")

RESPONSABLE = {"nombre": "Responsable Inventada", "nif": "00000000T", "domicilio": "Calle Falsa 1, Sevilla",
               "correo": "responsable@ejemplo.test"}


def _node(codigo: str, *args: str):
    r = subprocess.run(["node", "-e", codigo, *args], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _comprobar(carpeta: Path) -> list[str]:
    return _node("console.log(JSON.stringify(require('./tests/demo.js').comprobar(process.argv[1])))",
                 str(carpeta))


def _demo(carpeta: Path, responsable=RESPONSABLE, extra: str = "") -> Path:
    grabado = {"paginas": ["/ofertas"], "respuestas": {
        "GET /api/legal": {"status": 200, "body": {"responsable": responsable}}}}
    (carpeta / "grabado.js").write_text(f"window.DEMO_GRABADO = {json.dumps(grabado)};\n", encoding="utf-8")
    (carpeta / "ofertas.html").write_text(f"<p>ana@ejemplo.test 00000000T {extra}</p>", encoding="utf-8")
    return carpeta


def test_una_demo_limpia_no_tiene_fallos(tmp_path):
    assert _comprobar(_demo(tmp_path)) == []


@pytest.mark.parametrize("puesto", [
    "persona@gmail.com", "sk-ant-api03-" + "x" * 40, "apify_api_" + "A1b2" * 8, "GOCSPX-" + "a" * 28,
    "-----BEGIN PRIVATE KEY-----", "https://hormajobs.com/ofertas", "12345678Z", "X1234567L",
])
def test_la_comprobacion_falla_con_lo_puesto_a_proposito(tmp_path, puesto):
    assert _comprobar(_demo(tmp_path, extra=puesto))


@pytest.mark.parametrize("campo", list(RESPONSABLE))
def test_la_comprobacion_falla_con_otro_valor_en_el_bloque_legal(tmp_path, campo):
    otro = {**RESPONSABLE, campo: "Otro valor"}
    assert any("bloque legal" in f for f in _comprobar(_demo(tmp_path, responsable=otro)))


def test_la_comprobacion_falla_sin_bloque_legal(tmp_path):
    _demo(tmp_path)
    (tmp_path / "grabado.js").write_text('window.DEMO_GRABADO = {"respuestas": {}};\n', encoding="utf-8")
    assert _comprobar(tmp_path)


def test_el_generador_no_lee_ningun_env():
    """RF-21.68b: los datos reales de la responsable no se leen ni se guardan en ningún sitio."""
    for nombre in ("demo.js", "demo_datos.py", "demo_responsable.js"):
        texto = (RAIZ / "tests" / nombre).read_text(encoding="utf-8")
        assert "'.env'" not in texto and '".env"' not in texto and "env_file" not in texto, nombre


def test_las_capturas_usan_la_misma_responsable_inventada():
    assert "demo_responsable" in (RAIZ / "tests" / "capturas.js").read_text(encoding="utf-8")
    assert _node("console.log(JSON.stringify(require('./tests/demo_responsable')))") == RESPONSABLE


def test_lo_generado_no_se_versiona():
    assert "demo-publica/" in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()


_RESPUESTAS = """
const vm = require('node:vm'), fs = require('node:fs');
const avisos = [];
const yo = { status: 200, body: { csrf: 'demo' } };
const ventana = { DEMO_GRABADO: { paginas: [], respuestas: { 'GET /api/yo': yo } },
  fetch: async () => { throw new Error('petición de verdad'); } };
const ctx = { window: ventana, location: { origin: 'http://demo.test', href: 'http://demo.test/ofertas' },
  Response, URL, console: { error: (...a) => avisos.push(a.join(' ')) } };
vm.runInNewContext(fs.readFileSync('tests/demo_respuestas.js', 'utf8'), ctx);
(async () => {
  const salida = [];
  for (const [ruta, metodo] of JSON.parse(process.argv[1])) {
    const r = await ventana.fetch(ruta, { method: metodo });
    salida.push([r.status, r.status === 204 ? null : await r.json()]);
  }
  console.log(JSON.stringify({ salida, avisos }));
})();
"""


def test_contesta_con_lo_grabado_y_no_guarda_nada():
    peticiones = [["/api/yo", "GET"], ["/api/perfil", "PUT"], ["/api/recomendar", "POST"],
                  ["/api/sin-grabar", "GET"]]
    r = _node(_RESPUESTAS, json.dumps(peticiones))
    grabada, guardar, puntuar, falta = r["salida"]
    assert grabada == [200, {"csrf": "demo"}]
    assert guardar == [403, {"detail": "En la demo no se guarda nada."}]
    assert puntuar == [200, {"motivo": "sin_pendientes", "tarea_id": None}]   # sale sola al abrir Ofertas
    assert falta[0] == 404
    assert r["avisos"] == ["DEMO sin grabar: /api/sin-grabar"]


def test_las_pantallas_copiadas_pasan_la_comprobacion(tmp_path):
    """Un correo o un dominio nuevo en `static/` se ve aquí, sin esperar a generar la demo."""
    _demo(tmp_path)
    _node("require('./tests/demo.js').copiarPantallas(process.argv[1]); console.log(0)", str(tmp_path))
    assert _comprobar(tmp_path) == []
    assert not (tmp_path / "static" / "alertas-empleo.js").exists()


def _datos():
    """`demo_datos.py` sin su parte de base de datos, que solo corre como programa."""
    spec = importlib.util.spec_from_file_location("demo_datos", RAIZ / "tests" / "demo_datos.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_cada_oferta_inventada_pide_solo_lo_que_dice_su_texto():
    d = _datos()
    perfil = Perfil.model_validate(d.perfil(1)).model_dump(mode="json")
    for titulo, _, _, _, _, texto, _, requisitos in d.OFERTAS:
        pide = SimpleNamespace(requisitos=[r for r, _, _ in requisitos], idiomas=[])
        for aviso in eliminatorios(pide, perfil, d.CV):
            clave = "inglés" if "inglés" in aviso["requisito"].lower() else "carné"
            assert clave in texto.lower(), f"{titulo}: {aviso['mensaje']}"


def test_cada_cita_inventada_sale_del_cv_y_esta_en_su_documento():
    d = _datos()
    for documento, traza in ((d.CV, d.TRAZA_CV), (d.CARTA, d.TRAZA_CARTA)):
        assert traza
        for t in traza:
            linea = TrazaFrase.model_validate(t)
            assert linea.frase in documento
            assert all(c in d.CV for c in linea.citas), linea.frase


def test_la_cita_de_cada_oferta_es_una_frase_suya():
    d = _datos()
    for oferta in d.OFERTAS:
        cita = d.cita_de_oferta(oferta[5])
        assert cita in oferta[5] and len(cita.split()) > 1, oferta[0]
