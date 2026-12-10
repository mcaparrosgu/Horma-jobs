"""Spec 011, bloque D, T29: el registro de cada envío a la vista (RF-11.13 y 11.35b)."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import _listo, sin_red, variante  # noqa: F401

from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_de
from horma.web.services import aplicar

pytestmark = pytest.mark.bd


def test_el_registro_trae_pdf_respuestas_captura_coste_y_politica(app, motor_app, variante):  # noqa: F811
    c, _, u, cid, envio = _listo(app, motor_app)
    assert c.get("/api/envio/registro").json() == []   # aún no ha salido ni está en la tanda
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    assert aplicar.enviar(motor_app, u, envio) == "enviada"

    [r] = c.get("/api/envio/registro").json()
    assert (r["id"], r["candidatura_id"], r["estado"], r["modo"], r["portal"]) == (
        envio, cid, "enviada", "prueba", "mentira")
    assert r["titulo"] == "Camarera" and r["enviado_en"] and r["coste"] == 0
    assert r["enlace_politica"] == "/_portal-prueba/politica"
    nombre = next(x for x in r["respuestas"] if x["campo"] == "nombre")
    assert (nombre["etiqueta"], nombre["valor"], nombre["origen"]) == (
        "Nombre y apellidos *", "Lucía Ramos", "contacto")
    assert r["documentos"] == ["cv", "carta", "captura"]

    for cual in ("cv", "carta"):
        d = c.get(f"/api/envio/registro/{envio}/{cual}")
        assert d.status_code == 200 and d.content.startswith(b"%PDF")
    d = c.get(f"/api/envio/registro/{envio}/captura")
    assert "Gracias" in d.text and d.headers["content-security-policy"].endswith("; sandbox")
    assert c.get(f"/api/envio/registro/{envio}/otra").status_code == 422

    otra, _, _ = entrar(app, "bea")
    assert otra.get("/api/envio/registro").json() == []
    assert otra.get(f"/api/envio/registro/{envio}/cv").status_code == 404


def test_nada_se_escribe_en_disco(app, motor_app, variante, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    _, _, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    aplicar.enviar(motor_app, u, envio)
    assert list(tmp_path.iterdir()) == []
    with sesion_de(motor_app, u) as s:
        fila = s.execute(text("select cv_pdf, captura from envios")).one()
    assert fila.cv_pdf and fila.captura
