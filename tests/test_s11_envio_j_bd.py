"""Spec 011, bloque J, T62: cada oferta va a su portal y cada portal se pausa por separado (RF-11.41 y
11.41b), contra la base y las copias sin red."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _candidatura, _oferta, _perfil, archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, _catalogo, _con_correo, _preferencias, app  # noqa: F401
from test_s11_envio_c_datos import clave  # noqa: F401
from test_s11_envio_d_pasos import SIN_RESPUESTA, _fila, sin_red, variante  # noqa: F401
from test_s11_envio_h_tanda import en

from horma.llm.simulado import ProveedorSimulado
from horma.tools.resolver_destino import Destino
from horma.web.db import sesion_de, sesion_sistema
from horma.web.portal_prueba import teamtailor
from horma.web.services import aplicar, portales
from horma.web.services import envios as servicio

pytestmark = pytest.mark.bd
TEAMTAILOR = "https://bar.teamtailor.com/jobs/1"
PROPIO = "https://trabaja.bar.example/jobs/1"


@pytest.fixture
def fuente(motor_migrador):
    """Una fuente leída con el conector de Teamtailor."""
    with motor_migrador.begin() as s:
        i = s.execute(text(
            "insert into fuentes (nombre, web, url, mapeo, conector) values ('teamtailor-t62', "
            "'https://x.example', 'https://x.example/api', '{}', 'teamtailor') returning id")).scalar_one()
    yield i
    with motor_migrador.begin() as s:
        s.execute(text("update ofertas set fuente_id = null where fuente_id = :i"), {"i": i})
        s.execute(text("delete from fuentes where id = :i"), {"i": i})


def _situar(motor, oferta, url, fuente_id=None):
    with sesion_sistema(motor) as s:
        s.execute(text("update ofertas set url = :u, fuente_id = :f where id = :i"),
                  {"u": url, "f": fuente_id, "i": oferta})
    return oferta


def _pedir(app_, motor, *destinos):
    """Ana pide por mí una candidatura por cada (url, fuente)."""
    c, h, u = entrar(app_, "ana")
    _con_correo(motor, u)
    _perfil(motor, u)
    assert _activar(c, h).status_code == 204
    pedidos = []
    for url, fuente_id in destinos:
        cid = _candidatura(motor, u, _situar(motor, _oferta(motor), url, fuente_id))
        assert c.post(f"/api/envio/candidaturas/{cid}", headers=h).status_code == 204
        with sesion_de(motor, u) as s:
            pedidos.append(s.execute(text("select id from envios where candidatura_id = :c"),
                                     {"c": cid}).scalar_one())
    return c, h, u, pedidos


def _preparar(motor, u, envio):
    aplicar.preparar(motor, u, envio, ProveedorSimulado([SIN_RESPUESTA]))
    return _fila(motor, u, envio)


@pytest.mark.parametrize("url, con_fuente, portal", [
    (TEAMTAILOR, False, "teamtailor"), (PROPIO, True, "teamtailor"), (PROPIO, False, "mentira")])
def test_cada_oferta_recorre_el_envio_contra_su_portal(app, motor_app, variante, fuente, url, con_fuente,
                                                       portal):
    c, _, u, [envio] = _pedir(app, motor_app, (url, fuente if con_fuente else None))
    fila = _preparar(motor_app, u, envio)
    assert (fila["estado"], fila["portal"]) == ("en_tanda", portal)
    assert aplicar.enviar(motor_app, u, envio) == "enviada"
    captura = bytes(_fila(motor_app, u, envio)["captura"])
    assert (b"Copia de prueba" in captura) is (portal == "teamtailor")
    [r] = c.get("/api/envio/registro").json()
    assert r["portal"] == portal


def test_la_pausa_de_un_portal_no_para_al_otro(app, motor_app, variante):
    _, _, u, [uno, otro] = _pedir(app, motor_app, (TEAMTAILOR, None), (PROPIO, None))
    portales.pausar(motor_app, "teamtailor", "prueba", fallos=1)
    assert _preparar(motor_app, u, uno)["estado"] == "enviala_tu"
    assert _preparar(motor_app, u, otro)["estado"] == "en_tanda"


def test_la_vigilancia_pausa_solo_el_portal_que_cambia(app, motor_app, variante, monkeypatch):
    monkeypatch.setitem(portales.FORMA["teamtailor"], "candidate[dni]", "texto")
    portales.vigilar(motor_app, en(14, 7))
    with sesion_sistema(motor_app) as s:
        pausas = dict(s.execute(text("select portal, en_pausa from portales_envio")).all())
    assert pausas == {"mentira": False, "teamtailor": True}


def test_un_formulario_que_pide_algo_desconocido_es_enviala_tu(app, motor_app, variante, monkeypatch):
    original = teamtailor.pagina
    monkeypatch.setattr(teamtailor, "pagina", lambda v: original(v).replace(
        "<button>", '<input type="color" name="candidate[color]" required><button>'))
    _, _, u, [envio] = _pedir(app, motor_app, (TEAMTAILOR, None))
    fila = _preparar(motor_app, u, envio)
    assert (fila["estado"], fila["motivo"]) == ("enviala_tu", aplicar.SIN_SOPORTE)


def test_la_regla_y_la_medicion_reconocen_el_dominio_propio(app, motor_app, fuente):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _perfil(motor_app, u)
    _preferencias(c, h, puestos=["Camarera"])
    si = _catalogo(motor_app, "Camarera de sala", "Bar Uno", PROPIO, 90, u)
    _situar(motor_app, si, PROPIO, fuente)
    _catalogo(motor_app, "Camarera de barra", "Bar Dos", "https://otra.example/2", 90, u)
    _activar(c, h, puestos=["Camarera"])
    assert [o["id"] for o in c.get("/api/envio/entran").json()["ofertas"]] == [si]

    def nada(url):
        return Destino(portal=None, automatico=False, motivo="x")

    filas = {f["portal"]: f["ofertas"] for f in servicio.medir_destinos(motor_app, nada)["filas"]}
    assert filas == {"Teamtailor": 1, "No automático": 1}

    portales.pausar(motor_app, "teamtailor", "prueba", fallos=1)   # la regla respeta esa pausa
    assert c.get("/api/envio/entran").json()["ofertas"] == []
