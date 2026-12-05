"""Spec 014, bloque E (D-228): la calificación anota si las condiciones limitan el uso («a permiso»).

Revision ID: 0040
Revises: 0039
"""
import sqlalchemy as sa
from alembic import op

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("calificaciones_fuente",
                  sa.Column("limita_uso", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("calificaciones_fuente", "limita_uso")
