"""Fase 4, bloque B: PDF guardados al aprobar, señales de entrada en las llamadas, alertas de coste y las
cuatro tablas de puntos de control del motor de flujos de entonces. Reversible: `downgrade` quita todo.

Las tablas de puntos de control se crean con SQL fijo, el esquema final de la librería que las usaba: así una
base nueva no la necesita y acaba igual que una antigua. La migración 0066 las borra (spec 010, RF-10.19g).

Revision ID: 0008
Revises: 0007
"""
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TABLAS_CHECKPOINT = "checkpoints, checkpoint_blobs, checkpoint_writes, checkpoint_migrations"

UPGRADE = """
ALTER TABLE candidaturas
    ADD COLUMN cv_pdf bytea,
    ADD COLUMN carta_pdf bytea,
    ADD COLUMN entregada_en timestamptz;

ALTER TABLE llm_llamadas ADD COLUMN senales_entrada text[] NOT NULL DEFAULT '{}';

CREATE TABLE alertas (
    id serial PRIMARY KEY,
    tipo text NOT NULL CHECK (tipo IN ('gasto_dia', 'tasa_errores')),
    valor numeric NOT NULL,
    umbral numeric NOT NULL,
    creada_en timestamptz NOT NULL DEFAULT now(),
    correo_enviado boolean NOT NULL DEFAULT false
);
CREATE INDEX alertas_tipo_dia_idx ON alertas (tipo, creada_en DESC);
ALTER TABLE alertas ENABLE ROW LEVEL SECURITY;
CREATE POLICY sistema ON alertas FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
GRANT SELECT, INSERT, UPDATE ON alertas TO horma_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app;
"""

TABLAS_DE_PUNTOS_DE_CONTROL = """
CREATE TABLE checkpoint_migrations (v INTEGER PRIMARY KEY);
CREATE TABLE checkpoints (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    parent_checkpoint_id TEXT,
    type TEXT,
    checkpoint JSONB NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
);
CREATE TABLE checkpoint_blobs (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    channel TEXT NOT NULL,
    version TEXT NOT NULL,
    type TEXT NOT NULL,
    blob BYTEA,
    PRIMARY KEY (thread_id, checkpoint_ns, channel, version)
);
CREATE TABLE checkpoint_writes (
    thread_id TEXT NOT NULL,
    checkpoint_ns TEXT NOT NULL DEFAULT '',
    checkpoint_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    idx INTEGER NOT NULL,
    channel TEXT NOT NULL,
    type TEXT,
    blob BYTEA NOT NULL,
    task_path TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
);
CREATE INDEX checkpoints_thread_id_idx ON checkpoints (thread_id);
CREATE INDEX checkpoint_blobs_thread_id_idx ON checkpoint_blobs (thread_id);
CREATE INDEX checkpoint_writes_thread_id_idx ON checkpoint_writes (thread_id);
INSERT INTO checkpoint_migrations (v) SELECT generate_series(0, 9);
"""

PERMISOS_CHECKPOINT = f"GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLAS_CHECKPOINT} TO horma_app;"

DOWNGRADE = f"""
DROP TABLE IF EXISTS {TABLAS_CHECKPOINT};
DROP TABLE IF EXISTS alertas;
ALTER TABLE llm_llamadas DROP COLUMN senales_entrada;
ALTER TABLE candidaturas DROP COLUMN cv_pdf, DROP COLUMN carta_pdf, DROP COLUMN entregada_en;
"""


def upgrade() -> None:
    op.execute(UPGRADE)
    op.execute(TABLAS_DE_PUNTOS_DE_CONTROL)
    op.execute(PERMISOS_CHECKPOINT)


def downgrade() -> None:
    op.execute(DOWNGRADE)
