"""Spec 016, T06 (RF-16.13, RF-16.20 a 16.24): «Respuesta con dictado». Aquí, lo que no necesita navegador: la
decisión de modo, el tope de 5.000 caracteres, el consentimiento `dictado_nube` y que ninguna petición lleve
audio. El componente en un navegador, con `SpeechRecognition` simulado: `tests/dictado_navegador.js`."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma.web.db import sesion_de
from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _js(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _en_node(llamada):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no está instalado")
    js = _js("dictado.js")
    piezas = [re.search(rf"function {n}\(.*?\n\}}\n", js, re.S).group(0)
              for n in ("decidirDictado", "juntarDictado", "tiempoDictado")]
    topes = "const DICTADO_MAXIMO = 5000;\n"
    codigo = topes + "\n".join(piezas) + f"console.log(JSON.stringify({llamada}))"
    salida = subprocess.run([node, "-e", codigo], capture_output=True, text=True, check=True).stdout
    return json.loads(salida)


@pytest.mark.parametrize(("entrada", "modo"), [
    ({"api": False}, "sin_api"),
    ({"api": True, "local": "available"}, "local"),
    ({"api": True, "local": "downloadable"}, "descargar"),
    ({"api": True, "local": "downloadable", "descargaOfrecida": True}, "nube_pide_aviso"),
    ({"api": True, "local": "downloadable", "descargaOfrecida": True, "consentimiento": True}, "nube"),
    ({"api": True, "local": None}, "nube_pide_aviso"),
    ({"api": True, "local": "unavailable", "consentimiento": True}, "nube"),
])
def test_el_modo_de_dictado_sale_de_lo_que_ofrece_el_navegador(entrada, modo):
    assert _en_node(f"decidirDictado({json.dumps(entrada)})") == modo


def test_el_dictado_se_para_a_5000_caracteres():
    r = _en_node('juntarDictado("a".repeat(4990), " dictado de más de diez letras")')
    assert len(r["texto"]) == 5000 and r["lleno"] is True
    r = _en_node('juntarDictado("Hola", "mundo")')
    assert r == {"texto": "Hola mundo", "lleno": False}


def test_el_componente_dice_su_estado_con_texto_y_nunca_manda_audio():
    js = _js("dictado.js")
    for texto in ("Te estamos oyendo", "Lo ideal: lo que dirías en 1 o 2 minutos",
                  "Tu voz se convierte en texto en tu dispositivo y no sale de él.",
                  "Has llegado al máximo. En una entrevista real, intenta no pasar de 2 minutos.",
                  "En el móvil también puedes dictar con el micrófono de tu teclado.",
                  "Usar el dictado", "Prefiero escribir", "tu voz se envía a su fabricante"):
        assert texto in js, texto
    assert "aria-label" in js and 'DICTADO_IDIOMA = "es-ES"' in js
    assert "innerHTML" not in js
    # Solo pide el consentimiento y los signos del texto (RF-16.24b): sin audio, sin Blob ni MediaRecorder.
    assert js.count("api(") == 3 and "/api/cuenta/consentimientos" in js
    for prohibido in ("MediaRecorder", "getUserMedia", "Blob", "FormData", "formulario:"):
        assert prohibido not in js, prohibido


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.mark.bd
def test_aceptar_el_dictado_registra_el_consentimiento_y_retirarlo_vuelve_a_preguntar(app, motor_app):
    c, h, u = entrar(app, "ana")
    assert c.get("/api/cuenta/consentimientos").json() == []
    assert c.post("/api/cuenta/consentimientos", json={"tipo": "dictado_nube"}, headers=h).status_code == 204
    assert c.post("/api/cuenta/consentimientos", json={"tipo": "dictado_nube"}, headers=h).status_code == 204
    (vigente,) = c.get("/api/cuenta/consentimientos").json()   # no se duplica
    assert vigente["tipo"] == "dictado_nube" and vigente["version"]
    c.post(f"/api/cuenta/consentimientos/{vigente['id']}/retirar", headers=h)
    assert c.get("/api/cuenta/consentimientos").json() == []   # vuelve a preguntarse
    assert c.post("/api/cuenta/consentimientos", json={"tipo": "dictado_nube"}, headers=h).status_code == 204
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from consentimientos")).scalar_one() == 2


@pytest.mark.bd
def test_un_consentimiento_desconocido_o_sin_csrf_se_rechaza(app):
    c, h, _ = entrar(app, "ana")
    assert c.post("/api/cuenta/consentimientos", json={"tipo": "otro"}, headers=h).status_code == 422
    assert c.post("/api/cuenta/consentimientos", json={"tipo": "dictado_nube"}).status_code in (401, 403)
