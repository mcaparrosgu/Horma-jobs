"""Spec 015, bloque O (RF-15.36 y 15.38): la huella del archivo subido y, solo si ella pide guardar el
original, la clave que lo cifra, envuelta con la clave maestra. `ruta` sigue sin nulos (RF-18.13).

Revision ID: 0063
Revises: 0062
"""
from alembic import op

revision = "0063"
down_revision = "0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE cv_archivos ADD COLUMN huella text, ADD COLUMN clave_envuelta bytea")


def downgrade() -> None:
    op.execute("ALTER TABLE cv_archivos DROP COLUMN clave_envuelta, DROP COLUMN huella")
