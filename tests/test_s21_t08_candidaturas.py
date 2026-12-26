"""Spec 021, T08 (RF-21.40 a 21.43): una sola lista de candidaturas, con «Te toca a ti» primero.

El reparto en chips se ejecuta con node sobre `textos.js`; el resto de la pantalla,
sobre el texto de los archivos."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
CHIPS = ["toca", "marcha", "enviadas", "cerradas"]
CASOS = [   # (estado, preparacion, espera, con envío parado) -> chip
    (("borrador", "en_curso", None, False), "marcha"),
    (("borrador", "en_espera", "manana", False), "marcha"),
    (("borrador", "en_espera", "guardada", False), "marcha"),
    (("borrador", "lista", None, False), "toca"),
    (("borrador", "pendiente_de_ti", None, False), "toca"),
    (("borrador", "error", None, False), "toca"),
    (("aprobada", "lista", None, False), "toca"),
    (("enviada", "lista", None, False), "enviadas"),
    (("entrevista", "lista", None, False), "enviadas"),
    (("cerrada", "lista", None, False), "cerradas"),
    (("enviada", "lista", None, True), "toca"),   # RF-11.10: un envío parado, siempre en «Te toca»
]


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_cada_estado_cae_en_un_solo_chip():
    js = _leer("textos.js") + (
        "\nconst casos = " + json.dumps([c for c, _ in CASOS]) + ";"
        "\nconsole.log(JSON.stringify([Object.keys(CHIPS_CANDIDATURAS),"
        " casos.map(([estado, preparacion, espera, parado]) =>"
        " chipDe({ estado, preparacion, espera }, parado))]));")
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", check=True)
    claves, chips = json.loads(r.stdout)
    assert claves == CHIPS
    assert chips == [chip for _, chip in CASOS]


def test_una_sola_lista_con_chips_y_sin_tablero():
    html, js = _leer("candidaturas.html"), _leer("candidaturas.js")
    assert 'id="chips"' in html and 'id="lista"' in html
    for viejo in ('id="tablero"', 'id="pendientes"', 'id="para"', 'id="enviadas"', 'id="tuyas"'):
        assert viejo not in html
    assert "chipDe(" in js and '"aria-pressed"' in js
    assert ".tablero" not in _leer("estilo.css") and ".columna" not in _leer("estilo.css")


def test_te_toca_dice_que_hacer_con_un_boton():
    js, textos = _leer("candidaturas.js"), _leer("textos.js")
    assert "/reintentar" in js and "map(bloquePendientes)" in js
    for boton in ('"Revisar"', '"Abrir"', '"Reintentar"'):
        assert boton in textos


def test_el_envio_ocupa_una_linea_y_parar_todo_no_se_pliega():
    js = _leer("pendientes.js")
    bloque = js[js.index("function pintarBloque"):]
    assert "t.hoy(b.enviadas_hoy, b.tope)" in bloque
    assert 'botonDePendiente(t.pararTodo, "secundario"' in bloque
    assert "b.activo || enTanda" in bloque   # a la vista con el envío activo y durante una tanda
    assert 'nodo("details"' not in bloque and "TEXTOS.envio.registro.prueba" in bloque
    assert 'ajustes: "Ajustes"' in _leer("textos.js")


def test_el_registro_sale_en_su_candidatura_y_la_prueba_en_cada_envio():
    js = _leer("pendientes.js")
    assert "function bloqueEnvio" in js and "t.ver" in js
    assert js.count('envio.modo === "prueba"') == 2   # en el registro y en lo pendiente
    assert "bloqueEnvio(" in _leer("candidaturas.js")


def test_el_ejemplo_solo_sin_candidaturas():
    assert "accionesGratuito(cargar, { ejemplo: !cargadas.total })" in _leer("candidaturas.js")
    assert "ejemplo = true" in _leer("uso.js")
