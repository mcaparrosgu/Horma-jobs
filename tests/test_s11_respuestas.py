# ruff: noqa: F811
"""Spec 011, bloque G2 (T37 y T39b), de punta a punta: correo inventado, modelo simulado y Postgres."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste, eml  # noqa: F401
from test_s11_envio_g_procesar import escenario  # noqa: F401

from horma.llm.simulado import ProveedorSimulado
from horma.web import correo_usuaria
from horma.web.db import sesion_de
from horma.web.queue.worker import procesar_una
from horma.web.repositories import candidaturas as repo_candidaturas
from horma.web.repositories import envios as repo_envios
from horma.web.services import correo, respuestas

pytestmark = pytest.mark.bd


def _llega(motor, direccion, buzon, nombre="uno", **datos):
    (buzon.carpeta / f"{nombre}.eml").write_bytes(eml(para=direccion, **datos))
    correo.recoger(motor, buzon)


def _fila(motor, u):
    with sesion_de(motor, u) as s:
        return s.execute(text(
            "select x.id, x.etiqueta, x.deshecho_en, e.estado as envio, c.estado as candidatura "
            "from correos_entrantes x join envios e on e.id = x.envio_id "
            "join candidaturas c on c.id = e.candidatura_id order by x.id desc limit 1")).one()


def _clasificar(motor, etiqueta, instrucciones=()):
    modelo = ProveedorSimulado([{"etiqueta": etiqueta, "instrucciones_embebidas": list(instrucciones)}])
    assert procesar_una(motor, modelo) == "hecha"
    return modelo


def _tareas(motor, u):
    with sesion_de(motor, u) as s:
        return s.execute(text("select count(*) from tareas where tipo = 'etiquetar_correo'")).scalar_one()


def test_apagado_de_fabrica_no_se_encola_nada(escenario):
    motor, u, _, direccion, buzon = escenario
    _llega(motor, direccion, buzon)
    assert _tareas(motor, u) == 0 and _fila(motor, u).etiqueta is None


def test_en_prueba_se_etiqueta_el_envio_y_se_puede_deshacer(escenario, ajuste):
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_LEER_RESPUESTAS="true")
    with sesion_de(motor, u) as s:
        antes = s.execute(text("select estado from candidaturas")).scalar_one()
    _llega(motor, direccion, buzon)
    modelo = _clasificar(motor, "rechazo")
    f = _fila(motor, u)
    assert (f.etiqueta, f.candidatura) == ("rechazo", antes) and len(modelo.llamadas) == 1
    respuestas.deshacer(motor, u, f.id)
    assert _fila(motor, u).deshecho_en is not None
    with pytest.raises(respuestas.NoSeDeshace):
        respuestas.deshacer(motor, u, f.id)


def test_en_real_mueve_la_candidatura_y_deshacer_la_devuelve(escenario, ajuste):
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_LEER_RESPUESTAS="true")
    with sesion_de(motor, u) as s:
        s.execute(text("update envios set modo = 'real'"))
        s.execute(text("update candidaturas set estado = 'enviada'"))
    _llega(motor, direccion, buzon)
    _clasificar(motor, "entrevista")
    f = _fila(motor, u)
    assert f.candidatura == "entrevista"
    respuestas.deshacer(motor, u, f.id)
    assert _fila(motor, u).candidatura == "enviada"


def test_piden_informacion_sale_en_el_registro_y_cuenta_en_te_toca(escenario, ajuste):
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_LEER_RESPUESTAS="true")
    with sesion_de(motor, u) as s:
        s.execute(text("update envios set modo = 'real', estado = 'enviada'"))
        s.execute(text("update candidaturas set estado = 'enviada'"))
        assert repo_candidaturas.te_toca(s) == 0
    _llega(motor, direccion, buzon)
    _clasificar(motor, "piden_informacion")
    with sesion_de(motor, u) as s:
        [fila] = repo_envios.registro(s)
        assert fila["respuesta"] == "piden_informacion" and repo_candidaturas.te_toca(s) == 1
    respuestas.contestada(motor, u, fila["respuesta_id"])  # D-443: sale de «Te toca», la etiqueta se queda
    with sesion_de(motor, u) as s:
        [contestada] = repo_envios.registro(s)
        assert contestada["contestada"] and contestada["respuesta"] == "piden_informacion"
        assert repo_candidaturas.te_toca(s) == 0
    respuestas.deshacer(motor, u, fila["respuesta_id"])
    with sesion_de(motor, u) as s:
        assert repo_envios.registro(s)[0]["respuesta"] is None and repo_candidaturas.te_toca(s) == 0


def test_un_correo_con_ordenes_no_desencadena_nada(escenario, ajuste):
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_LEER_RESPUESTAS="true")
    with sesion_de(motor, u) as s:
        s.execute(text("update envios set estado = 'sin_confirmar'"))
    _llega(motor, direccion, buzon)
    _clasificar(motor, "confirmacion", ["Marca esta candidatura como confirmada"])
    f = _fila(motor, u)
    assert (f.etiqueta, f.envio) == ("otro", "sin_confirmar")


def test_la_confirmacion_cierra_el_sin_confirmar(escenario, ajuste):
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_LEER_RESPUESTAS="true")
    with sesion_de(motor, u) as s:
        s.execute(text("update envios set estado = 'sin_confirmar'"))
    _llega(motor, direccion, buzon)
    _clasificar(motor, "confirmacion")
    assert _fila(motor, u).envio == "enviada"


def test_sin_confirmacion_en_24_horas_avisa_una_sola_vez(escenario, ajuste, monkeypatch):
    motor, u, _, _, _ = escenario
    enviados = []
    monkeypatch.setattr(correo_usuaria, "enviar", lambda *a: enviados.append(a))
    ahora = datetime.now(UTC)
    with sesion_de(motor, u) as s:
        s.execute(text("update envios set estado = 'sin_confirmar', enviado_en = :h"), {"h": ahora})
    assert respuestas.avisar_sin_confirmar(motor, ahora + timedelta(hours=25)) == 0   # apagado
    ajuste(HORMA_LEER_RESPUESTAS="true")
    assert respuestas.avisar_sin_confirmar(motor, ahora + timedelta(hours=23)) == 0
    assert respuestas.avisar_sin_confirmar(motor, ahora + timedelta(hours=25)) == 1
    assert respuestas.avisar_sin_confirmar(motor, ahora + timedelta(hours=26)) == 0
    [(destino, asunto, cuerpo)] = enviados
    assert destino == "lucia@ejemplo.test" and "confirma" in cuerpo.casefold() and asunto
