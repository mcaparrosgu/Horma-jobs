"""Spec 011, parte 2, bloque F (RF-11.17 y 11.35d): el paso que el navegador del envío tiene pendiente, en la
fila de `envios` (D-004), y su clave de API de alcance `envio`.

Revision ID: 0062
Revises: 0061
"""
from alembic import op

revision = "0062"
down_revision = "0061"
branch_labels = None
depends_on = None

ALCANCES = "ALTER TABLE claves_api DROP CONSTRAINT claves_api_alcance_check, " \
           "ADD CONSTRAINT claves_api_alcance_check CHECK (alcance IN ({}))"


def upgrade() -> None:
    op.execute("ALTER TABLE envios ADD COLUMN paso jsonb")
    op.execute(ALCANCES.format("'ofertas', 'ingesta', 'envio'"))
    # El navegador no es ninguna usuaria: solo ve de quién es cada paso en curso, nada de su contenido.
    op.execute("""
    CREATE FUNCTION envio_pasos() RETURNS TABLE (id integer, usuaria_id integer)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT e.id, e.usuaria_id FROM envios e WHERE e.paso IS NOT NULL ORDER BY e.id
    $$;
    REVOKE ALL ON FUNCTION envio_pasos() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION envio_pasos() TO horma_app;
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION envio_pasos()")
    op.execute("DELETE FROM claves_api WHERE alcance = 'envio'")
    op.execute(ALCANCES.format("'ofertas', 'ingesta'"))
    op.execute("ALTER TABLE envios DROP COLUMN paso")
