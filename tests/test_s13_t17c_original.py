"""Spec 013 · T17c (RF-13.36 a 13.37): «Preparar candidatura» en una oferta «sin texto completo» lee antes la
original por la vía de «Por URL». Sin modelo real: `ProveedorSimulado` y lector falso."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
import pytest
from conftest import respuesta_analizador
from sqlalchemy import text
from test_f3_t14_t17_api import _perfil, app, archivos, entrar

from horma.llm.simulado import ProveedorSimulado
from horma.tools import validar_url as validar
from horma.web.db import sesion_de, sesion_sistema
from horma.web.queue import worker

URL = "https://empleo.portal-real.test/oferta/77"
PAGINA = "# Camarera de sala\n\nHotel Mar busca camarera de sala para la temporada, con inglés B2. " * 12
TAX = {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "junior", "stack": []}
EXTRACCION = {"titulo": "Camarera de sala", "empresa": "Hotel Mar", "fecha_publicacion": "2026-11-01"}
AUDITOR = {"generica": False, "fraude": False}


@pytest.fixture(autouse=True)
def _sin_red(monkeypatch):
    monkeypatch.setattr(validar, "_resolver", lambda host: ["151.101.1.1"])


def _catalogo(motor, url=URL, *, sin_copiar=False, cerrada=False):
    with sesion_sistema(motor) as s:
        return s.execute(text(
            "insert into ofertas (texto_crudo, estado, titulo, empresa, url, sin_texto_completo, sin_copiar, "
            "cerrada_en, sector, familia, nivel) values (:t, 'procesada', 'Camarera', 'Hotel Mar', :u, true, "
            ":c, case when :x then now() end, 'hosteleria_turismo', 'hosteleria_restauracion', 'junior') "
            "returning id"), {"t": "" if sin_copiar else "extracto", "u": url, "c": sin_copiar,
                              "x": cerrada}).scalar_one()


def _cuenta(motor, tabla, donde=""):
    with sesion_sistema(motor) as s:
        return s.execute(text(f"select count(*) from {tabla} {donde}")).scalar_one()


@pytest.mark.bd
def test_se_prepara_sobre_la_copia_privada_con_el_texto_entero(app, motor_app):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    catalogo = _catalogo(motor_app)
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
    assert r.status_code == 202 and "importacion_id" in r.json()["leer"]
    assert worker.procesar_una(motor_app, lector=lambda url: PAGINA) == "hecha"
    leida = c.get(f"/ofertas/url/{r.json()['leer']['importacion_id']}").json()
    assert leida["estado"] == "leida" and leida["oferta_id"] != catalogo
    copia = leida["oferta_id"]
    analisis = ProveedorSimulado([respuesta_analizador(EXTRACCION, AUDITOR, TAX)])
    assert worker.procesar_una(motor_app, analisis, resolver=None) == "hecha"
    with sesion_sistema(motor_app) as s:
        f = s.execute(text("select usuaria_id, url, sin_texto_completo, texto_crudo "
                           "from ofertas where id=:i"), {"i": copia}).one()
    assert f.usuaria_id == u and f.url == URL and not f.sin_texto_completo and f.texto_crudo == PAGINA
    otra, _, ub = entrar(app, "google-B")   # otra usuaria no la ve
    assert ub != u
    with sesion_de(motor_app, ub) as s:
        assert s.execute(text("select count(*) from ofertas where id=:i"), {"i": copia}).scalar_one() == 0
    nueva = c.post("/api/candidaturas", headers=h, json={"oferta_id": copia})   # y se prepara sobre ella
    assert nueva.status_code == 202 and "id" in nueva.json()
    assert c.get(f"/api/candidaturas/{nueva.json()['id']}").json()["texto_parcial"] is None


@pytest.mark.bd
def test_con_la_copia_ya_hecha_no_se_vuelve_a_leer(app, motor_app):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    catalogo = _catalogo(motor_app)
    c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
    worker.procesar_una(motor_app, lector=lambda url: PAGINA)
    analisis = ProveedorSimulado([respuesta_analizador(EXTRACCION, AUDITOR, TAX)])
    worker.procesar_una(motor_app, analisis, resolver=None)
    lecturas = _cuenta(motor_app, "importaciones")
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
    assert r.status_code == 202 and "id" in r.json() and _cuenta(motor_app, "importaciones") == lecturas


@pytest.mark.bd
def test_una_fuente_de_extracto_cuyo_enlace_vuelve_a_ella_misma_pide_el_texto(app, motor_app, motor_migrador):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    with motor_migrador.begin() as s:
        s.execute(text("insert into fuentes (nombre, web, url, mapeo, extracto) values "
                       "('extracto-t17c', 'https://www.solo-extracto.test', "
                       "'https://api.solo-extracto.test/x', '{}', true)"))
    try:
        catalogo = _catalogo(motor_app, "https://www.solo-extracto.test/oferta/1")
        r = c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
        assert r.status_code == 202 and r.json()["pedir_texto"]
        assert _cuenta(motor_app, "importaciones") == 0 and _cuenta(motor_app, "tareas") == 0
    finally:
        with motor_migrador.begin() as s:
            s.execute(text("delete from fuentes where nombre='extracto-t17c'"))


@pytest.mark.bd
def test_un_portal_vetado_no_se_lee(app, motor_app):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    catalogo = _catalogo(motor_app, "https://www.linkedin.com/jobs/view/123")
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
    assert r.json()["pedir_texto"] and _cuenta(motor_app, "importaciones") == 0


@pytest.mark.bd
def test_sin_texto_el_aviso_sale_con_extracto_y_con_sin_copiar(app, motor_app):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    extracto = _catalogo(motor_app, "https://www.linkedin.com/jobs/view/1")
    sin_copiar = _catalogo(motor_app, None, sin_copiar=True)
    for oferta, esperado in ((extracto, "extracto"), (sin_copiar, "sin_texto")):
        sin_extracto = c.post("/api/candidaturas", headers=h, json={"oferta_id": oferta})
        assert sin_extracto.json().get("pedir_texto")   # sin enlace legible, primero pide el texto
        r = c.post("/api/candidaturas", headers=h, json={"oferta_id": oferta, "con_extracto": True})
        assert r.status_code == 202 and "id" in r.json()
        assert c.get(f"/api/candidaturas/{r.json()['id']}").json()["texto_parcial"] == esperado


@pytest.mark.bd
def test_una_oferta_cerrada_no_lee_ni_encola_nada(app, motor_app):
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    catalogo = _catalogo(motor_app, cerrada=True)
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": catalogo})
    assert r.status_code == 409 and "ya no está abierta" in r.json()["detail"]
    assert _cuenta(motor_app, "importaciones") == 0 and _cuenta(motor_app, "tareas") == 0
