"""Spec 011, bloque G2 (T37): qué mueve cada etiqueta de un correo de empresa. Sin base de datos."""
import pytest

from horma.config import Ajustes
from horma.tools.respuesta_correo import efecto

REAL = dict(con_ordenes=False, modo="real", envio_estado="enviada", candidatura_estado="enviada")


def test_en_real_cada_etiqueta_mueve_lo_que_toca():
    entrevista = efecto("entrevista", **REAL)
    assert (entrevista.candidatura_a, entrevista.motivo_cierre) == ("entrevista", None)
    rechazo = efecto("rechazo", **REAL)
    assert (rechazo.candidatura_a, rechazo.motivo_cierre) == ("cerrada", "rechazo")
    piden = efecto("piden_informacion", **REAL)
    assert piden.candidatura_a is None and piden.nota == "La empresa te pide información"


def test_una_confirmacion_cierra_un_sin_confirmar_tambien_en_prueba():
    for modo in ("prueba", "real"):
        e = efecto("confirmacion", **{**REAL, "modo": modo, "envio_estado": "sin_confirmar"})
        assert (e.envio_a, e.candidatura_a) == ("enviada", None)
    assert efecto("confirmacion", **REAL).envio_a is None


def test_en_prueba_la_candidatura_no_se_mueve():
    e = efecto("rechazo", **{**REAL, "modo": "prueba"})
    assert e.candidatura_a is None
    assert e.nota == "La empresa no sigue adelante con tu candidatura (envío de prueba)"


@pytest.mark.parametrize(("etiqueta", "con_ordenes"), [("otro", False), ("rechazo", True),
                                                       ("confirmacion", True)])
def test_otro_o_un_correo_con_ordenes_no_desencadena_nada(etiqueta, con_ordenes):
    e = efecto(etiqueta, **{**REAL, "con_ordenes": con_ordenes, "envio_estado": "sin_confirmar"})
    assert (e.etiqueta, e.nota, e.envio_a, e.candidatura_a) == ("otro", None, None, None)


def test_leer_respuestas_viene_apagado_de_fabrica():
    assert Ajustes.model_fields["horma_leer_respuestas"].default is False
