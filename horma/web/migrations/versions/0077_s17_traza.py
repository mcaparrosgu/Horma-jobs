"""Spec 017, bloque Y (RF-17.53 a 17.59; D-426 a D-428): la traza por candidatura.

`trazas`: el texto que recibió el modelo y el que devolvió, solo de las candidaturas de un administrador,
enlazado a su fila de `llm_llamadas` (que sigue sin texto, RT-06). `traza_de_candidatura()` las lee con los
números de la llamada sin dar `SELECT` sobre `llm_llamadas`. `borrar_vencidos` borra además las trazas de más
de 30 días y devuelve cuántas.

Revision ID: 0077
Revises: 0075
"""
from alembic import op

revision = "0077"
down_revision = "0075"  # la última que haya en main al fusionar
branch_labels = None
depends_on = None

BORRAR_ANTES = """
    RETURNS TABLE (llamadas bigint, tareas bigint, importaciones bigint) AS $$
    WITH l AS (DELETE FROM llm_llamadas WHERE creada_en < p_ahora - interval '12 months' RETURNING 1),
         t AS (DELETE FROM tareas WHERE estado IN ('hecha', 'error')
               AND creada_en < p_ahora - interval '90 days' RETURNING 1),
         i AS (DELETE FROM importaciones WHERE estado IN ('leida', 'error')
               AND creada_en < p_ahora - interval '90 days' RETURNING 1)
    SELECT (SELECT count(*) FROM l), (SELECT count(*) FROM t), (SELECT count(*) FROM i) $$"""

BORRAR_AHORA = """
    RETURNS TABLE (llamadas bigint, tareas bigint, importaciones bigint, trazas bigint) AS $$
    WITH z AS (DELETE FROM trazas WHERE creada_en < p_ahora - interval '30 days' RETURNING 1),
         l AS (DELETE FROM llm_llamadas WHERE creada_en < p_ahora - interval '12 months' RETURNING 1),
         t AS (DELETE FROM tareas WHERE estado IN ('hecha', 'error')
               AND creada_en < p_ahora - interval '90 days' RETURNING 1),
         i AS (DELETE FROM importaciones WHERE estado IN ('leida', 'error')
               AND creada_en < p_ahora - interval '90 days' RETURNING 1)
    SELECT (SELECT count(*) FROM l), (SELECT count(*) FROM t), (SELECT count(*) FROM i),
           (SELECT count(*) FROM z) $$"""


def _borrar_vencidos(cuerpo: str) -> None:
    op.execute("DROP FUNCTION borrar_vencidos(timestamptz)")
    op.execute(f"CREATE FUNCTION borrar_vencidos(p_ahora timestamptz) {cuerpo} LANGUAGE sql VOLATILE "
               "SECURITY DEFINER SET search_path = public")
    op.execute("REVOKE ALL ON FUNCTION borrar_vencidos(timestamptz) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION borrar_vencidos(timestamptz) TO horma_app")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE trazas (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        candidatura_id integer NOT NULL REFERENCES candidaturas(id) ON DELETE CASCADE,
        llamada_id integer NOT NULL UNIQUE REFERENCES llm_llamadas(id) ON DELETE CASCADE,
        entrada text NOT NULL,
        salida text,
        creada_en timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX trazas_candidatura ON trazas (candidatura_id);
    ALTER TABLE trazas ENABLE ROW LEVEL SECURITY;
    CREATE POLICY propia ON trazas FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    GRANT SELECT, INSERT, DELETE ON trazas TO horma_app;
    GRANT USAGE ON SEQUENCE trazas_id_seq TO horma_app;

    -- Los números de la llamada y su texto, solo de la dueña (RF-17.57): `horma_app` sigue sin `SELECT` en
    -- `llm_llamadas`.
    CREATE FUNCTION traza_de_candidatura(p_candidatura integer) RETURNS TABLE (
        id integer, agente text, modelo text, tokens_entrada integer, tokens_salida integer,
        tokens_pensamiento integer, coste numeric, latencia_ms integer, resultado text, creada_en timestamptz,
        entrada text, salida text)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT l.id, l.agente, l.modelo, l.tokens_entrada, l.tokens_salida, l.tokens_pensamiento, l.coste,
               l.latencia_ms, l.resultado, t.creada_en, t.entrada, t.salida
        FROM trazas t JOIN llm_llamadas l ON l.id = t.llamada_id
        WHERE t.candidatura_id = p_candidatura AND t.usuaria_id = app_usuaria()
        ORDER BY l.id
    $$;
    REVOKE ALL ON FUNCTION traza_de_candidatura(integer) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION traza_de_candidatura(integer) TO horma_app;
    """)
    _borrar_vencidos(BORRAR_AHORA)


def downgrade() -> None:
    _borrar_vencidos(BORRAR_ANTES)
    op.execute("""
    DROP FUNCTION traza_de_candidatura(integer);
    DROP TABLE trazas;
    """)
