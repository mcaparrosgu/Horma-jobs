"""Spec 011, bloque D, T25 a T27: estados del envío, la puerta (RF-11.12) y el guardia (RT-20)."""
import dataclasses

import pytest

from horma import config
from horma.schemas.envio import EnvioIlegal, transicion_envio
from horma.tools.puerta_envio import Puerta, puerta
from horma.web.canales.guardia import PORTAL, EnvioBloqueado, exigir_correo, exigir_destino

BIEN = Puerta(origen="por_mi", modo="prueba", cumple_regla=True, candidatura_lista=True, pdf="comprobado",
              eliminatorios=(), sin_responder=(), instrucciones_o_fraude=False, abierta=True,
              portal_admitido=False, portal_en_pausa=False, enviados_hoy=0, tope_diario=3,
              presupuesto_ok=True, encendido=True, consentimiento=True)


@pytest.mark.parametrize("de, a", [
    ("preparando", "pendiente_de_ti"), ("preparando", "en_tanda"), ("pendiente_de_ti", "preparando"),
    ("en_tanda", "enviando"), ("enviando", "enviada"), ("enviando", "sin_confirmar"),
    ("enviando", "fallida"), ("sin_confirmar", "enviada"), ("en_tanda", "enviala_tu"),
])
def test_transiciones_del_plan(de, a):
    assert transicion_envio(de, a) == a


@pytest.mark.parametrize("de, a", [
    ("enviando", "en_tanda"), ("enviando", "preparando"), ("enviando", "pendiente_de_ti"),
    ("enviando", "cancelada"), ("enviada", "enviando"), ("sin_confirmar", "enviando"),
    ("cancelada", "en_tanda"), ("preparando", "enviando"),
])
def test_desde_enviando_no_se_vuelve_atras(de, a):
    with pytest.raises(EnvioIlegal):
        transicion_envio(de, a)


def test_con_todo_en_orden_pasa():
    assert puerta(BIEN) == []


@pytest.mark.parametrize("cambio, condicion, destino", [
    ({"origen": "regla", "cumple_regla": False}, 1, "pendiente_de_ti"),
    ({"candidatura_lista": False}, 2, "pendiente_de_ti"),
    ({"pdf": "ilegible"}, 3, "pendiente_de_ti"),
    ({"origen": "regla", "eliminatorios": ("Carné B",)}, 4, "pendiente_de_ti"),
    ({"sin_responder": ("¿Coche?",)}, 5, "pendiente_de_ti"),
    ({"instrucciones_o_fraude": True}, 6, "pendiente_de_ti"),
    ({"abierta": False}, 7, "enviala_tu"),
    ({"portal_en_pausa": True}, 7, "enviala_tu"),
    ({"enviados_hoy": 3}, 8, "espera"),
    ({"presupuesto_ok": False}, 8, "espera"),
    ({"encendido": False}, 8, "espera"),
    ({"consentimiento": False}, 8, "espera"),
])
def test_cada_condicion_sola_para_el_envio_y_da_su_motivo(cambio, condicion, destino):
    [freno] = puerta(dataclasses.replace(BIEN, **cambio))
    assert (freno.condicion, freno.destino) == (condicion, destino)
    assert freno.texto


def test_pdf_sin_comprobar_solo_bloquea_el_modo_real():
    assert puerta(dataclasses.replace(BIEN, pdf="sin_comprobar")) == []
    [freno] = puerta(dataclasses.replace(BIEN, pdf="sin_comprobar", modo="real", portal_admitido=True))
    assert freno.condicion == 3


def test_modo_real_exige_portal_admitido():
    [freno] = puerta(dataclasses.replace(BIEN, modo="real"))
    assert (freno.condicion, freno.destino) == (7, "enviala_tu")


def test_lo_que_ella_eligio_no_pasa_por_la_regla_ni_por_los_eliminatorios():
    for origen in ("por_mi", "igual"):
        c = dataclasses.replace(BIEN, origen=origen, cumple_regla=False, eliminatorios=("Carné B",))
        assert puerta(c) == []


# --- Guardia (RT-20) ---------------------------------------------------------------------------------------
@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    poner(HORMA_ENVIO_MODO="prueba", HORMA_CORREOS_PRUEBA="Mar@ejemplo.test, otra@ejemplo.test")
    yield poner
    config.ajustes.cache_clear()


def test_en_modo_prueba_un_destino_real_se_bloquea(ajuste):
    exigir_destino(PORTAL + "normal")
    for url in ("https://empresa.teamtailor.com/jobs/1", "http://portal.prueba.evil.com/_portal-prueba/",
                PORTAL.replace("/_portal-prueba/", "/otra/")):
        with pytest.raises(EnvioBloqueado):
            exigir_destino(url)


def test_en_modo_prueba_solo_sale_correo_a_la_lista_de_pruebas(ajuste):
    exigir_correo("mar@ejemplo.test")
    with pytest.raises(EnvioBloqueado):
        exigir_correo("rrhh@empresa.com")
    ajuste(HORMA_CORREOS_PRUEBA="")
    with pytest.raises(EnvioBloqueado):
        exigir_correo("mar@ejemplo.test")
