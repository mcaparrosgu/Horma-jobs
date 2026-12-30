"""Spec 011, bloque F, T31 (RF-11.17 y 11.35d): el canal de navegador deja cada paso en la fila del envío y su
contenedor lo pide a la API con su clave. Aquí el navegador es de pega: sin Chromium."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import base64
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import archivos  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_c_datos import clave  # noqa: F401
from test_s11_envio_d_pasos import _fila, _listo, sin_red, variante  # noqa: F401

from horma import config
from horma.llm.simulado import ProveedorSimulado
from horma.navegador_envio import RUTA, Agente
from horma.web import portal_prueba
from horma.web.canales.navegador import CanalNavegador
from horma.web.services import aplicar, portales
from horma.web.services import ingesta as servicio_claves

RAIZ = Path(__file__).resolve().parents[1]
PNG = b"\x89PNG de pega"


def _clave(motor, alcance):
    return servicio_claves.crear_clave(motor, f"pega {alcance}", alcance)["clave"]


@pytest.fixture
def clave_envio(motor_app, monkeypatch):
    k = _clave(motor_app, "envio")
    monkeypatch.setenv("HORMA_CLAVE_ENVIO", k)
    monkeypatch.setattr(CanalNavegador, "CADA_S", 0.02)
    config.ajustes.cache_clear()
    yield k
    config.ajustes.cache_clear()


class ConductorDePega:
    """Hace de navegador con las mismas páginas del portal de mentira."""

    def __init__(self, antes_de_pedir=lambda: None):
        self.pulsado, self.rellenado, self.antes = [], None, antes_de_pedir

    def leer(self, url):
        variante = url.rsplit("/", 1)[1]
        if variante == "fallo_antes":
            raise ConnectionError
        html = portal_prueba.pagina(variante)
        return {"html": html, "captcha": "g-recaptcha" in html}

    def enviar(self, url, respuestas, ficheros, pedir_permiso):
        self.rellenado = ({r["campo"]: r["valor"] for r in respuestas},
                          {k: base64.b64decode(v)[:4] for k, v in ficheros.items()})
        self.antes()
        if not pedir_permiso():
            return None
        self.pulsado.append(url)
        if url.endswith("fallo_despues"):
            raise ConnectionError
        return {"captura": base64.b64encode(PNG).decode()}


class Contenedor:
    """El bucle del contenedor, en un hilo, contra la API de la prueba."""

    def __init__(self, app_, clave_, conductor):
        api = TestClient(app_, headers={"Authorization": f"Bearer {clave_}"})
        self.agente = Agente(api, conductor, "http://api:8000", dormir=lambda s: threading.Event().wait(0.02))
        self.parar, self.hilo = threading.Event(), threading.Thread(target=self._bucle, daemon=True)

    def _bucle(self):
        while not self.parar.is_set():
            if not self.agente.paso():
                self.parar.wait(0.02)

    def __enter__(self):
        self.hilo.start()
        return self

    def __exit__(self, *e):
        self.parar.set()
        self.hilo.join(10)


def _preparar(motor, u, envio):
    aplicar.preparar(motor, u, envio, ProveedorSimulado([]))
    return _fila(motor, u, envio)


def test_el_flujo_pasa_por_el_canal_de_navegador(app, motor_app, variante, clave_envio):
    _, _, u, _, envio = _listo(app, motor_app)
    pega = ConductorDePega()
    with Contenedor(app, clave_envio, pega):
        assert _preparar(motor_app, u, envio)["estado"] == "en_tanda"
        assert aplicar.enviar(motor_app, u, envio) == "enviada"
        assert aplicar.enviar(motor_app, u, envio) == "enviada"   # no repite
    fila = _fila(motor_app, u, envio)
    valores, adjuntos = pega.rellenado
    assert valores["nombre"] == "Lucía Ramos" and adjuntos == {"cv": b"%PDF", "carta": b"%PDF"}
    assert len(pega.pulsado) == 1 and bytes(fila["captura"]) == PNG and fila["paso"] is None


@pytest.mark.parametrize("caso, final", [("fallo_despues", "sin_confirmar"), ("captcha", "enviala_tu")])
def test_fallo_despues_de_pulsar_y_captcha(app, motor_app, variante, clave_envio, caso, final):
    variante(caso)
    _, _, u, _, envio = _listo(app, motor_app)
    pega = ConductorDePega()
    with Contenedor(app, clave_envio, pega):
        fila = _preparar(motor_app, u, envio)
        if caso == "captcha":
            assert fila["estado"] == final and pega.rellenado is None   # ni se toca
        else:
            assert aplicar.enviar(motor_app, u, envio) == final and len(pega.pulsado) == 1


def test_si_se_para_antes_de_pulsar_no_se_pulsa(app, motor_app, variante, clave_envio):
    c, h, u, _, envio = _listo(app, motor_app)
    pega = ConductorDePega(antes_de_pedir=lambda: c.post("/api/envio/parar", headers=h, json={}))
    with Contenedor(app, clave_envio, pega):
        _preparar(motor_app, u, envio)
        assert aplicar.enviar(motor_app, u, envio) != "enviada"
    assert pega.pulsado == [] and _fila(motor_app, u, envio)["enviado_en"] is None


def test_sin_contenedor_no_se_envia_y_el_paso_se_anula(app, motor_app, variante, clave_envio, monkeypatch):
    monkeypatch.setattr(CanalNavegador, "ESPERA_S", 0.2)
    _, _, u, _, envio = _listo(app, motor_app)
    fila = _preparar(motor_app, u, envio)
    assert fila["estado"] == "pendiente_de_ti" and fila["paso"] is None


def test_un_paso_pedido_no_se_hace_dos_veces_y_solo_con_la_clave_de_envio(app, motor_app, variante,
                                                                          clave_envio, monkeypatch):
    _, _, u, _, envio = _listo(app, motor_app)
    canal = CanalNavegador(motor_app, u, envio)
    paso = canal._pedir("leer_formulario", portales.url_del("mentira"))
    api = TestClient(app, headers={"Authorization": f"Bearer {clave_envio}"})
    assert api.post(RUTA).json()["id"] == paso["id"]
    assert api.post(RUTA).status_code == 204
    fin = f"{RUTA}/{envio}/{paso['id']}/resultado"
    assert api.post(fin, json={"html": "<p>"}).status_code == 204
    assert api.post(fin, json={"html": "otra"}).status_code == 409
    for alcance in ("ingesta", "ofertas"):
        ajena = {"Authorization": f"Bearer {_clave(motor_app, alcance)}"}
        assert TestClient(app).post(RUTA, headers=ajena).status_code == 403
    assert TestClient(app).post(RUTA).status_code == 401


def test_ni_la_api_ni_el_worker_importan_playwright():
    codigo = ("import sys, horma.web.main, horma.web.queue.worker; "
              "assert not [m for m in sys.modules if m.startswith('playwright')]")
    subprocess.run([sys.executable, "-c", codigo], check=True, cwd=RAIZ)


def test_el_contenedor_no_tiene_la_base_ni_la_clave_del_modelo():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    servicio = re.split(r"\n  (?=\S)", compose.split("\n  navegador-envio:")[1])[0].split("\nvolumes:")[0]
    assert "docker/navegador.Dockerfile" in servicio and "horma.navegador_envio" in servicio
    for prohibido in ("env_file", "DATABASE_URL", "ANTHROPIC", "POSTGRES", "HORMA_CLAVE_DATOS"):
        assert prohibido not in servicio
    prod = (RAIZ / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "horma-navegador" in prod.split("\n  navegador-envio:")[1].split("\n\n")[0]
