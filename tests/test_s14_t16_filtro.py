"""Spec 014 · T16 (RF-14.12): el filtro por código antes de entregar. Datos inventados."""
from datetime import UTC, datetime, timedelta

import pytest

from horma.ingesta import filtro
from horma.tools.normalizar import oferta_a_texto

AHORA = datetime(2026, 11, 30, tzinfo=UTC)
MAPEO = {k: k for k in ("id", "titulo", "ubicacion", "pais", "fecha", "caduca", "url", "descripcion",
                        "remoto")}


def motivo(extracto=False, antiguedad=60, **cambios):
    item = {"id": "1", "titulo": "Dependiente", "ubicacion": "Madrid", "url": "https://a.es/1",
            "descripcion": "Atención en tienda.", "fecha": "2026-11-20", **cambios}
    o = oferta_a_texto({k: v for k, v in item.items() if v is not None}, MAPEO)
    return filtro.motivo(o, AHORA, antiguedad, extracto=extracto)


def test_una_oferta_normal_entra():
    assert motivo() is None


def test_las_antiguas_de_mcdonalds_quedan_fuera():
    fechas = [(datetime(2025, 12, 31) - timedelta(days=n * 3)).date().isoformat() for n in range(94)]
    assert {motivo(fecha=f) for f in fechas} == {"antigua"}


def test_con_cierre_futuro_entra_aunque_sea_vieja():
    assert motivo(fecha="2026-09-01", caduca="2026-12-30") is None
    assert motivo(fecha="2026-09-01") == "antigua"
    assert motivo(fecha="2026-09-01", antiguedad=120) is None


@pytest.mark.parametrize("fecha", ["2026-01-05T10:00:00Z", "Mon, 05 Jan 2026 10:00:00 +0000", "05/01/2026",
                                   1767607200])
def test_entiende_los_formatos_de_fecha_de_las_fuentes(fecha):
    assert motivo(fecha=fecha) == "antigua"


def test_cerrada_sin_titulo_o_sin_url():
    assert motivo(caduca="2026-11-29") == "cerrada"
    assert motivo(titulo=None) == "sin_titulo"
    assert motivo(url=None) == "sin_url"


def test_sin_texto_solo_entra_si_la_fuente_es_de_extracto():
    assert motivo(descripcion=None) == "sin_texto"
    assert motivo(descripcion=None, extracto=True) is None


@pytest.mark.parametrize("cambios, esperado", [
    ({"ubicacion": "Berlin"}, "fuera_espana"),
    ({"ubicacion": "Berlin", "remoto": True}, "fuera_espana"),
    ({"ubicacion": None}, "fuera_espana"),
    ({"ubicacion": "Madrid", "pais": "AR"}, "fuera_espana"),
    ({"ubicacion": "Polígono norte", "pais": "ES"}, None),
    ({"ubicacion": "Worldwide", "remoto": True}, None),
    ({"ubicacion": "Europe", "remoto": True}, None),
    ({"ubicacion": "Spain, Portugal"}, None),
    ({"ubicacion": "Anywhere"}, None),
    ({"ubicacion": "USA only", "remoto": True}, "fuera_espana"),
])
def test_de_espana_o_en_remoto_con_espana_elegible(cambios, esperado):
    assert motivo(**cambios) == esperado
