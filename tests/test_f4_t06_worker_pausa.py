"""Fase 4 · T06: el worker corre `candidatura` hasta la pausa; si se corta, el siguiente intento empieza de
cero (spec 010, RF-10.19b y 10.19f)."""
import pytest
from sqlalchemy import text
from test_f3_t12_t13_bd_worker import (
    CV,
    FELIZ,
    _candidatura,
    _encolar,
    _fila,
    _oferta,
    _perfil_y_cv_base,
    _usuarias,
)

from horma.llm.simulado import ProveedorSimulado
from horma.web.queue import worker
from horma.web.services import candidaturas as servicio

pytestmark = pytest.mark.bd


def _preparar(motor):
    a, _ = _usuarias(motor)
    _perfil_y_cv_base(motor, a)
    cid = _candidatura(motor, a, _oferta(motor))
    _encolar(motor, a, "candidatura", cid)
    return a, cid


def test_tras_preparar_queda_en_borrador_y_sin_pdf(motor_app, bd_limpia):
    a, cid = _preparar(motor_app)
    prov = ProveedorSimulado(FELIZ)
    assert worker.procesar_una(motor_app, prov) == "hecha" and len(prov.llamadas) == 3
    f = _fila(motor_app, a, cid)
    assert f["estado"] == "borrador" and f["preparacion"] == "lista" and f["cv_contenido"]
    assert f["cv_pdf"] is None and f["entregada_en"] is None  # `entregar` aún no se ha ejecutado


def test_una_preparacion_cortada_empieza_en_el_primer_paso_al_reintentar(motor_app, motor_migrador,
                                                                         bd_limpia):
    a, cid = _preparar(motor_app)
    cortada = ProveedorSimulado([CV])   # se corta al pedir la carta
    assert worker.procesar_una(motor_app, cortada) != "hecha"
    with motor_migrador.begin() as c:
        c.execute(text("delete from tareas"))
        c.execute(text("update candidaturas set preparacion = 'error', motivo_error = 'x' where id = :i"),
                  {"i": cid})
    servicio.reintentar(motor_app, a, cid)
    prov = ProveedorSimulado(FELIZ)
    assert worker.procesar_una(motor_app, prov) == "hecha"
    assert len(prov.llamadas) == 3   # las tres, también la del CV que ya se había pagado
    assert prov.llamadas[0]["usuario"] == cortada.llamadas[0]["usuario"]
    assert _fila(motor_app, a, cid)["preparacion"] == "lista"
