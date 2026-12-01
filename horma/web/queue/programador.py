"""Programador del worker (spec 014, RF-14.8): crea lo vencido, una sola vez aunque el equipo haya dormido
días. `comprobar` recibe el reloj; el paso 7 puede sumar aquí sus propias tareas periódicas."""
from datetime import datetime

from sqlalchemy import Engine

from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo

CADA_HORAS = 24
MARGEN_MINUTOS = 60  # la pasada de hoy no se pierde por empezar un poco antes que la de ayer


def comprobar(engine: Engine, ahora: datetime) -> int:
    """Crea la ejecución de cada fuente vencida. Devuelve cuántas."""
    with sesion_sistema(engine) as s:
        vencidas = repo.fuentes_vencidas(s, ahora, CADA_HORAS, MARGEN_MINUTOS)
        for fuente_id in vencidas:
            repo.crear_ejecucion(s, fuente_id, None)
    return len(vencidas)
