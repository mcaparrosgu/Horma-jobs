"""Spec 011, bloque J, T60: la copia del formulario de Teamtailor y sus variantes (RF-11.37d y 11.38).
`fixtures/teamtailor_esqueleto.json` es lo único que se guardó de la página real (RF-11.37c): nombres
internos, tipos, orden y formatos, con los números inventados."""
import json
import re
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from horma import config
from horma.tools.esqueleto_formulario import esqueleto
from horma.web.portal_prueba import VARIANTES, rutas, teamtailor

ESQUELETO = json.loads((Path(__file__).parent / "fixtures" / "teamtailor_esqueleto.json").read_text("utf-8"))
BASE = "/_portal-prueba/teamtailor"
ENVIADO = {"candidate[resume_remote_url]": f"{BASE}/archivo/cv.pdf", "candidate[consent_given]": "1",
           "candidate[first_name]": "Lucía"}
FUERA = re.compile(r"https?:|(?<![:\w])//\w|[\w.+-]+@[\w-]+\.\w+|\+?\d[\d \-]{7,}\d")


@pytest.fixture(autouse=True)
def prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "prueba")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


@pytest.fixture
def web():
    app = FastAPI()
    app.include_router(rutas.router)
    return TestClient(app)


def _campos(variante):
    return esqueleto(teamtailor.pagina(variante))["formularios"][0]["campos"]


def test_la_copia_tiene_los_mismos_campos_tipos_y_orden_que_el_esqueleto():
    copia = esqueleto(teamtailor.pagina("normal"))
    assert copia["formularios"] == ESQUELETO["formularios"]
    assert not copia["captcha"] and not copia["cuenta"]


def test_cada_variante_anade_su_caso():
    normal = {c["nombre"] for c in _campos("normal")}
    for variante in ("pregunta", "consentimiento", "declaracion", "dato"):
        extra = [c for c in _campos(variante) if c["nombre"] not in normal]
        assert len(extra) == 1 and extra[0]["obligatorio"], variante
    assert esqueleto(teamtailor.pagina("captcha"))["captcha"]
    for variante in ("normal", "fallo_despues"):
        assert {c["nombre"] for c in _campos(variante)} == normal
    with pytest.raises(KeyError):
        teamtailor.pagina("inventada")


def test_las_ocho_variantes_responden_y_dicen_que_son_una_copia(web):
    assert len(VARIANTES) == 8
    for variante in VARIANTES:
        url = f"{BASE}/{variante}"
        if variante == "fallo_antes":
            assert web.get(url).status_code == 503 and web.post(url, data=ENVIADO).status_code == 503
            continue
        leida = web.get(url)
        assert leida.status_code == 200 and "Copia de prueba" in leida.text, variante
        enviada = web.post(url, data=ENVIADO)
        if variante == "fallo_despues":
            assert enviada.status_code == 503
        else:
            assert enviada.status_code == 200 and "Copia de prueba" in enviada.text
            assert "<h1>Gracias" in enviada.text and "Lucía" not in enviada.text   # ni un valor
    assert web.get(f"{BASE}/inventada").status_code == 404


def test_sin_el_cv_o_sin_aceptar_la_privacidad_no_da_las_gracias(web):
    for falta in ("candidate[resume_remote_url]", "candidate[consent_given]"):
        datos = {k: v for k, v in ENVIADO.items() if k != falta}
        r = web.post(f"{BASE}/normal", data=datos)
        assert r.status_code == 200 and "Gracias" not in r.text and "Copia de prueba" in r.text


def test_el_archivo_se_sube_aparte_y_solo_devuelve_su_direccion(web):
    r = web.post(f"{BASE}/subir", files={"archivo": ("cv.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 200 and r.json() == {"url": f"{BASE}/archivo/cv.pdf"}
    guion = web.get(f"{BASE}/subida.js")
    assert guion.status_code == 200 and "javascript" in guion.headers["content-type"]
    assert 'src="subida.js"' in teamtailor.pagina("normal")


def test_no_hay_direcciones_externas_correos_ni_telefonos(web):
    paginas = [teamtailor.pagina(v) for v in VARIANTES]
    paginas += [web.post(f"{BASE}/normal", data=ENVIADO).text, web.post(f"{BASE}/normal", data={}).text,
                web.get(f"{BASE}/subida.js").text]
    for pagina in paginas:
        assert not FUERA.search(pagina), FUERA.search(pagina)
        assert "teamtailor.com" not in pagina.casefold()


def test_fuera_del_modo_prueba_la_copia_no_existe(web, monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "real")
    config.ajustes.cache_clear()
    assert web.get(f"{BASE}/normal").status_code == 404
    assert web.post(f"{BASE}/normal", data=ENVIADO).status_code == 404
    assert web.get(f"{BASE}/subida.js").status_code == 404
    assert web.post(f"{BASE}/subir", files={"archivo": ("cv.pdf", b"%PDF", "application/pdf")}
                    ).status_code == 404
