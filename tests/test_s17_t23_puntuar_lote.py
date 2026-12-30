"""017, T23 (RF-17.39 a 17.42): `puntuar_lote` prepara las peticiones del `matcher`, las manda por la puerta
única en un lote de Anthropic y deja la tarea «en_lote». Base real, proveedor y cliente de lotes simulados:
sin red y sin gasto."""
# ruff: noqa: F811 - fixtures importadas
import json

import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, ofertas, perfil_hecho, usuaria  # noqa: F401

from horma.agents.matcher.agent import Matcher
from horma.web.db import sesion_sistema
from horma.web.queue import worker
from horma.web.repositories import tareas as repo_tareas

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


class NoLlama:
    """El lote no llama al modelo en vivo."""

    def generar(self, **kw):
        raise AssertionError("puntuar_lote no debe llamar al modelo en vivo")


class Lotes:
    def __init__(self):
        self.enviados: list[list[dict]] = []

    def enviar(self, peticiones):
        self.enviados.append(peticiones)
        return f"lote-{len(self.enviados)}"


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _encolar(motor_app, u):
    with sesion_sistema(motor_app) as s:
        return repo_tareas.encolar(s, u, "puntuar_lote", u, 1.0, 1, sola=True)


@pytest.fixture
def con_ofertas(app, motor_app, motor_migrador):
    entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    return u, ofertas(motor_migrador, 40)


def test_manda_un_lote_en_tandas_de_30_y_la_tarea_queda_en_lote(motor_app, motor_migrador, con_ofertas):
    u, ids = con_ofertas
    cliente = Lotes()
    _encolar(motor_app, u)
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente) == "en_lote"
    assert len(cliente.enviados) == 1
    peticiones = cliente.enviados[0]
    assert [p["id"] for p in peticiones] == ["0", "1"]   # número de orden, nunca el de la usuaria
    assert [len(json.loads(p["usuario"])["ofertas"]) for p in peticiones] == [30, 10]
    assert all(p["sistema"] == Matcher.prompt() and p["alias"] == "mayor" for p in peticiones)
    estado, lote = _sql(motor_migrador, "select estado, lote from tareas")[0]
    assert estado == "en_lote"
    assert lote["id"] == "lote-1" and [len(t) for t in lote["ofertas"]] == [30, 10]
    assert sorted(i for t in lote["ofertas"] for i in t) == sorted(ids)
    assert lote["estimado"] > 0 and lote["enviado"]


def test_la_peticion_no_lleva_el_nombre_ni_el_contacto(motor_app, motor_migrador, con_ofertas):
    u, ids = con_ofertas
    _sql(motor_migrador, "update usuarias set contacto = '{\"nombre\": \"Zulema Quintanilla\"}' "
                         "where id = :u", u=u)
    _sql(motor_migrador, "update ofertas set titulo = 'Camarera de Zulema Quintanilla', "
                         "empresa = 'zulema@correo.es' where id = :i", i=ids[0])
    cliente = Lotes()
    _encolar(motor_app, u)
    worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente)
    enviado = json.dumps(cliente.enviados[0])
    assert "Camarera de" in enviado   # la oferta va; lo suyo, no
    assert "Zulema" not in enviado and "Quintanilla" not in enviado and "zulema@correo.es" not in enviado


def test_una_tarea_en_lote_ni_la_toma_el_worker_ni_bloquea(motor_app, motor_migrador, con_ofertas):
    u, _ = con_ofertas
    _encolar(motor_app, u)
    worker.procesar_una(motor_app, NoLlama(), cliente_lotes=Lotes())
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=Lotes()) is None
    with sesion_sistema(motor_app) as s:
        assert not repo_tareas.sin_terminar(s, "puntuar_lote", u)


def test_lo_que_ya_va_en_un_lote_no_se_manda_otra_vez(motor_app, motor_migrador, con_ofertas):
    u, _ = con_ofertas
    cliente = Lotes()
    _encolar(motor_app, u)
    worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente)
    _encolar(motor_app, u)
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente) == "hecha"
    assert len(cliente.enviados) == 1   # el segundo no tenía nada que mandar
    assert _sql(motor_migrador, "select estado from tareas order by id") == [("en_lote",), ("hecha",)]


def test_sin_ofertas_que_puntuar_no_manda_nada(motor_app, motor_migrador, app):
    entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    cliente = Lotes()
    _encolar(motor_app, u)
    assert worker.procesar_una(motor_app, NoLlama(), cliente_lotes=cliente) == "hecha"
    assert cliente.enviados == []
