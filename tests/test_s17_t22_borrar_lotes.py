"""Spec 017 · T22 (RF-17.45): borrar y cancelar lotes. Cliente de lotes simulado: sin red y sin gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from horma.llm.proveedor import Respuesta  # noqa: F401 - lo usa `Lotes`, de la 014
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from tests.test_s14_t23_lotes import Lotes, catalogo  # noqa: F401

pytestmark = [pytest.mark.bd, pytest.mark.lotes]

ALERTA = "ingesta_lote_sin_borrar"


class Nube(Lotes):
    """El cliente de la 014 con lo que añade T22: cancelar, borrar y listar."""

    def __init__(self):
        super().__init__()
        self.cancelados, self.borrados, self.listados = [], [], 0
        self.existentes: list[tuple[str, datetime]] = []
        self.falla_borrar = False

    def cancelar(self, lote_id):
        self.cancelados.append(lote_id)

    def borrar(self, lote_id):
        if self.falla_borrar:
            raise RuntimeError("sin red")
        if not self.terminados:
            return False
        self.borrados.append(lote_id)
        return True

    def listar(self):
        self.listados += 1
        return self.existentes


def _por_borrar(motor) -> dict[str, bool]:
    with sesion_sistema(motor) as s:
        return {i: c for i, c in s.execute(text("select lote_id, cancelar from lotes_por_borrar"))}


def _anotar(motor, lote_id, cancelar=False, hace_horas=0):
    with sesion_sistema(motor) as s:
        s.execute(text("insert into lotes_por_borrar (lote_id, cancelar, creado_en) "
                       "values (:l, :c, now() - make_interval(hours => :h))"),
                  {"l": lote_id, "c": cancelar, "h": hace_horas})


def _alertas(motor) -> list[tuple[str, str]]:
    with sesion_sistema(motor) as s:
        return [tuple(f) for f in s.execute(text("select tipo, coalesce(detalle, '') from alertas "
                                                 f"where tipo = '{ALERTA}'"))]


# --- Borrar lo recogido -------------------------------------------------------------------------------------
def test_lo_recogido_y_guardado_se_borra(motor_app, catalogo):
    from horma.web.queue import lotes as tarea

    api = Nube()
    tarea.avanzar(motor_app, api)
    assert _por_borrar(motor_app) == {}   # en camino no se anota nada
    assert tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))["analizadas"] == 3
    assert _por_borrar(motor_app) == {"lote-1": False}
    assert tarea.borrar_pendientes(motor_app, api)["borrados"] == 1
    assert api.borrados == ["lote-1"] and api.cancelados == [] and _por_borrar(motor_app) == {}


def test_si_guardar_falla_no_se_anota_ni_se_borra(motor_app, catalogo, monkeypatch):
    from horma.web.queue import lotes as tarea

    api = Nube()
    tarea.avanzar(motor_app, api)
    original = tarea._analizar
    cuantas = []

    def falla_en_la_segunda(*a, **k):
        cuantas.append(1)
        if len(cuantas) == 2:
            raise RuntimeError("la base no responde")
        return original(*a, **k)

    monkeypatch.setattr(tarea, "_analizar", falla_en_la_segunda)
    with pytest.raises(RuntimeError):
        tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    assert _por_borrar(motor_app) == {} and tarea.borrar_pendientes(motor_app, api)["borrados"] == 0
    assert api.borrados == []
    monkeypatch.setattr(tarea, "_analizar", original)   # a la vuelta siguiente se recoge lo que falta
    tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    tarea.borrar_pendientes(motor_app, api)
    assert api.borrados == ["lote-1"]


# --- Si el borrado falla ------------------------------------------------------------------------------------
def test_un_borrado_que_falla_se_repite_y_a_las_24_horas_sale_la_alerta_sin_identificadores(motor_app):
    from horma.web.queue import lotes as tarea

    api = Nube()
    api.falla_borrar = True
    _anotar(motor_app, "msgbatch_secreto")
    for _ in range(2):   # cada vuelta lo intenta de nuevo; antes de las 24 h, sin alerta
        assert tarea.borrar_pendientes(motor_app, api)["borrados"] == 0
    assert _por_borrar(motor_app) == {"msgbatch_secreto": False} and _alertas(motor_app) == []
    with sesion_sistema(motor_app) as s:
        s.execute(text("update lotes_por_borrar set creado_en = now() - interval '25 hours'"))
    tarea.borrar_pendientes(motor_app, api)
    tarea.borrar_pendientes(motor_app, api)   # una sola alerta al día
    assert len(_alertas(motor_app)) == 1 and "msgbatch" not in _alertas(motor_app)[0][1]
    with sesion_sistema(motor_app) as s:
        fila = s.execute(text(f"select valor, umbral from alertas where tipo = '{ALERTA}'")).one()
    assert (fila.valor, fila.umbral) == (1, 24)
    api.falla_borrar = False   # en cuanto se puede, se borra y la anotación desaparece
    tarea.borrar_pendientes(motor_app, api)
    assert api.borrados == ["msgbatch_secreto"] and _por_borrar(motor_app) == {}


# --- Cancelar -----------------------------------------------------------------------------------------------
def test_un_lote_en_marcha_se_cancela_y_solo_se_borra_cuando_ha_terminado(motor_app):
    from horma.web.queue import lotes as tarea

    api = Nube()
    api.terminados = False
    _anotar(motor_app, "lote-9", cancelar=True)
    assert tarea.borrar_pendientes(motor_app, api)["borrados"] == 0
    assert api.cancelados == ["lote-9"] and api.borrados == [] and "lote-9" in _por_borrar(motor_app)
    api.terminados = True
    assert tarea.borrar_pendientes(motor_app, api)["borrados"] == 1
    assert api.borrados == ["lote-9"] and _por_borrar(motor_app) == {}


def test_al_devolver_por_24_horas_el_lote_se_cancela_y_se_borra_al_terminar(motor_app, catalogo):
    from horma.web.queue import lotes as tarea

    api = Nube()
    api.terminados = False
    tarea.avanzar(motor_app, api)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ofertas set lote_enviado_en = now() - interval '25 hours'"))
    assert tarea.avanzar(motor_app, api)["devueltas"] == 3
    assert _por_borrar(motor_app) == {"lote-1": True}
    tarea.borrar_pendientes(motor_app, api)
    assert api.cancelados == ["lote-1"] and api.borrados == []
    api.terminados = True
    tarea.borrar_pendientes(motor_app, api)
    assert api.borrados == ["lote-1"] and _por_borrar(motor_app) == {}


# --- El barrido diario --------------------------------------------------------------------------------------
def test_el_barrido_cancela_un_lote_sin_anotar_de_mas_de_una_hora_y_no_toca_los_demas(motor_app, catalogo):
    from horma.web.queue import lotes as tarea

    api = Nube()
    api.terminados = False
    tarea.avanzar(motor_app, api)   # «lote-1»: el catálogo lo tiene en camino, anotado en sus ofertas
    _anotar(motor_app, "anotado")
    ahora = datetime.now(UTC)
    api.existentes = [("lote-1", ahora - timedelta(hours=5)), ("anotado", ahora - timedelta(hours=5)),
                      ("reciente", ahora - timedelta(minutes=30)), ("ajeno", ahora - timedelta(hours=2))]
    assert tarea.barrido(motor_app, api, ahora) == 1
    assert _por_borrar(motor_app) == {"anotado": False, "ajeno": True}   # «ajeno», a cancelar y borrar
    assert api.cancelados == [] and api.borrados == []   # lo hace la vuelta siguiente
    assert tarea.barrido(motor_app, api, ahora) == 0


def test_el_barrido_diario_solo_corre_con_lotes_usuarias_encendido(motor_app, monkeypatch):
    from horma.web.queue import worker

    api = Nube()
    monkeypatch.setattr(worker.lotes, "cliente_por_defecto", lambda: api)
    for encendido, esperado in ((False, 0), (True, 1)):
        monkeypatch.setattr(worker, "ajustes", lambda e=encendido: SimpleNamespace(lotes_usuarias=e))
        worker._barrido_lotes(motor_app, datetime.now)
        assert api.listados == esperado
    assert worker.CERROJOS["barrido_lotes"] == 1800116
    periodica = next(p for p in worker.PERIODICAS if p.nombre == "barrido_lotes")
    assert periodica.cada() == 86400.0


def test_la_vuelta_borra_aunque_el_analisis_por_lotes_este_apagado(motor_app, catalogo, monkeypatch):
    from horma.web.queue import worker

    api = Nube()
    monkeypatch.setattr(worker.lotes, "cliente_por_defecto", lambda: api)
    monkeypatch.setattr(worker, "ajustes",
                        lambda: SimpleNamespace(horma_ingesta_lotes=False, lotes_usuarias=False))
    _anotar(motor_app, "viejo-1")
    worker._lotes(motor_app, datetime.now)
    assert api.borrados == ["viejo-1"] and api.enviados == []   # borra, pero no manda nada nuevo


# --- La migración -------------------------------------------------------------------------------------------
def test_la_migracion_0080_baja_y_sube_y_conserva_los_tipos_de_alerta(bd_migrada, motor_app):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine
    from sqlalchemy.exc import IntegrityError

    from tests.conftest import RAIZ

    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    e = create_engine(bd_migrada[1])
    existe = text("select to_regclass('public.lotes_por_borrar') is not null")
    try:
        command.downgrade(cfg, "0070")
        with e.connect() as c:
            assert not c.execute(existe).scalar_one()
    finally:
        command.upgrade(cfg, "head")
    with e.connect() as c:
        assert c.execute(existe).scalar_one()
    e.dispose()
    with sesion_sistema(motor_app) as s:   # los valores de la 0070 (cobro) y los anteriores siguen valiendo
        for tipo in ("gasto_dia", "envio_avisame", "cobro_importe", "cobro_disputa", ALERTA):
            s.execute(text("insert into alertas (tipo, valor, umbral) values (:t, 1, 0)"), {"t": tipo})
    with pytest.raises(IntegrityError), sesion_sistema(motor_app) as s:
        s.execute(text("insert into alertas (tipo, valor, umbral) values ('no_existe', 1, 0)"))
    from horma.web.db import sesion_de

    with sesion_de(motor_app, 1) as s:   # una usuaria no ve la tabla: es del sistema
        assert s.execute(text("select count(*) from lotes_por_borrar")).scalar_one() == 0


# --- El cliente de Anthropic --------------------------------------------------------------------------------
class _Api:
    def __init__(self, estado="ended"):
        self.estado, self.llamadas = estado, []

    def retrieve(self, lote_id):
        self.llamadas.append("retrieve")
        return SimpleNamespace(processing_status=self.estado)

    def cancel(self, lote_id):
        self.llamadas.append("cancel")

    def delete(self, lote_id):
        self.llamadas.append("delete")

    def list(self, limit=None):
        return [SimpleNamespace(id="a", created_at=datetime(2026, 12, 1, tzinfo=UTC))]


def _cliente(api):
    from horma.llm.anthropic_proveedor import LotesAnthropic

    c = LotesAnthropic("clave-falsa")
    c._lotes = api
    return c


def test_anthropic_cancela_solo_lo_que_esta_en_marcha():
    for estado, cancela in (("in_progress", True), ("canceling", False), ("ended", False)):
        api = _Api(estado)
        _cliente(api).cancelar("x")
        assert ("cancel" in api.llamadas) is cancela


def test_anthropic_solo_borra_un_lote_terminado():
    api = _Api("in_progress")
    assert _cliente(api).borrar("x") is False and "delete" not in api.llamadas
    api = _Api("ended")
    assert _cliente(api).borrar("x") is True and "delete" in api.llamadas


def test_anthropic_un_lote_ya_borrado_cuenta_como_borrado():
    import anthropic
    import httpx

    class Borrado(_Api):
        def retrieve(self, lote_id):
            respuesta = httpx.Response(404, request=httpx.Request("GET", "http://x"))
            raise anthropic.NotFoundError("no existe", response=respuesta, body=None)

    assert _cliente(Borrado()).borrar("x") is True
    _cliente(Borrado()).cancelar("x")   # tampoco falla al cancelar


def test_anthropic_lista_los_lotes_con_su_fecha():
    assert _cliente(_Api()).listar() == [("a", datetime(2026, 12, 1, tzinfo=UTC))]
