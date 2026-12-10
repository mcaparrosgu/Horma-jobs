"""Spec 011, parte 2, bloque H (RF-11.21 a 11.23b): la tanda diaria, parar y la vigilancia de portales.

`tandas_envio` (una fila por usuaria y día), lo que cada envío sabe de su tanda y de si ella lo paró, el
apagado general en `ajustes_sistema`, escritura en `portales_envio` y dos tipos de alerta.

Revision ID: 0061
Revises: 0060
"""
from alembic import op

revision = "0061"
down_revision = "0060"
branch_labels = None
depends_on = None

ALERTAS = "'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible'"


def upgrade() -> None:
    op.execute(f"""
    CREATE TABLE tandas_envio (
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        fecha date NOT NULL,
        preparada_en timestamptz,
        aviso_en timestamptz,
        lanzada_en timestamptz,
        PRIMARY KEY (usuaria_id, fecha)
    );
    ALTER TABLE tandas_envio ENABLE ROW LEVEL SECURITY;
    CREATE POLICY propia ON tandas_envio FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    GRANT SELECT, INSERT, UPDATE, DELETE ON tandas_envio TO horma_app;

    ALTER TABLE envios ADD COLUMN tanda_fecha date, ADD COLUMN avisado_en timestamptz,
        ADD COLUMN parado_en timestamptz, ADD COLUMN parado_porque text;

    GRANT INSERT, UPDATE ON portales_envio TO horma_app;
    INSERT INTO ajustes_sistema (clave, valor, fabrica) VALUES ('envio_apagado', 0, 0);

    ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check,
        ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({ALERTAS}, 'envio_pausa', 'envio_tanda'));

    -- El programador no tiene usuaria: solo ve quién tiene envío y a qué hora, nada de su contenido.
    CREATE FUNCTION envio_horarios() RETURNS TABLE (usuaria_id integer, hora time, dias integer[], huso text)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT e.usuaria_id, e.hora, e.dias, e.huso FROM envio_usuaria e ORDER BY e.usuaria_id
    $$;
    REVOKE ALL ON FUNCTION envio_horarios() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION envio_horarios() TO horma_app;
    """)


def downgrade() -> None:
    op.execute(f"""
    DROP FUNCTION envio_horarios();
    DELETE FROM alertas WHERE tipo LIKE 'envio%';
    ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check,
        ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({ALERTAS}));
    DELETE FROM ajustes_sistema WHERE clave = 'envio_apagado';
    REVOKE INSERT, UPDATE ON portales_envio FROM horma_app;
    ALTER TABLE envios DROP COLUMN tanda_fecha, DROP COLUMN avisado_en, DROP COLUMN parado_en,
        DROP COLUMN parado_porque;
    DROP TABLE tandas_envio;
    """)
