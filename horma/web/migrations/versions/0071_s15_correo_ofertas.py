"""Spec 015 (T24, RF-15.29 a 15.35): el correo con tus ofertas nuevas, en los ajustes de la usuaria.

`correo_ofertas` es `nunca` de fábrica; `correo_ofertas_ultimo`, la fecha del último enviado. La tabla ya está
en el registro de tablas con dueña, así que se borra y se descarga con la cuenta.

Revision ID: 0071
Revises: 0072
"""
from alembic import op

revision = "0071"
down_revision = "0072"  # la última que haya en main al fusionar
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE ajustes_perfil
        ADD COLUMN correo_ofertas text NOT NULL DEFAULT 'nunca'
            CHECK (correo_ofertas IN ('nunca', 'semanal', 'diario')),
        ADD COLUMN correo_ofertas_ultimo timestamptz
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE ajustes_perfil DROP COLUMN correo_ofertas_ultimo, DROP COLUMN correo_ofertas")
