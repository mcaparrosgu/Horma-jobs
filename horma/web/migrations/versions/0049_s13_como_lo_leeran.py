"""Spec 013 (RF-13.18, RF-13.19): lo que leyeron el lector IA y la persona de selección sobre el texto final,
para «Cómo lo leerán», y si ella editó después (entonces dicen «Leído antes de tus cambios»).

Revision ID: 0049
Revises: 0048
"""
from alembic import op

revision = "0049"
down_revision = "0048"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE candidaturas "
               "ADD COLUMN lectura_ia jsonb NOT NULL DEFAULT '[]', "
               "ADD COLUMN preguntas_persona jsonb NOT NULL DEFAULT '[]', "
               "ADD COLUMN editada boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    op.execute("ALTER TABLE candidaturas DROP COLUMN lectura_ia, DROP COLUMN preguntas_persona, "
               "DROP COLUMN editada")
