"""Spec 013 · T05: «Aprobar y descargar» y «Tu CV completo» leen el PDF antes; un fallo grave no descarga y
avisa a la administradora (RF-13.20, S10)."""
import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401
from test_f3_t12_t13_bd_worker import (
    FELIZ,
    _candidatura,
    _encolar,
    _fila,
    _oferta,
    _perfil_y_cv_base,
    _usuarias,
)

from horma import config
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.contacto import Contacto
from horma.tools.generar_pdf import generar_pdf as generar_real
from horma.web.queue import worker
from horma.web.services import candidaturas as servicio
from horma.web.services import contacto as servicio_contacto

pytestmark = pytest.mark.bd


@pytest.fixture(autouse=True)
def _flujo(monkeypatch):
    monkeypatch.setenv("HORMA_FLOW_IMPL", "plain")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _preparada(motor):
    a, _ = _usuarias(motor)
    _perfil_y_cv_base(motor, a)
    cid = _candidatura(motor, a, _oferta(motor))
    _encolar(motor, a, "candidatura", cid)
    assert worker.procesar_una(motor, ProveedorSimulado(FELIZ)) == "hecha"
    return a, cid


def _alertas(motor):
    with admin() as s:
        return s.execute(text("select tipo, detalle, valor from alertas")).mappings().all()


def test_un_pdf_que_se_lee_mal_no_se_aprueba_y_el_motivo_llega_en_llano(motor_app, bd_limpia, monkeypatch):
    a, cid = _preparada(motor_app)

    def sin_texto(markdown, titulo, tipo="cv", contacto=None, nombre=None, diseno="clasico"):   # PDF sin texto real
        return generar_real("", titulo, tipo)

    monkeypatch.setattr("horma.web.services.candidaturas.generar_pdf", sin_texto)
    with pytest.raises(servicio.ErrorCandidatura) as e:
        servicio.aprobar(motor_app, a, cid)
    assert e.value.estado == 409
    assert "programas de selección" in e.value.motivo and "no tuyo" in e.value.motivo
    f = _fila(motor_app, a, cid)
    assert f["estado"] == "borrador" and f["cv_pdf"] is None
    (alerta,) = _alertas(motor_app)
    assert alerta["tipo"] == "pdf_ilegible" and "texto" in alerta["detalle"]
    assert "Camarera" not in alerta["detalle"]   # solo claves, nunca texto de nadie


def test_el_aviso_es_uno_por_dia_y_conjunto_de_fallos(motor_app, bd_limpia, monkeypatch):
    a, cid = _preparada(motor_app)
    monkeypatch.setattr("horma.web.services.candidaturas.generar_pdf",
                        lambda m, t, tipo="cv", contacto=None, nombre=None: generar_real("", t, tipo))
    for _ in range(2):
        with pytest.raises(servicio.ErrorCandidatura):
            servicio.aprobar(motor_app, a, cid)
    assert len(_alertas(motor_app)) == 1


def test_un_pdf_que_se_lee_bien_se_aprueba_con_el_contacto_dentro(motor_app, bd_limpia):
    a, cid = _preparada(motor_app)
    servicio_contacto.guardar(motor_app, a, Contacto(correo="ana@example.test", telefono="600 111 222"))
    assert servicio.aprobar(motor_app, a, cid)["estado"] == "aprobada"
    from io import BytesIO

    from pypdf import PdfReader
    pdf = bytes(_fila(motor_app, a, cid)["cv_pdf"])
    texto = "\n".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)
    assert "ana@example.test" in texto and "600 111 222" in texto
    assert _alertas(motor_app) == []


def test_tu_cv_completo_con_un_pdf_que_se_lee_mal_no_se_descarga(app, motor_app, motor_migrador, monkeypatch):  # noqa: F811
    from tests.test_f9a_d_api import app as app_f9  # noqa: F401
    from tests.test_f9a_d_api import entrar as entrar_f9
    from tests.test_f9a_d_api import uid
    from tests.test_s4_t16_cv_pdf import con_perfil
    c, _ = entrar_f9(app)
    con_perfil(motor_app, uid(motor_migrador))
    assert c.get("/api/perfil/cv.pdf").status_code == 200
    monkeypatch.setattr("horma.web.services.perfil.generar_pdf",
                        lambda m, t, tipo="cv", contacto=None, nombre=None: generar_real("", t, tipo))
    r = c.get("/api/perfil/cv.pdf")
    assert r.status_code == 409 and "programas de selección" in r.json()["detail"]
    assert [a["tipo"] for a in _alertas(motor_app)] == ["pdf_ilegible"]
