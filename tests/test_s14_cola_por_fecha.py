"""Spec 014 · cola de análisis por fecha de publicación, con reparto por fuente (D-247; RF-14.18). Sin red ni
gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
from datetime import date

import pytest
from sqlalchemy import text

from horma.tools import normalizar
from horma.web.db import sesion_sistema
from horma.web.queue import lotes as tarea
from horma.web.services import ofertas as servicio

pytestmark = [pytest.mark.bd, pytest.mark.lotes]


@pytest.fixture
def activas(motor_app, bd_limpia):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true where nombre in ('arbeitnow', 'lidl')"))


def _masivas(motor, fuente, n, dias_atras, desde=0):
    """n ofertas pendientes de la fuente, publicadas hace `dias_atras` días, sin pasar por la API."""
    with sesion_sistema(motor) as s:
        s.execute(text(
            "insert into ofertas (texto_crudo, fuente_id, id_externo, huella, publicada_en) "
            "select 'Puesto ' || g || E'\\n\\nTexto', (select id from fuentes where nombre=:f), :f || g, "
            "'h' || :f || g, current_date - cast(:d as int) "
            "from generate_series(cast(:a as int), cast(:b as int)) g"),
            {"f": fuente, "a": desde, "b": desde + n - 1, "d": dias_atras})


def _por_fuente(motor, limite):
    cuenta: dict[str, int] = {}
    for p in tarea.peticiones(motor, limite):
        fuente = p["usuario"].split('"fuente":"')[1].split('"')[0]
        cuenta[fuente] = cuenta.get(fuente, 0) + 1
    return cuenta


def test_la_de_hoy_de_una_fuente_sale_antes_que_una_carga_antigua_de_otra(motor_app, activas):
    _masivas(motor_app, "lidl", 1, 0)                  # la de hoy, con el id más bajo
    _masivas(motor_app, "arbeitnow", 5000, 400)        # la carga inicial: ids más altos y antiguas
    assert _por_fuente(motor_app, 100)["lidl"] == 1


def test_ninguna_fuente_ocupa_mas_de_su_parte_mientras_otras_esperan(motor_app, activas):
    _masivas(motor_app, "arbeitnow", 400, 0)           # más nuevas y más numerosas
    _masivas(motor_app, "lidl", 10, 30)
    # Lote de 40: cada fuente tiene derecho a 10; si hubiera que elegir solo por fecha, lidl no entraría.
    assert _por_fuente(motor_app, 40) == {"arbeitnow": 30, "lidl": 10}


def test_si_solo_espera_una_fuente_se_lleva_todo_el_lote(motor_app, activas):
    _masivas(motor_app, "arbeitnow", 100, 0)
    assert _por_fuente(motor_app, 40) == {"arbeitnow": 40}


def test_dentro_de_una_fuente_salen_primero_las_mas_recientes(motor_app, activas):
    _masivas(motor_app, "arbeitnow", 3, 10, desde=0)
    _masivas(motor_app, "arbeitnow", 3, 1, desde=3)
    assert [p["id"] for p in tarea.peticiones(motor_app, 3)] == ["6", "5", "4"]


def test_la_fecha_sale_de_la_cabecera_del_texto_y_sin_ella_cuenta_la_de_llegada(motor_app, activas):
    def entrar(texto, id_externo):
        return servicio.recibir(motor_app, texto, fuente="lidl", id_externo=id_externo)["id"]

    antigua = entrar("Puesto A\nPublicada: 2026-11-01\n\nTexto del puesto.", "a")
    reciente = entrar("Puesto B\nPublicada: 2026-12-01\n\nTexto del puesto.", "b")
    sin_fecha = entrar("Puesto C\n\nTexto del puesto.", "c")
    with sesion_sistema(motor_app) as s:
        fechas = dict(s.execute(text("select id, publicada_en from ofertas")).all())
    assert fechas == {antigua: date(2026, 11, 1), reciente: date(2026, 12, 1), sin_fecha: None}
    # Sin fecha, cuenta el día en que llegó (hoy): va la primera.
    assert [p["id"] for p in tarea.peticiones(motor_app, 3)] == [str(sin_fecha), str(reciente), str(antigua)]


@pytest.mark.parametrize("cabecera, esperada", [
    ("Publicada: 2026-12-05", date(2026, 12, 5)),
    ("Publicada: 2026-12-05T10:30:00+01:00", date(2026, 12, 5)),
    ("Publicada: 2026-02-31", None),
    ("Publicada: hace 3 días", None),
    ("Contrato: fijo", None)])
def test_fecha_de_cabecera(cabecera, esperada):
    assert normalizar.fecha_publicada(f"Puesto\n{cabecera}\n\nTexto") == esperada
