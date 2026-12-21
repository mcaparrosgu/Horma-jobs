"""Fallos de la ingesta del 20-dic (014): descargas cortadas por el límite, pausa por errores y cierre con 409."""
# ruff: noqa: F811, F401, E501 - las fixtures de pytest se importan y se reciben con el mismo nombre
import asyncio
import subprocess
from types import SimpleNamespace

from scrapy import Request
from scrapy.exceptions import DownloadTimeoutError
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ajustes_prueba, app, cliente  # noqa: F401 - fixtures
from test_s14_t20_servidor import _pasada, _sql, fuente

from horma.ingesta import ErrorApi, en_subproceso, middlewares
from horma.ingesta.middlewares import Reacciones
from horma.schemas.fuente import Fuente
from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo
from horma.web.services import ingesta as servicio


def _reintentar(peticion, excepcion=None):
    async def uno():
        return await Reacciones(None).process_exception(peticion, excepcion or DownloadTimeoutError("30 s"))
    return asyncio.run(uno())


def test_una_descarga_cortada_por_el_limite_se_reintenta_con_espera(monkeypatch):
    """Arbeitnow, Cloudflare e Himalayas fallaron una vez por una respuesta lenta suelta: RT-17, espera y reintento."""
    esperas = []

    async def dormir(s):
        esperas.append(s)

    monkeypatch.setattr(middlewares, "sleep", dormir)
    peticion = Request("https://www.arbeitnow.com/api/job-board-api?page=3")
    nueva = _reintentar(peticion)
    assert nueva.url == peticion.url and nueva.meta["reintentos"] == 1 and len(esperas) == 1


def test_tras_tres_reintentos_el_corte_sigue_como_error(monkeypatch):
    async def dormir(s):
        pass

    monkeypatch.setattr(middlewares, "sleep", dormir)
    peticion = Request("https://www.arbeitnow.com/x", meta={"reintentos": middlewares.REINTENTOS})
    assert _reintentar(peticion) is None


def test_otros_errores_no_se_reintentan():
    assert _reintentar(Request("https://www.arbeitnow.com/x"), ValueError("otro")) is None


# --- la pausa por tres errores no cuenta los de antes de reactivar la fuente ----------------------------

def test_reactivar_una_fuente_pausada_empieza_la_cuenta_de_errores_de_cero(motor_app, fuente):
    for _ in range(3):
        _pasada(motor_app, completa=False, motivo="a → 503")
    assert _sql(motor_app, "select estado from fuentes where id=:i", i=fuente) == [("pausada",)]
    with sesion_sistema(motor_app) as s:
        fila = repo.fuente(s, fuente_id=fuente)
    actual = Fuente(**{k: v for k, v in fila.items() if k in Fuente.model_fields} | {"activa": True})
    servicio.actualizar_fuente(motor_app, fuente, actual)
    _pasada(motor_app, completa=False, motivo="a → 503")
    assert _sql(motor_app, "select activa, estado from fuentes where id=:i", i=fuente) == [(True, "activa")]
    for _ in range(2):  # con tres errores nuevos seguidos, sí pausa
        _pasada(motor_app, completa=False, motivo="a → 503")
    assert _sql(motor_app, "select estado from fuentes where id=:i", i=fuente) == [("pausada",)]


# --- Himalayas, 19-dic: la API ya había dado la ejecución por cortada y el cierre recibió un 409 -------
def test_cerrar_una_ejecucion_que_la_api_ya_dio_por_cortada_no_es_un_fallo(monkeypatch, caplog):
    class ApiCortada:
        def cerrar(self, ejecucion_id, **numeros):
            raise ErrorApi(f"POST /api/ingesta/ejecuciones/{ejecucion_id}/fin → 409: no está en curso")

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    en_subproceso(ApiCortada(), {"fuente": {"via": "api"}, "ejecucion": {"id": 1195}})  # no lanza
    assert any("ya estaba cerrada" in m for m in caplog.messages)


# --- Hacesfalta: su ficha ya no lleva JobPosting y su ventana de acceso es un modal (falso «pide sesión») --
from test_s14_feed_xml import _pasada as _pasada_feed  # noqa: E402
from test_s14_feed_xml import _semilla, _xml  # noqa: E402

from horma.ingesta.middlewares import bloqueo  # noqa: E402

BASE = "www.hacesfalta.org/oportunidades/remuneradas"
FEED = (f"<rss><channel><item><title>x</title><link>https://{BASE}/detalle/?IdOportunidad=7</link><id>7</id>"
        "</item></channel></rss>")
MODAL = ('<div class="modal"><div class="modal-body"><div v-if="formulario"><input type="text" name="email">'
         '<input type="password" placeholder="Contraseña"></div></div></div>')


def _ficha(aviso=""):
    return ('<div class="row"><div class="col-md-9" id="cuerpo-detalle"><h1 class="display-5">Gobernanta</h1>'
            '<div class="caja-resumen col"><div class="row"><div><span>País</span></div><div><span> España </span></div></div>'
            '<div class="row"><div><span>Provincia</span></div><div><span> Murcia - Murcia </span></div></div>'
            '<div class="row"><div><span>Fecha límite Inscripción</span></div><div><span> 07/02/2027 </span></div></div>'
            '<a id="cphContenido_OngRatingDetalle_aOng" href="/x">ONG Inventada</a></div>'
            f'{aviso}<h2>Objetivo</h2><p>Cuidado del hogar de menores.</p><button>Inscribirme</button></div>'
            f'<div id="publicidad">Anuncio</div></div>{MODAL}')


def test_un_password_dentro_de_la_ventana_de_acceso_no_es_un_inicio_de_sesion():
    assert bloqueo(_ficha(), acceso_en_ventana=True) is None
    assert bloqueo(MODAL, acceso_en_ventana=True) is None
    assert bloqueo(MODAL, acceso_en_ventana=False) == "la página pide iniciar sesión"
    assert bloqueo('<form><input type="password"></form>', acceso_en_ventana=True) is not None


def test_hacesfalta_lee_una_ficha_sin_jobposting_con_su_ventana_de_acceso():
    api, fin, _ = _pasada_feed(_semilla("hacesfalta"), {f"{BASE}/buscador/rss.aspx": _xml(FEED),
                                                        f"{BASE}/detalle/": _ficha()})
    (o,) = api.publicadas
    assert not api.paradas and fin["completa"]
    assert "Gobernanta" in o.texto and "ONG Inventada" in o.texto and "Murcia" in o.texto
    assert "Cuidado del hogar" in o.texto and "Anuncio" not in o.texto and "Inscribirme" not in o.texto
    assert o.caduca.date().isoformat() == "2027-02-07"


def test_hacesfalta_retira_la_oferta_que_ya_se_ha_cubierto():
    api, fin, _ = _pasada_feed(_semilla("hacesfalta"), {
        f"{BASE}/buscador/rss.aspx": _xml(FEED),
        f"{BASE}/detalle/": _ficha("<p>Esta oportunidad ya se ha cubierto.</p>")})
    assert not api.publicadas and not api.paradas
