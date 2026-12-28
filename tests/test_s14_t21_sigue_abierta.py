"""Spec 014 · T21 (RF-14.20, 14.21): antes de redactar se comprueba por código; una cerrada no llama al
modelo."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import httpx
import pytest
from sqlalchemy import text
from test_f3_t12_t13_bd_worker import _candidatura, _encolar, _oferta, _perfil_y_cv_base, _usuarias

from horma.llm.simulado import ProveedorSimulado
from horma.tools import descargar, sigue_abierta
from horma.tools.sigue_abierta import motivo_cierre
from horma.web.db import sesion_de, sesion_sistema
from horma.web.queue import worker

PUBLICA = lambda host: ["93.184.216.34"]  # noqa: E731


def _transporte(rutas, pedidas):
    def responder(request):
        pedidas.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return rutas.get(str(request.url), httpx.Response(200, text="<h1>Dependiente</h1>"))
    return httpx.MockTransport(responder)


def _motivo(url, rutas=None, pedidas=None):
    return motivo_cierre(url, transporte=_transporte(rutas or {}, [] if pedidas is None else pedidas),
                         resolver=PUBLICA)


@pytest.mark.parametrize("respuesta", [
    httpx.Response(404), httpx.Response(410),
    httpx.Response(200, text="<p>Esta oferta ya no está disponible.</p>"),
    httpx.Response(200, text="<p>This job is no longer accepting applications</p>"),
])
def test_404_410_o_una_pagina_que_lo_dice(respuesta):
    assert _motivo("https://a.es/1", {"https://a.es/1": respuesta})


@pytest.mark.parametrize("respuesta", [httpx.Response(200, text="<p>Buscamos dependiente</p>"),
                                       httpx.Response(429), httpx.Response(503), httpx.Response(403)])
def test_ante_la_duda_sigue_abierta(respuesta):
    assert _motivo("https://a.es/1", {"https://a.es/1": respuesta}) is None


def test_pide_con_el_user_agent_de_horma_y_respeta_el_robots():
    agentes, pedidas = [], []

    def responder(request):
        agentes.append(request.headers["user-agent"])
        pedidas.append(request.url.path)
        return httpx.Response(200, text="User-agent: *\nDisallow: /")

    assert motivo_cierre("https://a.es/1", transporte=httpx.MockTransport(responder),
                         resolver=PUBLICA) is None
    assert pedidas == ["/robots.txt"] and agentes == ["HormaBot/0.1 (robot@hormajobs.com)"]


@pytest.mark.parametrize("url", ["https://www.linkedin.com/jobs/view/1", "https://es.indeed.com/viewjob?jk=1",
                                 "https://www.infojobs.net/x/of-i1"])
def test_en_linkedin_indeed_e_infojobs_no_se_pide_nada(url):
    pedidas = []
    assert _motivo(url, pedidas=pedidas) is None and pedidas == []


def test_una_redireccion_a_una_direccion_local_se_corta():
    pedidas = []
    salto = httpx.Response(302, headers={"Location": "https://127.0.0.1/x"})
    assert _motivo("https://a.es/1", {"https://a.es/1": salto}, pedidas) is None
    assert not [p for p in pedidas if "127.0.0.1" in p]


def test_la_descarga_de_condiciones_tambien_valida_cada_salto():
    pedidas = []
    salto = httpx.Response(302, headers={"Location": "https://127.0.0.1/x"})
    with pytest.raises(descargar.Prohibida):
        descargar.descargar_http("https://a.es/1", transporte=_transporte({"https://a.es/1": salto}, pedidas),
                                 resolver=PUBLICA)
    assert pedidas == ["https://a.es/1"]


# --- en el worker ------------------------------------------------------------------------------
@pytest.mark.bd
@pytest.mark.parametrize("tipo", ["candidatura", "puntuar_una"])
def test_una_oferta_cerrada_no_se_puntua_ni_se_redacta_ni_llama_al_modelo(motor_app, bd_limpia, tipo):
    u, _ = _usuarias(motor_app)
    oferta = _oferta(motor_app)
    _perfil_y_cv_base(motor_app, u)
    entidad = _candidatura(motor_app, u, oferta) if tipo == "candidatura" else oferta
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ofertas set cerrada_en = now() where id = :i"), {"i": oferta})
    _encolar(motor_app, u, tipo, entidad)
    proveedor = ProveedorSimulado([])
    assert worker.procesar_una(motor_app, proveedor) == "error"
    assert proveedor.llamadas == []
    with sesion_de(motor_app, u) as s:
        motivo = s.execute(text("select motivo_error from tareas")).scalar_one()
    assert motivo == worker.MOTIVO_CERRADA


@pytest.mark.bd
def test_si_su_pagina_ya_no_existe_se_retira_antes_de_redactar(motor_app, bd_limpia, monkeypatch):
    u, _ = _usuarias(motor_app)
    oferta = _oferta(motor_app)
    _perfil_y_cv_base(motor_app, u)
    cid = _candidatura(motor_app, u, oferta)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ofertas set url = 'https://a.es/1' where id = :i"), {"i": oferta})
    monkeypatch.setattr(sigue_abierta, "motivo_cierre", lambda url, **kw: "responde 404")
    _encolar(motor_app, u, "candidatura", cid)
    proveedor = ProveedorSimulado([])
    assert worker.procesar_una(motor_app, proveedor) == "error" and proveedor.llamadas == []
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select cerrada_en is not null from ofertas")).scalar_one()
