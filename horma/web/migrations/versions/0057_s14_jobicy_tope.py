"""Spec 014 (D-304): el tope de la API de Jobicy es todo lo que da; llegar a él es una pasada completa.

Añade `tope_api` al mapeo de Jobicy sin tocar el resto de lo editado.

Revision ID: 0057
Revises: 0056
"""
from alembic import op

revision = "0057"
down_revision = "0056"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE fuentes SET mapeo = mapeo || jsonb_build_object('tope_api', 'entero') "
               "WHERE nombre = 'jobicy'")


def downgrade() -> None:
    op.execute("UPDATE fuentes SET mapeo = mapeo - 'tope_api' WHERE nombre = 'jobicy'")
