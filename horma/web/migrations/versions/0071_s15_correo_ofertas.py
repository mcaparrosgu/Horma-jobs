"""Spec 015 (T24, RF-15.29 a 15.35): el correo con tus ofertas nuevas, en los ajustes de la usuaria.

`correo_ofertas` es `nunca` de fábrica; `correo_ofertas_ultimo`, desde cuándo cuentan las ofertas nuevas (al
encenderlo y en cada envío); `correo_ofertas_enviadas`, las que ya salieron, para no repetirlas; y
`correo_ofertas_rebotado_en`, el rebote que lo apagó. La tabla ya está en el registro de tablas con dueña, así
que se borra y se descarga con la cuenta. La función deja a la periódica saber a quién mirar, sin más datos.

Revision ID: 0071
Revises: 0078
"""
from alembic import op

revision = "0071"
down_revision = "0078"  # la última que haya en main al fusionar
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE ajustes_perfil
        ADD COLUMN correo_ofertas text NOT NULL DEFAULT 'nunca'
            CHECK (correo_ofertas IN ('nunca', 'semanal', 'diario')),
        ADD COLUMN correo_ofertas_ultimo timestamptz,
        ADD COLUMN correo_ofertas_enviadas integer[] NOT NULL DEFAULT '{}',
        ADD COLUMN correo_ofertas_rebotado_en timestamptz;

    CREATE FUNCTION usuarias_con_correo_ofertas() RETURNS SETOF integer LANGUAGE sql STABLE
    SECURITY DEFINER SET search_path = public AS $$
        SELECT a.usuaria_id FROM ajustes_perfil a JOIN usuarias u ON u.id = a.usuaria_id
        WHERE a.correo_ofertas <> 'nunca' AND u.baja_pedida_en IS NULL ORDER BY 1
    $$;
    REVOKE ALL ON FUNCTION usuarias_con_correo_ofertas() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION usuarias_con_correo_ofertas() TO horma_app;
    """)


def downgrade() -> None:
    op.execute("""
    DROP FUNCTION usuarias_con_correo_ofertas();
    ALTER TABLE ajustes_perfil DROP COLUMN correo_ofertas_rebotado_en, DROP COLUMN correo_ofertas_enviadas,
        DROP COLUMN correo_ofertas_ultimo, DROP COLUMN correo_ofertas
    """)
