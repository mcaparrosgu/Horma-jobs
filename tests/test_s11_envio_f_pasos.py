"""Spec 011, bloque F, T32 (RF-11.17b): los pasos fijos del portal de mentira. Con Chromium de verdad solo si
está Playwright (la imagen con navegador, o `uv run --with playwright`); sin él, esas pruebas se saltan."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import base64
import importlib.util
import socket
import threading

import pytest
import uvicorn
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import archivos  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_c_datos import clave  # noqa: F401

from horma.navegador_envio.pasos.mentira import ConductorDeMentira
from horma.web.portal_prueba import rutas

con_chromium = pytest.mark.skipif(not importlib.util.find_spec("playwright"), reason="sin Playwright")
PDF = base64.b64encode(b"%PDF-1.4 de mentira").decode()
FICHEROS = {"cv": PDF, "carta": PDF}
RESPUESTAS = [{"campo": c, "valor": v} for c, v in (
    ("nombre", "Lucía Ramos"), ("correo", "lucia@ejemplo.test"), ("telefono", None), ("cv", "cv.pdf"),
    ("carta", "carta.pdf"), ("privacidad", "marcada"))]


@pytest.fixture(scope="module")
def portal():
    """El portal de mentira en un puerto libre, anotando lo que le llega."""
    recibidos = []
    aplicacion = FastAPI()
    aplicacion.include_router(rutas.router)

    @aplicacion.middleware("http")
    async def anotar(request: Request, call_next):
        if request.method == "POST":
            recibidos.append(await request.body())
        return await call_next(request)

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{s.getsockname()[1]}"
    servidor = uvicorn.Server(uvicorn.Config(aplicacion, log_level="warning"))
    hilo = threading.Thread(target=servidor.run, kwargs={"sockets": [s]}, daemon=True)
    hilo.start()
    yield base, recibidos
    servidor.should_exit = True
    hilo.join(10)


@con_chromium
def test_envia_sube_los_dos_pdf_y_guarda_la_captura_de_gracias(portal):
    base, recibidos = portal
    recibidos.clear()
    hecho = ConductorDeMentira(base).enviar(f"{base}/_portal-prueba/normal", RESPUESTAS, FICHEROS,
                                            lambda: True)
    assert base64.b64decode(hecho["captura"]).startswith(b"\x89PNG")
    assert len(recibidos) == 1 and recibidos[0].count(b"%PDF-1.4") == 2


@con_chromium
def test_sin_permiso_no_pulsa(portal):
    base, recibidos = portal
    recibidos.clear()
    url = f"{base}/_portal-prueba/normal"
    assert ConductorDeMentira(base).enviar(url, RESPUESTAS, FICHEROS, lambda: False) is None
    assert recibidos == []


@con_chromium
def test_con_captcha_no_toca_nada(portal):
    base, recibidos = portal
    recibidos.clear()
    url = f"{base}/_portal-prueba/captcha"
    assert ConductorDeMentira(base).leer(url)["captcha"] is True
    pedidos = []
    hecho = ConductorDeMentira(base).enviar(url, RESPUESTAS, FICHEROS, lambda: pedidos.append(1) or True)
    assert hecho == {"captcha": True} and pedidos == [] and recibidos == []


def test_la_api_admite_el_formulario_con_los_dos_pdf(app):
    """El tope de tamaño de las peticiones corrientes (64 KB) no vale para el portal de mentira."""
    ficheros = {k: (f"{k}.pdf", b"%PDF" + b"0" * 100_000, "application/pdf") for k in ("cv", "carta")}
    assert TestClient(app).post("/_portal-prueba/normal", files=ficheros).status_code == 200
