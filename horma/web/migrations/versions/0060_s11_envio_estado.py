"""Spec 011, parte 2, bloque D (RF-11.11 a 11.13 y 11.35b): lo que cada envío guarda para su registro (PDF y
captura en Postgres) y la lista de envíos que el programador puede avanzar.

Revision ID: 0060
Revises: 0059
"""
from alembic import op

revision = "0060"
down_revision = "0059"
branch_labels = None
depends_on = None

COLUMNAS = ("motivo text", "portal text", "enlace_politica text", "pdf text", "cv_pdf bytea",
            "carta_pdf bytea", "captura bytea", "coste numeric(12, 6) NOT NULL DEFAULT 0",
            "preparado_en timestamptz", "enviado_en timestamptz")


def upgrade() -> None:
    for columna in COLUMNAS:
        op.execute(f"ALTER TABLE envios ADD COLUMN {columna}")
    # El programador no tiene usuaria: solo ve de quién es cada envío por avanzar, nada de su contenido.
    op.execute("""
    CREATE FUNCTION envios_por_avanzar() RETURNS TABLE (id integer, usuaria_id integer, estado text)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT e.id, e.usuaria_id, e.estado FROM envios e
        WHERE e.estado IN ('preparando', 'pendiente_de_ti', 'en_tanda', 'enviando') ORDER BY e.id
    $$;
    REVOKE ALL ON FUNCTION envios_por_avanzar() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION envios_por_avanzar() TO horma_app;
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION envios_por_avanzar()")
    for columna in COLUMNAS:
        op.execute(f"ALTER TABLE envios DROP COLUMN {columna.split()[0]}")
