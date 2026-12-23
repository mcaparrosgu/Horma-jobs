"""Spec 013 · T17b (RF-13.4b): «Ideas para medirlo» en el aviso «Sin cifras» de Perfil."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
from pathlib import Path

import pytest
from test_f3_t14_t17_api import app, archivos, entrar

from horma.llm.simulado import ProveedorSimulado
from horma.tools.ideas_logros import GENERALES
from horma.web.services import ideas_logros as servicio

RAIZ = Path(__file__).resolve().parent.parent / "horma"
RESPUESTA = {"preguntas": ["¿Cuántas mesas llevabas por turno?", "¿Cuántos pedidos salían por hora?",
                           "¿Había horas punta con más clientes?"], "instrucciones_embebidas": []}


@pytest.mark.bd
def test_las_generales_salen_sin_esperar_y_sin_llamar_al_modelo(app):
    c, h, u = entrar(app)
    r = c.get("/api/perfil/ideas-logros/generales")
    assert r.status_code == 200 and r.json() == {"generales": list(GENERALES)}
    assert entrar(app, "google-B")[0].get("/api/perfil/ideas-logros/generales").status_code == 200


def test_sin_sesion_no_hay_generales(app):
    from fastapi.testclient import TestClient
    assert TestClient(app).get("/api/perfil/ideas-logros/generales").status_code == 401


@pytest.mark.bd
def test_las_del_puesto_llegan_despues_y_no_entran_en_ninguna_candidatura(app, motor_app):
    c, h, u = entrar(app)
    prov = ProveedorSimulado([RESPUESTA])
    r = servicio.ideas(motor_app, u, "Camarera", "Atendía mesas", proveedor=prov)
    assert r["del_puesto"] == RESPUESTA["preguntas"]
    # Nada del flujo de candidatura ni del servicio que lo prepara toca las ideas: no pueden llegar al CV.
    for ruta in [*(RAIZ / "flows").glob("*.py"), RAIZ / "web" / "services" / "candidaturas.py",
                 *(RAIZ / "agents" / "redactor_cv").glob("*"),
                 *(RAIZ / "agents" / "redactor_carta").glob("*")]:
        if ruta.is_file():
            assert "ideas_logros" not in ruta.read_text(encoding="utf-8"), ruta


def test_el_aviso_sin_cifras_ofrece_el_boton_y_avisa_de_que_son_solo_preguntas():
    js = "".join((RAIZ / "web" / "static" / n).read_text(encoding="utf-8") for n in ("perfil.js", "ideas.js"))
    textos = (RAIZ / "web" / "static" / "textos.js").read_text(encoding="utf-8")
    assert "mostrarIdeas" in js and 'a.regla === "sin_cifras"' in js and "/api/perfil/ideas-logros" in js
    assert "Añadir al CV" in textos and "no inventa nada" in textos   # D-301
