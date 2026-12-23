# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T04 (RF-15.2, RF-15.20): el nombre se pide antes del primer CV, prellenado con el de Google."""
from pathlib import Path

import pytest
from test_f2_t15_t19_api import MD, _propietario, subir  # noqa: F401
from test_s15_entrada import IdentidadFalsa as _Base

from horma.web.main import crear_app

ESTATICOS = Path("horma/web/static")


class IdentidadFalsa(_Base):
    async def sub_desde_callback(self, request) -> str:
        if request.query_params.get("nombre"):
            request.state.nombre_google = request.query_params["nombre"]
        return await super().sub_desde_callback(request)


@pytest.fixture
def cliente(motor_app, bd_limpia, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from horma import config

    monkeypatch.setenv("RUTA_ARCHIVOS", str(tmp_path / "archivos"))
    config.ajustes.cache_clear()
    with TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), follow_redirects=False) as c:
        yield c
    config.ajustes.cache_clear()


def _entrar(cliente, sub="google-A", nombre=None):
    url = f"/auth/google/callback?code={sub}" + (f"&nombre={nombre}" if nombre else "")
    assert cliente.get(url).status_code == 302
    return {"X-CSRF-Token": cliente.get("/api/yo").json()["csrf"]}


def test_google_pide_el_nombre_ademas_del_correo():
    fuente = Path("horma/web/auth/identidad.py").read_text(encoding="utf-8")
    assert '"scope": "openid email profile"' in fuente and "nombre_google" in fuente


@pytest.mark.bd
def test_el_nombre_de_google_prellena_el_contacto_solo_si_esta_vacio(cliente):
    h = _entrar(cliente, nombre="Lucía Ferrer")
    assert cliente.get("/api/perfil/contacto").json()["nombre"] == "Lucía Ferrer"
    cliente.put("/api/perfil/contacto", json={"nombre": "Lucía F."}, headers=h)
    _entrar(cliente, nombre="Otro Nombre")
    assert cliente.get("/api/perfil/contacto").json()["nombre"] == "Lucía F."


@pytest.mark.bd
@pytest.mark.usefixtures("nombre_exigido")
def test_sin_nombre_el_primer_cv_no_se_sube_y_con_nombre_se_guarda_en_el_contacto(cliente):
    h = _entrar(cliente)
    r = subir(cliente, h)
    assert r.status_code == 422 and "nombre" in r.json()["detail"].lower()
    assert cliente.get("/api/cv").json() == []
    r = subir(cliente, h, tu_nombre="  Lucía   Ferrer ")
    assert r.status_code == 201, r.text
    assert cliente.get("/api/perfil/contacto").json()["nombre"] == "Lucía Ferrer"
    assert subir(cliente, h, nombre="Otro").status_code == 201   # ya lo tiene: no vuelve a pedirlo


@pytest.mark.bd
@pytest.mark.usefixtures("nombre_exigido")
def test_el_lote_tambien_lo_exige(cliente):
    h = _entrar(cliente)
    r = cliente.post("/api/cv/lote", headers=h, files=[("archivos", ("cv.md", MD))])
    assert r.status_code == 422 and "nombre" in r.json()["detail"].lower()
    r = cliente.post("/api/cv/lote", headers=h, files=[("archivos", ("cv.md", MD))], data={"tu_nombre": "Lucía Ferrer", "clases": "fuente"})
    assert r.status_code == 201, r.text
    assert cliente.get("/api/perfil/contacto").json()["nombre"] == "Lucía Ferrer"


@pytest.mark.bd
@pytest.mark.usefixtures("nombre_exigido")
def test_con_el_nombre_de_google_ya_se_puede_subir(cliente):
    h = _entrar(cliente, nombre="Lucía Ferrer")
    assert subir(cliente, h).status_code == 201


def test_la_pantalla_pide_el_nombre_y_dice_que_hace_horma_con_el_cv():
    html = (ESTATICOS / "perfil.html").read_text(encoding="utf-8")
    js = (ESTATICOS / "perfil.js").read_text(encoding="utf-8")
    assert 'id="tu-nombre"' in html and "Tu nombre completo (sale en tus CV y cartas; la IA no lo ve)" in html
    assert "Horma lee tu CV con un modelo de IA (Claude, de Anthropic, en EE. UU.)" in html
    assert "Puedes borrar tu CV cuando quieras." in html
    assert "tu_nombre" in js and "Escribe tu nombre" in js
