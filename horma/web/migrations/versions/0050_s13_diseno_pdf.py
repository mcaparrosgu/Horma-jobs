"""Spec 013 (RF-13.26): el último diseño de PDF que eligió la usuaria, para ofrecérselo otra vez.

Revision ID: 0050
Revises: 0049
"""
from alembic import op

revision = "0050"
down_revision = "0049"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE ajustes_perfil ADD COLUMN diseno_pdf text")


def downgrade() -> None:
    op.execute("ALTER TABLE ajustes_perfil DROP COLUMN diseno_pdf")
