"""Spec 013 (RF-13.10, D-057): la persona de selección que da la oferta (nombre y trato), para el saludo de la
carta. Nula en las ofertas guardadas antes: siguen cargando.

Revision ID: 0046
Revises: 0045
"""
from alembic import op

revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE ofertas ADD COLUMN persona_seleccion jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE ofertas DROP COLUMN persona_seleccion")
