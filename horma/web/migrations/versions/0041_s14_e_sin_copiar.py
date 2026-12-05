"""Spec 014, bloque E (RF-14.16b): ofertas «sin copiar» y fuera el ajuste de D-177.

Revision ID: 0041
Revises: 0040
"""
from alembic import op

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE ofertas ADD COLUMN sin_copiar boolean NOT NULL DEFAULT false, "
               "ADD COLUMN huella_analisis text")
    op.execute("DELETE FROM ajustes_sistema WHERE clave = 'texto_si_prohiben_copiar'")


def downgrade() -> None:
    op.execute("INSERT INTO ajustes_sistema (clave, valor, fabrica) "
               "VALUES ('texto_si_prohiben_copiar', 0, 0)")
    op.execute("ALTER TABLE ofertas DROP COLUMN sin_copiar, DROP COLUMN huella_analisis")
