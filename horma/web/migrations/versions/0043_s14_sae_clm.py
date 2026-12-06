"""Spec 014 (D-157): las fuentes de SAE y Castilla-La Mancha, por navegador e inactivas.

Revision ID: 0043
Revises: 0042
"""
import sqlalchemy as sa
from alembic import op

revision = "0043"
down_revision = "0042"
branch_labels = None
depends_on = None

NUEVAS = ("sae", "castilla-la-mancha")


def upgrade() -> None:
    from horma.tools.semilla import fuentes_semilla
    from horma.web.semilla import sembrar_fuentes

    conexion = op.get_bind()
    sembrar_fuentes(conexion)
    campos = {"nombre", "conector", "via", "pausa_s", "hosts"}
    for f in fuentes_semilla():
        if f.nombre in NUEVAS:
            conexion.execute(sa.text(
                "update fuentes set conector=:conector, via=:via, pausa_s=:pausa_s, hosts=:hosts "
                "where nombre=:nombre"), f.model_dump(include=campos))


def downgrade() -> None:
    op.get_bind().execute(sa.text("delete from fuentes where nombre = any(:n) and not activa"),
                          {"n": list(NUEVAS)})
