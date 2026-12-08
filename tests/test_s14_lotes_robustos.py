"""Spec 014 · RF-14.18: un lote de más de 24 horas con respuestas no se pierde, y una oferta que falla al
guardarse no bloquea su lote. Modelo y API de lotes simulados: sin red ni gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_s14_t23_lotes import ANALISIS, Lotes, _estados, catalogo  # noqa: F401 - fixtures

from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from horma.web.queue import lotes as tarea
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.services import ofertas as servicio

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


def _envejecer(motor_migrador, horas=25):
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set lote_enviado_en = now() - make_interval(hours => :h)"),
                  {"h": horas})


def test_un_lote_de_mas_de_24_horas_con_respuestas_se_guarda_y_no_se_reenvia(
        motor_app, motor_migrador, catalogo):
    api = Lotes()
    tarea.avanzar(motor_app, api)
    _envejecer(motor_migrador)
    cuenta = tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    assert (cuenta["analizadas"], cuenta["devueltas"], cuenta["enviadas"]) == (3, 0, 0)
    assert len(api.enviados) == 1 and _estados(motor_app) == [("procesada", "hecho")] * 3


def test_un_lote_de_mas_de_24_horas_sin_respuestas_vuelve_a_la_cola(motor_app, motor_migrador, catalogo):
    api = Lotes()
    api.terminados = False
    tarea.avanzar(motor_app, api)
    _envejecer(motor_migrador)
    assert tarea.avanzar(motor_app, api)["devueltas"] == 3
    assert len(api.enviados) == 2  # y se vuelven a mandar


def test_una_oferta_que_falla_al_guardarse_no_bloquea_su_lote(motor_app, motor_migrador, catalogo,
                                                              monkeypatch):
    api = Lotes()
    tarea.avanzar(motor_app, api)
    servicio.recibir(motor_app, "Cajero\nTienda en Madrid.", fuente="arbeitnow", id_externo="nueva")
    original = repo_ofertas.guardar

    def guardar(s, oferta_id, *args, **kw):
        if oferta_id == catalogo[1]:
            raise RuntimeError("fallo al guardar")
        return original(s, oferta_id, *args, **kw)

    monkeypatch.setattr(repo_ofertas, "guardar", guardar)
    cuenta = tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    assert (cuenta["analizadas"], cuenta["enviadas"]) == (2, 1)  # el lote siguiente sale en la misma vuelta
    with sesion_sistema(motor_app) as s:
        filas = s.execute(text("select id, estado, analisis, motivo_error from ofertas order by id")).all()
    with motor_migrador.connect() as c:   # la app ya no lee `llm_llamadas` (RF-15.24)
        llamadas = c.execute(text("select count(*) from llm_llamadas")).scalar_one()
    assert [(f.estado, f.analisis) for f in filas[:3]] == [("procesada", "hecho"), ("error", "hecho"),
                                                          ("procesada", "hecho")]
    assert filas[1].motivo_error == "RuntimeError"
    assert llamadas == 3  # también la de la oferta que falló: ya se pagó
    assert tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))["analizadas"] == 1  # no se atasca
