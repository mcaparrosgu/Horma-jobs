"""Spec 010 · T77 (RF-10.19b y 10.19c): al aprobar, el PDF guardado lleva el texto con sus cambios, su nombre,
su contacto y el diseño elegido; sin aprobar no hay PDF."""
import io

import pytest
from pypdf import PdfReader
from sqlalchemy import text
from test_f3_t12_t13_bd_worker import (
    FELIZ,
    _candidatura,
    _encolar,
    _fila,
    _oferta,
    _perfil_y_cv_base,
    _usuarias,
)

from horma.flows import candidatura as flujo_candidatura
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.contacto import Contacto
from horma.web.db import sesion_sistema
from horma.web.queue import worker
from horma.web.services import candidaturas as servicio
from horma.web.services import contacto as servicio_contacto

pytestmark = pytest.mark.bd
EDITADO = "## Experiencia\nCamarera en Bar Sol, 2020-2023\nManejo de TPV y caja"


def _preparada(motor):
    a, _ = _usuarias(motor)
    _perfil_y_cv_base(motor, a)
    cid = _candidatura(motor, a, _oferta(motor))
    _encolar(motor, a, "candidatura", cid)
    assert worker.procesar_una(motor, ProveedorSimulado(FELIZ)) == "hecha"
    servicio_contacto.guardar(motor, a, Contacto(nombre="Ana Prueba", correo="ana@example.test",
                                                 telefono="600 111 222"))
    servicio.editar(motor, a, cid, EDITADO, None)
    return a, cid


def _leer(pdf: bytes) -> tuple[str, str]:
    r = PdfReader(io.BytesIO(pdf))
    return r.metadata.title, "\n".join(p.extract_text() for p in r.pages)


@pytest.fixture
def disenos(monkeypatch):
    """Los diseños con los que `entregar` compone cada PDF."""
    pedidos, real = [], flujo_candidatura.generar_pdf

    def espia(*args, **kwargs):
        pedidos.append(kwargs.get("diseno"))
        return real(*args, **kwargs)

    monkeypatch.setattr(flujo_candidatura, "generar_pdf", espia)
    return pedidos


def test_aprobar_guarda_el_pdf_con_los_cambios_el_nombre_el_contacto_y_el_diseno(
        motor_app, bd_limpia, disenos):
    a, cid = _preparada(motor_app)
    f = _fila(motor_app, a, cid)
    assert f["cv_pdf"] is None and f["carta_pdf"] is None   # sin aprobar no hay PDF
    servicio.aprobar(motor_app, a, cid, diseno="2")
    f = _fila(motor_app, a, cid)
    _, cv = _leer(bytes(f["cv_pdf"]))
    assert "Manejo de TPV y caja" in cv
    for dato in ("ana prueba", "ana@example.test", "600 111 222"):
        assert dato in cv.lower()
        assert dato in _leer(bytes(f["carta_pdf"]))[1].lower()
    assert disenos == ["2:cobalto", "2:cobalto"]


def test_con_la_oferta_borrada_se_aprueba_y_el_titulo_es_oferta(motor_app, bd_limpia):
    a, cid = _preparada(motor_app)
    with sesion_sistema(motor_app) as s:   # deja de estar entre las procesadas: el servicio ya no la ve
        s.execute(text("update ofertas set estado = 'error'"))
    assert servicio.aprobar(motor_app, a, cid)["estado"] == "aprobada"
    f = _fila(motor_app, a, cid)
    assert f["cv_pdf"] is not None
    assert _leer(bytes(f["cv_pdf"]))[0] == "CV · oferta"
    assert _leer(bytes(f["carta_pdf"]))[0] == "Carta de presentación · oferta"
