"""Spec 011, bloque J, T62: elegir el canal por oferta (RF-11.41 y 11.41b). Sin Postgres ni red."""
import pytest

from horma import config
from horma.web.canales.guardia import PORTAL, exigir_destino
from horma.web.services import aplicar, portales


@pytest.fixture(autouse=True)
def prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ENVIO_MODO", "prueba")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def test_una_oferta_de_teamtailor_va_a_su_copia():
    assert portales.portal_de("https://acme.teamtailor.com/jobs/12-camarera") == "teamtailor"
    assert portales.portal_de("https://career.teamtailor.com/jobs/1") == "teamtailor"


def test_con_dominio_propio_cuenta_la_fuente_que_la_leyo():   # RF-11.41b
    url = "https://trabaja.acme.es/jobs/12-camarera"
    assert portales.portal_de(url, conector="teamtailor") == "teamtailor"
    assert portales.portal_de(url) == "mentira"   # sin la fuente, el dominio propio no se adivina


def test_las_de_otras_fuentes_van_al_portal_de_mentira():
    assert portales.portal_de("https://trabaja.acme.es/jobs/12", conector="greenhouse") == "mentira"
    assert portales.portal_de("https://boards.greenhouse.io/acme/jobs/1") == "mentira"
    assert portales.portal_de("https://www.infojobs.net/oferta-1") == "mentira"
    assert portales.portal_de(None) == "mentira"
    assert portales.portal_de("") == "mentira"


def test_un_dominio_parecido_no_es_teamtailor():
    assert portales.portal_de("https://noteamtailor.com/jobs/1") == "mentira"
    assert portales.portal_de("https://teamtailor.com.falsa.es/jobs/1") == "mentira"


def test_cada_portal_tiene_su_direccion_dentro_del_portal_de_prueba():
    mentira, teamtailor = portales.url_del("mentira"), portales.url_del("teamtailor")
    assert mentira == PORTAL + "normal"
    assert teamtailor == PORTAL + "teamtailor/normal"
    for url in (mentira, teamtailor):
        exigir_destino(url)   # en modo prueba, los dos son de dentro


def test_la_variante_de_prueba_vale_para_los_dos(monkeypatch):
    monkeypatch.setenv("HORMA_PORTAL_PRUEBA", "captcha")
    config.ajustes.cache_clear()
    assert portales.url_del("mentira") == PORTAL + "captcha"
    assert portales.url_del("teamtailor") == PORTAL + "teamtailor/captcha"


def test_un_portal_desconocido_no_tiene_direccion():
    with pytest.raises(KeyError):
        portales.url_del("infojobs")


def test_el_envio_lee_el_formulario_de_su_portal():
    """`_leer_formulario` pide la dirección del portal del envío, no siempre la de mentira."""
    pedidas = []

    class Canal:
        def leer_formulario(self, url):
            pedidas.append(url)
            return "formulario"

    assert aplicar._leer_formulario(Canal(), "teamtailor") == "formulario"
    assert aplicar._leer_formulario(Canal(), "mentira") == "formulario"
    assert pedidas == [PORTAL + "teamtailor/normal", PORTAL + "normal"]
