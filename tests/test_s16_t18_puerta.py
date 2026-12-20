"""016, T18: lo que salió al probar la puerta (10-dic): preguntas pendientes tras «He terminado», respuestas
a la vista, micrófono como en las notas de voz y bajas por salud que el filtro dejaba pasar."""
import pytest

from horma.tools.datos_delicados import filtrar
from tests.test_s16_t06_dictado import _en_node, _js


@pytest.mark.parametrize("frase", [
    "En 2023 estuve de baja por ansiedad y volví a la barra.", "Cogí la baja por depresión.",
    "Estuve de baja por una operación de rodilla.", "Me dieron la baja por enfermedad.",
    "Estuve un año de baja laboral por salud."])
def test_una_baja_por_salud_se_quita(frase):
    assert filtrar(frase, contado=True) == ("", [frase])


@pytest.mark.parametrize("frase", [
    "Gestionaba las bajas por enfermedad del equipo.", "Di de baja por impago a varios clientes.",
    "Reduje la tasa de bajas un 10 %."])
def test_el_trabajo_con_bajas_se_queda(frase):
    assert filtrar(frase, contado=True) == (frase, [])


def test_tras_terminar_se_pueden_contestar_las_pendientes():
    js = _js("entrevista.js")
    assert "if (e.sin_responder) salida.push(vistaEnCurso(e)" in js
    assert 'if (e.estado === "en_curso") salida.append(botonDeTexto(TE.terminar' in js   # solo a medias (T14)


def test_a_medias_se_ven_las_respuestas_y_el_aviso_queda_a_la_vista():
    js = _js("entrevista.js")
    assert "respuestasHastaAhora(e)" in js and "scrollIntoView" in js


def test_el_microfono_graba_descarta_y_envia():
    js = _js("dictado.js")
    for texto in ("boton-icono", "Te estamos oyendo", "Descartar", "Enviar", "onspeechstart"):
        assert texto in js, texto
    assert _en_node("tiempoDictado(75)") == "1:15"
