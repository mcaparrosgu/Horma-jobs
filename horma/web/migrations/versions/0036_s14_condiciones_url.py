"""Spec 014, RF-14.23: la URL de condiciones que la administradora pone a mano al calificar.

Revision ID: 0036
Revises: 0035
"""
import sqlalchemy as sa
from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("calificaciones_fuente", sa.Column("condiciones_url", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("calificaciones_fuente", "condiciones_url")
