"""Spec 014, fallo de ingesta-a (D-174): una oferta que cambia con el mismo `id_externo` se actualiza. Solo se
reanaliza si cambia algo más que la fecha de publicación, la URL o el cierre."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from conftest import respuesta_analizador
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures
    TAX,
    activar,
    ajustes_prueba,
    app,
    bearer,
    cliente,
    crear_clave,
)

from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from horma.web.queue import worker

pytestmark = pytest.mark.bd

TEXTO = "Dependiente\nEmpresa: Acme\nPublicada: 2026-11-01\nURL: https://a.es/1\n\nAtención en tienda."


def _analisis(titulo):
    juicio = {"generica": False, "fraude": False}
    return [respuesta_analizador({"titulo": titulo, "empresa": "Acme"}, juicio, TAX)]


def _entregar(cliente, clave, texto, **extra):
    return cliente.post("/ofertas", headers=bearer(clave), json={
        "texto": texto, "fuente": "arbeitnow", "id_externo": "1", "url": "https://a.es/1", **extra}).json()


def _oferta(motor):
    with sesion_sistema(motor) as s:
        return dict(s.execute(text("select estado, analisis, titulo, url, texto_crudo, caduca_en "
                                   "from ofertas")).mappings().one())


def _procesar(motor, titulo):
    return worker.procesar_una(motor, ProveedorSimulado(_analisis(titulo)), resolver=None)


def _pendientes(motor):
    with sesion_sistema(motor) as s:
        return s.execute(text("select count(*) from tareas where estado='pendiente' "
                              "and tipo='procesar_oferta'")).scalar_one()


@pytest.fixture
def analizada(cliente, motor_app, motor_migrador):
    activar(motor_app)
    clave = crear_clave(cliente)
    r = _entregar(cliente, clave, TEXTO)
    assert _procesar(motor_app, "Dependiente") == "hecha"
    with motor_migrador.begin() as c:
        u = c.execute(text("insert into usuarias (google_sub) values ('a') returning id")).scalar_one()
        for version, correccion in ((1, None), (2, '{"motivo": "mía"}')):
            c.execute(text("insert into matches (usuaria_id, oferta_id, perfil_version, nota, condiciones, "
                           "huella_perfil, correccion) values (:u, :o, :v, 70, 'medio', 'h', "
                           "cast(:c as jsonb))"), {"u": u, "o": r["id"], "v": version, "c": correccion})
    return clave


def test_solo_fecha_url_y_cierre_se_actualizan_sin_reanalizar(cliente, motor_app, analizada):
    nuevo = TEXTO.replace("2026-11-01", "2026-11-20").replace("a.es/1", "a.es/2")
    r = _entregar(cliente, analizada, nuevo, url="https://a.es/2", caduca_en="2027-01-01T00:00:00+00:00")
    assert r["nueva"] is False and r["cambiada"] is True
    o = _oferta(motor_app)
    assert (o["texto_crudo"], o["url"], o["analisis"]) == (nuevo, "https://a.es/2", "hecho")
    assert o["caduca_en"].year == 2027 and _pendientes(motor_app) == 0


def test_un_cambio_grande_reanaliza_sin_dejar_de_verse(cliente, motor_app, motor_migrador, analizada):
    nuevo = TEXTO + " Turno de noche."
    assert _entregar(cliente, analizada, nuevo)["cambiada"] is True
    _entregar(cliente, analizada, nuevo + " Y festivos.")
    o = _oferta(motor_app)
    assert (o["estado"], o["analisis"], o["titulo"]) == ("procesada", "pendiente", "Dependiente")
    assert _pendientes(motor_app) == 1
    assert _procesar(motor_app, "Dependiente de noche") == "hecha"
    o = _oferta(motor_app)
    assert (o["analisis"], o["titulo"]) == ("hecho", "Dependiente de noche")
    with motor_migrador.connect() as c:  # las notas viejas se borran; la que ella corrigió, se repuntúa
        filas = c.execute(text("select perfil_version, huella_perfil from matches")).all()
    assert [tuple(f) for f in filas] == [(2, None)]


def test_si_el_reanalisis_falla_se_queda_el_anterior(cliente, motor_app, analizada):
    _entregar(cliente, analizada, TEXTO + " Turno de noche.")
    while worker.procesar_una(motor_app, ProveedorSimulado([RuntimeError("x")] * 3),
                              resolver=None) == "pendiente":
        pass
    o = _oferta(motor_app)
    assert (o["estado"], o["analisis"], o["titulo"]) == ("procesada", "hecho", "Dependiente")


def test_igual_que_antes_no_cambia_nada(cliente, motor_app, analizada):
    assert "cambiada" not in _entregar(cliente, analizada, TEXTO)
    assert _pendientes(motor_app) == 0
