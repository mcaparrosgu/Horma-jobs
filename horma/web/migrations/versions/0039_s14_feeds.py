"""Spec 014: las fuentes de feed con URL pública (D-203), inactivas. La de Infoempleo no se siembra: su URL
solo vive en la base.

Revision ID: 0039
Revises: 0038
"""
import sqlalchemy as sa
from alembic import op

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None

NUEVAS = ("stratos", "hacesfalta")


def upgrade() -> None:
    from horma.tools.semilla import fuentes_semilla
    from horma.web.semilla import sembrar_fuentes

    conexion = op.get_bind()
    sembrar_fuentes(conexion)
    for f in fuentes_semilla():
        if f.nombre in NUEVAS:
            conexion.execute(sa.text("update fuentes set conector=:conector, via=:via where nombre=:nombre"),
                             f.model_dump(include={"nombre", "conector", "via"}))


def downgrade() -> None:
    op.get_bind().execute(sa.text("delete from fuentes where nombre = any(:n) and not activa"),
                          {"n": list(NUEVAS)})
