"""Spec 011, bloque G2 (RF-11.19b y 11.20): qué movió cada correo, para poder deshacerlo, y el aviso de 24 h.

Revision ID: 0078
Revises: 0072
"""
from alembic import op

revision = "0078"
down_revision = "0072"  # 0073 a 0077, sin usar aquí: al fusionar, la última que haya en main
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE correos_entrantes ADD COLUMN cambio jsonb;
    ALTER TABLE correos_entrantes ADD COLUMN contestado_en timestamptz;
    ALTER TABLE envios ADD COLUMN aviso_confirmacion_en timestamptz;

    -- El programador no es de nadie: solo ve de quién es cada envío que espera su confirmación.
    CREATE FUNCTION envios_sin_confirmar(p_antes timestamptz) RETURNS TABLE (id integer, usuaria_id integer)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT e.id, e.usuaria_id FROM envios e JOIN usuarias u ON u.id = e.usuaria_id
        WHERE e.estado = 'sin_confirmar' AND e.aviso_confirmacion_en IS NULL AND e.enviado_en < p_antes
          AND u.baja_pedida_en IS NULL
    $$;
    REVOKE ALL ON FUNCTION envios_sin_confirmar(timestamptz) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION envios_sin_confirmar(timestamptz) TO horma_app;
    """)


def downgrade() -> None:
    op.execute("""
    DROP FUNCTION envios_sin_confirmar(timestamptz);
    ALTER TABLE envios DROP COLUMN aviso_confirmacion_en;
    ALTER TABLE correos_entrantes DROP COLUMN contestado_en;
    ALTER TABLE correos_entrantes DROP COLUMN cambio;
    """)
