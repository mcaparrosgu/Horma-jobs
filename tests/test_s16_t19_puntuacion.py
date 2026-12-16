# ruff: noqa: F811
"""Spec 016, T19 (RF-16.24b; D-319): los signos al terminar de dictar, con proveedor simulado y sin gasto."""
import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401
from test_s16_t06_dictado import _js

from horma import evals_dictado as ev
from horma.llm.simulado import ProveedorSimulado
from horma.tools.puntuacion import mismas_palabras
from horma.web.db import sesion_de
from horma.web.services import entrevista as servicio

DICTADO = "estuve dos años en la barra del bar sol y qué aprendí a no perder los nervios"
PUNTUADO = "Estuve dos años en la barra del Bar Sol. ¿Y qué aprendí? A no perder los nervios."


@pytest.mark.parametrize(("antes", "despues"), [
    (DICTADO, PUNTUADO),
    ("hola qué tal", "¡Hola! ¿Qué tal?"),
    ("subí las ventas un 3,5 por ciento", "Subí las ventas un 3,5 por ciento."),
    ("primero llegaba luego abría", "Primero llegaba; luego, abría."),
])
def test_poner_signos_y_mayusculas_conserva_las_palabras(antes, despues):
    assert mismas_palabras(antes, despues)


@pytest.mark.parametrize(("antes", "despues"), [
    ("yo atendía mesas", "Yo atendía las mesas."),        # añade
    ("pues yo atendía mesas", "Yo atendía mesas."),       # quita una muletilla
    ("esta tarde", "Está tarde."),                        # cambia una tilde
    ("mesas y cajas", "Cajas y mesas."),                  # reordena
    ("fueron 3 5 días", "Fueron 3,5 días."),              # junta dos números
    ("a ver", "Aver."),
])
def test_cambiar_una_palabra_no_conserva_las_palabras(antes, despues):
    assert not mismas_palabras(antes, despues)


def test_el_componente_pide_los_signos_al_terminar_y_solo_de_lo_dictado():
    js = _js("dictado.js")
    assert "/api/entrevista/puntuar" in js and "Poniendo los signos…" in js


def test_el_eval_mide_palabras_y_frases():
    esperado = {"frases": 3, "preguntas": 1}
    bien = {"antes": DICTADO, "despues": PUNTUADO}
    assert ev.comparar(bien, esperado) == []
    assert ev.comparar({"antes": DICTADO, "despues": DICTADO}, esperado) == ["frases", "preguntas"]
    assert "palabras" in ev.comparar({"antes": DICTADO, "despues": "Estuve en el bar."}, esperado)


def _gasto(motor_app, u) -> list[str]:
    with sesion_de(motor_app, u) as s:
        return [r[0] for r in s.execute(text("select tipo from tareas")).all()]


@pytest.mark.bd
def test_devuelve_el_texto_con_signos_y_cuenta_el_gasto(app, motor_app):
    _, _, u = entrar(app, "ana")
    prov = ProveedorSimulado([{"texto": PUNTUADO}])
    assert servicio.puntuar(motor_app, u, DICTADO, proveedor=prov) == PUNTUADO
    assert _gasto(motor_app, u) == ["puntuar_dictado"]


@pytest.mark.bd
def test_si_el_modelo_cambia_una_palabra_se_queda_lo_dictado(app, motor_app):
    _, _, u = entrar(app, "ana")
    prov = ProveedorSimulado([{"texto": "Estuve tres años en la barra."}])
    assert servicio.puntuar(motor_app, u, DICTADO, proveedor=prov) == DICTADO


@pytest.mark.bd
def test_si_el_modelo_falla_se_queda_lo_dictado(app, motor_app):
    _, _, u = entrar(app, "ana")
    assert servicio.puntuar(motor_app, u, DICTADO, proveedor=ProveedorSimulado([])) == DICTADO


@pytest.mark.bd
def test_con_un_dato_delicado_no_se_llama_al_modelo(app, motor_app):
    _, _, u = entrar(app, "ana")
    delicado = "estuve de baja por ansiedad y volví"
    prov = ProveedorSimulado([{"texto": "No debe usarse."}])
    assert servicio.puntuar(motor_app, u, delicado, proveedor=prov) == delicado
    assert _gasto(motor_app, u) == []


@pytest.mark.bd
def test_sin_presupuesto_no_se_llama_al_modelo(app, motor_app, monkeypatch):
    _, _, u = entrar(app, "ana")
    sin_margen = servicio.presupuesto.Margen(0.0, "pase", "dia")
    monkeypatch.setattr(servicio.presupuesto, "margen", lambda *a: sin_margen)
    prov = ProveedorSimulado([{"texto": PUNTUADO}])
    assert servicio.puntuar(motor_app, u, DICTADO, proveedor=prov) == DICTADO
    assert _gasto(motor_app, u) == []


@pytest.mark.bd
def test_la_ruta_pide_csrf_y_devuelve_el_texto(app, monkeypatch):
    c, h, _ = entrar(app, "ana")
    monkeypatch.setattr(servicio, "puntuar", lambda engine, u, t: PUNTUADO)
    assert c.post("/api/entrevista/puntuar", json={"texto": DICTADO}, headers=h).json() == {"texto": PUNTUADO}
    assert c.post("/api/entrevista/puntuar", json={"texto": DICTADO}).status_code in (401, 403)
