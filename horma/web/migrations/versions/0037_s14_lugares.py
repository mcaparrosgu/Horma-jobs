"""Spec 014, RF-14.31: los lugares de «Qué buscas» (texto, tipo y código), con origen «usuaria».

Revision ID: 0037
Revises: 0036
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("preferencias", sa.Column("lugares", postgresql.JSONB(), nullable=False,
                                            server_default=sa.text("'[]'::jsonb")))


def downgrade() -> None:
    op.drop_column("preferencias", "lugares")
