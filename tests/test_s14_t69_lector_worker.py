"""Spec 014, T69 (RF-14.44): el trabajo `leer_url` usa el lector por capas, con Apify de respaldo."""
import inspect

from horma.tools.leer_enlace import leer_enlace
from horma.tools.leer_pagina import leer_pagina
from horma.web.queue import worker


def test_el_worker_lee_los_enlaces_por_capas():
    assert worker.Dependencias.__dataclass_fields__["lector"].default is leer_enlace
    assert inspect.signature(worker.procesar_una).parameters["lector"].default is leer_enlace


def test_el_respaldo_es_apify():
    assert inspect.signature(leer_enlace).parameters["respaldo"].default is leer_pagina
