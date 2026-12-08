"""Spec 014 · 5b: la migración de índices de `tareas`, `llm_llamadas` y `ofertas` sube y baja limpia."""
import importlib

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from tests.conftest import RAIZ

pytestmark = pytest.mark.bd
MIGRACION = importlib.import_module("horma.web.migrations.versions.0051_s14_indices_catalogo")


def _existentes(c) -> set[str]:
    return {r[0] for r in c.execute(text("select indexname from pg_indexes where schemaname='public'"))}


def test_los_indices_suben_y_bajan(bd_migrada, motor_migrador, bd_limpia):
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0050")
    with motor_migrador.connect() as c:
        assert not set(MIGRACION.INDICES) & _existentes(c)
    command.upgrade(cfg, "head")
    with motor_migrador.connect() as c:
        assert set(MIGRACION.INDICES) <= _existentes(c)
