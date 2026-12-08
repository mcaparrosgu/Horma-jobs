"""Spec 015 (RF-15.23 y RF-15.24): RLS en los puntos de control de LangGraph y `llm_llamadas` solo de
inserción para la app, con los agregados por funciones que devuelven solo cifras.

Revision ID: 0054
Revises: 0053
"""
from alembic import op

revision = "0054"
down_revision = "0053"
branch_labels = None
depends_on = None

HILOS = "checkpoints, checkpoint_blobs, checkpoint_writes"
CIFRAS = ("count(*) AS llamadas, coalesce(sum(coste), 0) AS coste, "
          "coalesce(sum(tokens_entrada), 0) AS tokens_entrada, "
          "coalesce(sum(tokens_salida), 0) AS tokens_salida, "
          "coalesce(round(avg(latencia_ms)), 0) AS latencia_media_ms, "
          "coalesce(avg((resultado <> 'ok')::int), 0) AS tasa_errores")
COLUMNAS = ("llamadas bigint, coste numeric, tokens_entrada bigint, tokens_salida bigint, "
            "latencia_media_ms numeric, tasa_errores numeric")
DIA = "(creada_en AT TIME ZONE 'Europe/Madrid')::date"
VENTANA = "creada_en >= now() - make_interval(days => p_dias)"
FUNCIONES = {
    "costes_por_dia(p_dias integer)": f"""
        RETURNS TABLE (dia date, {COLUMNAS}) AS $$
        SELECT {DIA}, {CIFRAS} FROM llm_llamadas WHERE {VENTANA} GROUP BY 1 ORDER BY 1 DESC $$""",
    "costes_por_agente(p_dias integer)": f"""
        RETURNS TABLE (agente text, {COLUMNAS}) AS $$
        SELECT agente, {CIFRAS} FROM llm_llamadas WHERE {VENTANA} GROUP BY 1 ORDER BY coste DESC $$""",
    "costes_por_modelo(p_dias integer)": f"""
        RETURNS TABLE (modelo text, {COLUMNAS}) AS $$
        SELECT modelo, {CIFRAS} FROM llm_llamadas WHERE {VENTANA} GROUP BY 1 ORDER BY coste DESC $$""",
    "gasto_del_dia(p_dia date)": f"""
        RETURNS numeric AS $$
        SELECT coalesce(sum(coste), 0) FROM llm_llamadas WHERE {DIA} = p_dia $$""",
    "errores_de_la_hora(p_hasta timestamptz)": """
        RETURNS TABLE (llamadas bigint, tasa_errores numeric) AS $$
        SELECT count(*), coalesce(avg((resultado <> 'ok')::int), 0) FROM llm_llamadas
        WHERE creada_en >= p_hasta - interval '1 hour' AND creada_en <= p_hasta $$""",
    "borrar_vencidos(p_ahora timestamptz)": """
        RETURNS TABLE (llamadas bigint, tareas bigint, importaciones bigint) AS $$
        WITH l AS (DELETE FROM llm_llamadas WHERE creada_en < p_ahora - interval '12 months' RETURNING 1),
             t AS (DELETE FROM tareas WHERE estado IN ('hecha', 'error')
                   AND creada_en < p_ahora - interval '90 days' RETURNING 1),
             i AS (DELETE FROM importaciones WHERE estado IN ('leida', 'error')
                   AND creada_en < p_ahora - interval '90 days' RETURNING 1)
        SELECT (SELECT count(*) FROM l), (SELECT count(*) FROM t), (SELECT count(*) FROM i) $$""",
    "gasto_del_analizador_hoy()": f"""
        RETURNS numeric AS $$
        SELECT coalesce(sum(coste), 0) FROM llm_llamadas WHERE tarea_id IS NULL
        AND agente = 'analizador-oferta' AND {DIA} = (now() AT TIME ZONE 'Europe/Madrid')::date $$""",
}


def upgrade() -> None:
    for t in HILOS.split(", "):
        op.execute(f"""
        ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;
        CREATE POLICY por_hilo ON {t} FOR ALL
            USING (thread_id IN (SELECT 'candidatura-' || id FROM candidaturas))
            WITH CHECK (thread_id IN (SELECT 'candidatura-' || id FROM candidaturas));
        """)
    op.execute("REVOKE SELECT ON llm_llamadas FROM horma_app")
    for firma, cuerpo in FUNCIONES.items():
        volatilidad = "VOLATILE" if firma.startswith("borrar_") else "STABLE"   # borrar escribe
        op.execute(f"CREATE FUNCTION {firma} {cuerpo} LANGUAGE sql {volatilidad} SECURITY DEFINER "
                   "SET search_path = public")
        op.execute(f"REVOKE ALL ON FUNCTION {firma} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {firma} TO horma_app")


def downgrade() -> None:
    for firma in FUNCIONES:
        op.execute(f"DROP FUNCTION IF EXISTS {firma}")
    op.execute("GRANT SELECT ON llm_llamadas TO horma_app")
    for t in HILOS.split(", "):
        op.execute(f"DROP POLICY por_hilo ON {t}; ALTER TABLE {t} DISABLE ROW LEVEL SECURITY")
