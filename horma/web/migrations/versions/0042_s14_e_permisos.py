"""Spec 014, bloque E (RF-14.16c): el «sí» anotado (fecha, quién y qué cubre). Rellena los tres que ya había:
se pidieron «sin usuarias reales», así que no cubren usuarias ni pago (D-224, D-236).

Revision ID: 0042
Revises: 0041
"""
import sqlalchemy as sa
from alembic import op

revision = "0042"
down_revision = "0041"
branch_labels = None
depends_on = None

YA_ANOTADOS = {"infoempleo.com": "Infoempleo", "stratos-ad.com": "Stratos", "hacesfalta.org": "Hacesfalta"}


def upgrade() -> None:
    op.execute("ALTER TABLE calificaciones_fuente ADD COLUMN permiso_fecha date, "
               "ADD COLUMN permiso_quien text, ADD COLUMN permiso_cubre_pago boolean")
    for dominio, quien in YA_ANOTADOS.items():
        op.get_bind().execute(sa.text(
            "update calificaciones_fuente set permiso_fecha='2026-12-04', permiso_quien=:q, "
            "permiso_cubre_pago=false where dominio=:d and apta and motivos->>0 like :m"),
            {"q": quien, "d": dominio, "m": "Calificación manual%«Sí» escrito%"})


def downgrade() -> None:
    op.execute("ALTER TABLE calificaciones_fuente DROP COLUMN permiso_fecha, DROP COLUMN permiso_quien, "
               "DROP COLUMN permiso_cubre_pago")
