"""Salud de la cola (spec 018, RF-18.6): solo dice si está parada. Sin ids, tipos ni datos de usuarias."""
from sqlalchemy import Engine, text

from horma.web.db import sesion_sin_usuaria


def cola_parada(engine: Engine) -> bool:
    with sesion_sin_usuaria(engine) as s:
        return bool(s.execute(text("select cola_parada()")).scalar_one())
