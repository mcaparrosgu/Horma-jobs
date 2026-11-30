"""Spec 014, rama ingesta-a: lo que `fuentes` necesita para RT-15 a RT-19.

Adelanta estas columnas de la migración del plan (T12 añade el resto). Las fuentes ya sembradas reciben la
paginación de `config/endpoints.json`.

Revision ID: 0034
Revises: 0033
"""
import json

from alembic import op
from sqlalchemy import text

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
ALTER TABLE fuentes
    ADD COLUMN conector text NOT NULL DEFAULT 'api_json',
    ADD COLUMN via text NOT NULL DEFAULT 'api'
        CHECK (via IN ('api', 'feed', 'sitemap', 'html', 'navegador', 'apify', 'extracto')),
    ADD COLUMN pausa_s double precision NOT NULL DEFAULT 1 CHECK (pausa_s >= 1),
    ADD COLUMN licencia_abierta boolean NOT NULL DEFAULT false,
    ADD COLUMN estado text NOT NULL DEFAULT 'activa'
        CHECK (estado IN ('activa', 'pausada', 'no_apta', 'aviso')),
    ADD COLUMN motivo_estado text,
    ADD COLUMN estado_incremental jsonb NOT NULL DEFAULT '{}';
""")
    from horma.tools.semilla import fuentes_semilla

    conexion = op.get_bind()
    for f in fuentes_semilla():  # solo añade las claves de paginación que falten; no toca lo editado
        extra = {k: f.mapeo[k] for k in ("siguiente", "desplazamiento", "total") if k in f.mapeo}
        if extra:
            conexion.execute(text(
                "update fuentes set mapeo = cast(:m as jsonb) || mapeo where nombre = :n and url = :u"),
                {"m": json.dumps(extra), "n": f.nombre, "u": f.url})


def downgrade() -> None:
    op.execute("ALTER TABLE fuentes DROP COLUMN conector, DROP COLUMN via, DROP COLUMN pausa_s, "
               "DROP COLUMN licencia_abierta, DROP COLUMN estado, DROP COLUMN motivo_estado, "
               "DROP COLUMN estado_incremental")
