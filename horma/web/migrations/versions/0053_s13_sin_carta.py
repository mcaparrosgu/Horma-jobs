"""Spec 013, T23: carta opcional. La candidatura recuerda si ella no quiere carta (también al reintentar).

Revision ID: 0053
Revises: 0052
"""
from alembic import op

revision = "0053"
down_revision = "0052"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE candidaturas ADD COLUMN IF NOT EXISTS sin_carta boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    op.execute("ALTER TABLE candidaturas DROP COLUMN IF EXISTS sin_carta")
