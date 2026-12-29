"""Spec 011, bloque J, T58: cerrado al portal real (RF-11.42). Sin Postgres ni navegador."""
import pytest

from horma import config
from horma.navegador_envio import Agente
from horma.schemas.envio import PORTAL
from horma.web.canales import guardia
from horma.web.canales.guardia import EnvioBloqueado, exigir_destino

REALES = ["https://career.teamtailor.com/jobs/123-ingeniero", "https://empleo.empresa.com/trabaja-con-nosotros/9",
          "https://empresa.teamtailor.com/jobs/1"]


@pytest.fixture
def modo(monkeypatch):
    def poner(valor):
        monkeypatch.setenv("HORMA_ENVIO_MODO", valor)
        config.ajustes.cache_clear()
    yield poner
    config.ajustes.cache_clear()


def test_la_lista_de_portales_reales_esta_vacia():
    assert guardia.PORTALES_REALES == frozenset()


@pytest.mark.parametrize("url", REALES)
def test_con_modo_real_la_api_rechaza_toda_direccion_real(modo, url):
    modo("real")
    with pytest.raises(EnvioBloqueado):
        exigir_destino(url)


@pytest.mark.parametrize("url", REALES)
def test_el_contenedor_rechaza_toda_direccion_real(url):
    agente = Agente(api=None, conductor=None, base_api="http://api:8000")
    with pytest.raises(ValueError):
        agente._url(url)


def test_el_contenedor_solo_admite_el_portal_de_mentira():
    agente = Agente(api=None, conductor=None, base_api="http://api:8000")
    assert agente._url(PORTAL + "normal") == "http://api:8000/_portal-prueba/normal"


def test_en_modo_prueba_sigue_como_hoy(modo):
    modo("prueba")
    exigir_destino(PORTAL + "normal")
    for url in REALES:
        with pytest.raises(EnvioBloqueado):
            exigir_destino(url)


def test_con_modo_real_no_existe_el_portal_de_mentira(modo):
    modo("real")
    with pytest.raises(EnvioBloqueado):
        exigir_destino(PORTAL + "normal")


def test_ninguna_variable_amplia_la_lista(modo, monkeypatch):
    """La lista es del código: ni los ajustes ni el entorno la tocan (RF-11.42)."""
    modo("real")
    monkeypatch.setenv("PORTALES_REALES", "career.teamtailor.com")
    monkeypatch.setenv("HORMA_PORTALES_REALES", "career.teamtailor.com")
    config.ajustes.cache_clear()
    assert not any("portal" in campo and "real" in campo for campo in config.Ajustes.model_fields)
    with pytest.raises(EnvioBloqueado):
        exigir_destino(REALES[0])
