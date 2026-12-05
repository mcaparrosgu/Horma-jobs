"""Spec 014 · RF-14.23 y D-225: la administradora anota a mano una calificación apta, con su motivo
(un «sí» por escrito, o una web que no publica condiciones). Sin modelo y sin tarea en la cola."""
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures compartidas
    ajustes_prueba,
    app,
    cliente,
    crear_clave,
    entrar,
)

from horma.web.db import sesion_sistema
from horma.web.services import ingesta as servicio

pytestmark = pytest.mark.bd
RUTA = "/api/fuentes/calificaciones/manual"
MOTIVO = "Apta por silencio (D-223): no publica condiciones de uso."


def test_la_calificacion_manual_queda_hecha_y_apta_sin_pasar_por_la_cola(cliente, motor_app):  # noqa: F811
    h = entrar(cliente)
    r = cliente.post(RUTA, headers=h, json={"url": "https://empleo.empresa.test/", "motivo": MOTIVO})
    assert r.status_code == 201, r.text
    c = cliente.get(f"/api/fuentes/calificaciones/{r.json()['id']}", headers=h).json()
    assert c["estado"] == "hecha" and c["apta"] is True and c["calificada_en"]
    assert c["prohibe_copiar"] is False and c["pendiente_revisar"] is False
    assert c["motivos"] == [f"Calificación manual de la administradora: {MOTIVO}"]
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from tareas where tipo='calificar_fuente'")).scalar_one() == 0
        assert servicio.es_apta(s, {"web": "https://empleo.empresa.test", "licencia_abierta": False})


def test_la_manual_puede_marcar_solo_extracto(cliente):  # noqa: F811
    h = entrar(cliente)
    r = cliente.post(RUTA, headers=h, json={"url": "https://empleo.empresa.test/", "motivo": MOTIVO,
                                           "prohibe_copiar": True})
    c = cliente.get(f"/api/fuentes/calificaciones/{r.json()['id']}", headers=h).json()
    assert c["apta"] is True and c["prohibe_copiar"] is True


def test_la_manual_exige_un_motivo(cliente):  # noqa: F811
    h = entrar(cliente)
    for motivo in (None, "", "   ", "ok"):
        cuerpo = {"url": "https://empleo.empresa.test/"} | ({} if motivo is None else {"motivo": motivo})
        assert cliente.post(RUTA, headers=h, json=cuerpo).status_code == 422, motivo


def test_la_manual_no_salta_la_exclusion_por_regla(cliente, motor_app):  # noqa: F811
    h = entrar(cliente)
    r = cliente.post(RUTA, headers=h, json={"url": "https://www.linkedin.com/jobs", "motivo": MOTIVO})
    assert r.status_code == 422
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from calificaciones_fuente")).scalar_one() == 0


def test_la_manual_es_solo_de_la_administradora(cliente):  # noqa: F811
    cuerpo = {"url": "https://empleo.empresa.test/", "motivo": MOTIVO}
    assert cliente.post(RUTA, json=cuerpo).status_code in (401, 403)
    clave = crear_clave(cliente)  # la clave del ingestor no basta: no se califica a sí mismo
    r = cliente.post(RUTA, json=cuerpo, headers={"Authorization": f"Bearer {clave}"})
    assert r.status_code in (401, 403)
    entrar(cliente, sub="google-usuaria")
    h = {"X-CSRF-Token": cliente.get("/api/yo").json()["csrf"]}
    assert cliente.post(RUTA, json=cuerpo, headers=h).status_code == 403
