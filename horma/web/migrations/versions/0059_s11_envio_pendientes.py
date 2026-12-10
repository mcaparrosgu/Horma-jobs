"""Spec 011, parte 2, bloque C (RF-11.10): lo que para un envío («Pendientes de ti») y lo que ya está
respondido, en la fila de `envios` (D-004).

Revision ID: 0059
Revises: 0058
"""
from alembic import op

revision = "0059"
down_revision = "0058"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE envios ADD COLUMN pendientes jsonb NOT NULL DEFAULT '[]';
    ALTER TABLE envios ADD COLUMN respuestas jsonb NOT NULL DEFAULT '[]';
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE envios DROP COLUMN pendientes; ALTER TABLE envios DROP COLUMN respuestas;")
