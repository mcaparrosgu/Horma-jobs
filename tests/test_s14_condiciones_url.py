"""Spec 014 · RF-14.23: la URL de condiciones puesta a mano, y una calificación por empresa en las
plataformas que comparten dominio."""
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures compartidas
    ajustes_prueba,
    app,
    cliente,
    entrar,
)

from horma.llm.simulado import ProveedorSimulado
from horma.tools import dominio
from horma.web.db import sesion_sistema
from horma.web.queue import worker
from horma.web.services import ingesta as servicio


def test_cada_empresa_de_workday_se_califica_aparte():
    assert dominio.de_calificacion("https://santander.wd3.myworkdayjobs.com/SantanderCareers") \
        == "santander.wd3.myworkdayjobs.com"
    assert dominio.de_calificacion("https://repsol.wd3.myworkdayjobs.com") \
        == "repsol.wd3.myworkdayjobs.com"
    assert dominio.de_calificacion("https://www.arbeitnow.com/x") == "arbeitnow.com"


@pytest.mark.bd
def test_la_apta_de_una_empresa_no_vale_para_otra(motor_app, bd_limpia):
    santander = "https://santander.wd3.myworkdayjobs.com"
    with sesion_sistema(motor_app) as s:
        s.execute(text(
            "insert into calificaciones_fuente (url, dominio, estado, apta) values (:u, :d, 'hecha', true)"),
            {"u": santander, "d": dominio.de_calificacion(santander)})
        assert servicio.es_apta(s, {"web": santander, "licencia_abierta": False})
        assert not servicio.es_apta(
            s, {"web": "https://repsol.wd3.myworkdayjobs.com", "licencia_abierta": False})


@pytest.mark.bd
def test_la_url_de_condiciones_llega_al_flujo_y_se_guarda(cliente, motor_app):  # noqa: F811
    h = entrar(cliente)
    paginas = {"https://legal.empresa.test/aviso": "<p>Aviso legal: no hay restricciones.</p>",
               "https://empleo.empresa.test/robots.txt": ""}
    r = cliente.post("/api/fuentes/calificaciones", headers=h, json={
        "url": "https://empleo.empresa.test/", "condiciones_url": "https://legal.empresa.test/aviso"})
    assert r.status_code == 202, r.text
    prov = ProveedorSimulado([{"son_condiciones": True, "prohibe_copiar": False,
                                "limita_uso": False,
                               "permite_uso_automatizado": None, "requiere_clave": False,
                               "motivos": ["Sin restricciones."]}])
    # La página de inicio no está: si el flujo la pidiera en vez de ir a las condiciones, fallaría.
    assert worker.procesar_una(motor_app, prov, descargador=paginas.__getitem__) == "hecha"
    c = cliente.get(f"/api/fuentes/calificaciones/{r.json()['id']}", headers=h).json()
    assert c["apta"] is True and c["condiciones_url"] == "https://legal.empresa.test/aviso"


@pytest.mark.bd
def test_la_url_de_condiciones_ha_de_ser_https(cliente):  # noqa: F811
    h = entrar(cliente)
    r = cliente.post("/api/fuentes/calificaciones", headers=h, json={
        "url": "https://empresa.test/", "condiciones_url": "file:///etc/passwd"})
    assert r.status_code == 422
