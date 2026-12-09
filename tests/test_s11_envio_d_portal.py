"""Spec 011, bloque D, T27: el portal de mentira (RF-11.16) y su lector (RF-11.6)."""
import pytest

from horma import config
from horma.schemas.envio import Respuesta
from horma.web.canales.base import FalloDeRed
from horma.web.canales.guardia import PORTAL, EnvioBloqueado
from horma.web.canales.mentira import CanalDeMentira
from horma.web.portal_prueba import VARIANTES


@pytest.fixture(autouse=True)
def prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "prueba")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _leer(variante):
    return CanalDeMentira().leer_formulario(PORTAL + variante)


def test_las_variantes_de_rf_11_16_responden():
    normal = _leer("normal")
    assert normal.portal == "mentira" and not normal.captcha
    tipos = {c.id: c.tipo for c in normal.campos}
    assert tipos["nombre"] == "texto" and tipos["correo"] == "correo" and tipos["cv"] == "archivo"
    assert tipos["privacidad"] == "casilla"
    acuse = next(c for c in normal.campos if c.id == "privacidad")
    assert acuse.obligatorio and acuse.enlace
    extra = {v: {c.id for c in _leer(v).campos} - set(tipos) for v in VARIANTES
             if v not in ("captcha", "fallo_antes")}
    assert extra == {"normal": set(), "pregunta": {"pregunta"}, "consentimiento": {"boletin"},
                     "declaracion": {"revisado"}, "dato": {"nacionalidad"},
                     "fallo_despues": set()}
    assert _leer("captcha").captcha
    assert next(c for c in _leer("pregunta").campos if c.id == "pregunta").obligatorio


def _enviar(variante):
    canal, pulsado = CanalDeMentira(), []
    formulario = canal.leer_formulario(PORTAL + "normal")
    recibo = canal.enviar(PORTAL + variante, formulario, [Respuesta(campo="nombre", valor="Lucía")],
                          {"cv": b"%PDF"}, al_pulsar=lambda: pulsado.append(True))
    return canal, recibo, pulsado


def test_enviar_avisa_antes_de_pulsar_y_la_pagina_de_gracias_confirma():
    canal, recibo, pulsado = _enviar("normal")
    assert pulsado == [True]
    captura = canal.confirmar(recibo)
    assert captura and "Gracias" in captura.decode()


def test_fallo_de_red_antes_y_despues_de_pulsar():
    canal = CanalDeMentira()
    with pytest.raises(FalloDeRed):
        canal.leer_formulario(PORTAL + "fallo_antes")
    formulario = canal.leer_formulario(PORTAL + "normal")
    pulsado = []
    with pytest.raises(FalloDeRed):
        canal.enviar(PORTAL + "fallo_antes", formulario, [], {}, al_pulsar=lambda: pulsado.append(True))
    assert pulsado == []
    with pytest.raises(FalloDeRed):
        canal.enviar(PORTAL + "fallo_despues", formulario, [], {}, al_pulsar=lambda: pulsado.append(True))
    assert pulsado == [True]


def test_en_modo_prueba_el_canal_no_toca_un_portal_real():
    with pytest.raises(EnvioBloqueado):
        CanalDeMentira().leer_formulario("https://empresa.teamtailor.com/jobs/1")


def test_con_otro_modo_el_portal_de_mentira_no_existe(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from horma.web.portal_prueba.rutas import router

    app = FastAPI()
    app.include_router(router)
    c = TestClient(app)
    assert c.get("/_portal-prueba/normal").status_code == 200
    assert c.get("/_portal-prueba/inventada").status_code == 404
    assert c.post("/_portal-prueba/normal", data={"nombre": "x"}).status_code == 200
    monkeypatch.setenv("HORMA_ENVIO_MODO", "real")
    config.ajustes.cache_clear()
    assert c.get("/_portal-prueba/normal").status_code == 404
    assert c.post("/_portal-prueba/normal", data={"nombre": "x"}).status_code == 404
    with pytest.raises(EnvioBloqueado):
        CanalDeMentira().leer_formulario(PORTAL + "normal")
