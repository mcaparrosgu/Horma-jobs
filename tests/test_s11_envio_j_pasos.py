"""Spec 011, bloque J, T61 (RF-11.40): los pasos fijos de Teamtailor contra la copia. Con Chromium de verdad
solo si está Playwright (la CI, la imagen con navegador o `uv run --with playwright`); sin él, se saltan."""
import base64
import importlib.util
import socket
import threading
import time

import pytest
import uvicorn
from fastapi import FastAPI, Request

from horma import config
from horma.navegador_envio.pasos import ConductorPorPortal
from horma.navegador_envio.pasos.mentira import ConductorDeMentira
from horma.navegador_envio.pasos.teamtailor import ConductorDeTeamtailor
from horma.schemas.contacto import Contacto
from horma.tools.leer_formulario import leer_formulario
from horma.tools.responder_formulario import Datos, responder
from horma.web.main import CSP
from horma.web.portal_prueba import rutas

con_chromium = pytest.mark.skipif(not importlib.util.find_spec("playwright"), reason="sin Playwright")
PDF = base64.b64encode(b"%PDF-1.4 de mentira").decode()
FICHEROS = {"cv": PDF, "carta": PDF}
PROPIAS = {"candidate[answers_attributes][101][boolean]": "Sí",
           "candidate[answers_attributes][103][choices][]": "Tarde",
           "candidate[answers_attributes][104][text]": "Me gusta el trato con la gente."}


@pytest.fixture(autouse=True)
def prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "prueba")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


@pytest.fixture(scope="module")
def portal():
    """La copia en un puerto libre, con la CSP de Horma, anotando cada POST."""
    recibidos = []
    aplicacion = FastAPI()
    aplicacion.include_router(rutas.router)

    @aplicacion.middleware("http")
    async def anotar(request: Request, call_next):
        if request.method == "POST":
            recibidos.append((request.url.path, await request.body()))
        respuesta = await call_next(request)
        respuesta.headers["Content-Security-Policy"] = CSP
        return respuesta

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{s.getsockname()[1]}"
    servidor = uvicorn.Server(uvicorn.Config(aplicacion, log_level="warning"))
    hilo = threading.Thread(target=servidor.run, kwargs={"sockets": [s]}, daemon=True)
    hilo.start()
    yield base, recibidos
    servidor.should_exit = True
    hilo.join(10)


def _envios(recibidos):
    """Los POST del formulario (la subida de archivos va aparte)."""
    return [cuerpo for ruta, cuerpo in recibidos if not ruta.endswith("/subir")]


def _respuestas(conductor, url, sin=()):
    """Lo que Horma pondría en el formulario que lee el navegador."""
    formulario = leer_formulario(conductor.leer(url)["html"], "teamtailor")
    datos = Datos(contacto=Contacto(nombre="Lucía Ramos", telefono="+34 600 000 000", ciudad="Madrid"),
                  direccion="lucia@correo.test",
                  documentos={"cv": "cv.pdf", "carta": "carta.pdf", "carta_texto": "Hola, equipo."})
    valores = {r.campo: r.valor for r in responder(formulario, datos).respuestas} | PROPIAS
    return [{"campo": c, "valor": v} for c, v in valores.items() if c not in sin]


def test_cada_direccion_va_con_los_pasos_de_su_portal():
    por = ConductorPorPortal("http://api:8000")
    assert isinstance(por.de("http://api:8000/_portal-prueba/normal"), ConductorDeMentira)
    assert isinstance(por.de("http://api:8000/_portal-prueba/teamtailor/normal"), ConductorDeTeamtailor)
    assert isinstance(por.de("http://api:8000/_portal-prueba/captcha"), ConductorDeMentira)


@con_chromium
def test_envia_a_la_copia_sube_los_dos_pdf_y_guarda_la_captura(portal):
    base, recibidos = portal
    url = f"{base}/_portal-prueba/teamtailor/normal"
    conductor = ConductorPorPortal(base)
    recibidos.clear()
    empieza = time.monotonic()
    respuestas = _respuestas(conductor, url)
    hecho = conductor.enviar(url, respuestas, FICHEROS, lambda: True)
    assert time.monotonic() - empieza < 30   # RF-11: leer y rellenar, sin la espera a la tanda
    assert base64.b64decode(hecho["captura"]).startswith(b"\x89PNG")
    assert sum(cuerpo.count(b"%PDF-1.4") for _, cuerpo in recibidos) == 2
    [enviado] = _envios(recibidos)
    for trozo in (b"first_name%5D=Luc", b"resume_remote_url%5D=%2F_portal-prueba", b"file_remote_url%5D=%2F",
                  b"101%5D%5Bboolean%5D=true", b"choices%5D%5B%5D=2", b"consent_given%5D=1",
                  b"cover_letter%5D=Hola"):
        assert trozo in enviado, trozo
    assert b"consent_given_sms" not in enviado and b"consent_given_future" not in enviado


@con_chromium
def test_sin_permiso_no_pulsa(portal):
    base, recibidos = portal
    url = f"{base}/_portal-prueba/teamtailor/normal"
    conductor = ConductorDeTeamtailor(base)
    respuestas = _respuestas(conductor, url)
    recibidos.clear()
    assert conductor.enviar(url, respuestas, FICHEROS, lambda: False) is None
    assert _envios(recibidos) == []


@con_chromium
def test_con_captcha_no_toca_nada(portal):
    base, recibidos = portal
    url = f"{base}/_portal-prueba/teamtailor/captcha"
    conductor = ConductorDeTeamtailor(base)
    recibidos.clear()
    assert conductor.leer(url)["captcha"] is True
    pedidos = []
    hecho = conductor.enviar(url, [{"campo": "candidate[first_name]", "valor": "Lucía"}], FICHEROS,
                             lambda: pedidos.append(1) or True)
    assert hecho == {"captcha": True} and pedidos == [] and recibidos == []


@con_chromium
def test_sin_gracias_reconocible_no_hay_captura_ni_segundo_envio(portal):
    base, recibidos = portal
    url = f"{base}/_portal-prueba/teamtailor/normal"
    conductor = ConductorDeTeamtailor(base)
    respuestas = _respuestas(conductor, url, sin=("candidate[consent_given]",))
    recibidos.clear()
    assert conductor.enviar(url, respuestas, FICHEROS, lambda: True) == {}   # queda «sin confirmar»
    assert len(_envios(recibidos)) == 1
