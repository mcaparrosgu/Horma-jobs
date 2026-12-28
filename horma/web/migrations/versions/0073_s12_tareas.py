"""Spec 012 (RF-12.43 a 12.45, D-415): las tareas del anuncio. `NULL` es «aún sin leer»: solo lo que ya
estaba analizado. Lo que entre después nace con la lista vacía y el análisis la rellena.

Revision ID: 0073
Revises: 0072
"""
from alembic import op

revision = "0073"
down_revision = "0072"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE ofertas ADD COLUMN tareas jsonb")
    op.execute("ALTER TABLE ofertas ALTER COLUMN tareas SET DEFAULT '[]'::jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE ofertas DROP COLUMN tareas")
