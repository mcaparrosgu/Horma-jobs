"""Spec 010 (RF-10.19d y 10.19g, D-356 y D-358): fuera las cuatro tablas de puntos de control, con la copia
del CV y de la carta que guardaban, y los PDF guardados al aprobar (salían sin nombre, contacto ni diseño),
con sus copias en los envíos que no han salido. Se vuelven a componer del mismo texto cuando hacen falta.

No se deshace: `downgrade` recrea las tablas vacías, con sus permisos y la RLS; lo borrado no vuelve.

Revision ID: 0066
Revises: 0064
"""
from alembic import op

revision = "0066"
down_revision = "0064"
branch_labels = None
depends_on = None

TABLAS = "checkpoint_writes, checkpoint_blobs, checkpoints, checkpoint_migrations"
CON_HILO = ("checkpoints", "checkpoint_blobs", "checkpoint_writes")

UPGRADE = f"""
DROP TABLE {TABLAS};
UPDATE envios SET cv_pdf = NULL, carta_pdf = NULL WHERE estado NOT IN ('enviando', 'enviada', 'sin_confirmar');  -- RF-10.19d: los que no han salido
UPDATE candidaturas SET cv_pdf = NULL, carta_pdf = NULL WHERE cv_pdf IS NOT NULL OR carta_pdf IS NOT NULL;
"""

# Las mismas que creó la 0008: este archivo no la importa para que cada migración se lea sola.
RECREAR = """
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


def upgrade() -> None:
    op.execute(UPGRADE)


def downgrade() -> None:
    op.execute(RECREAR)
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {TABLAS} TO horma_app")
    for t in CON_HILO:   # la política de la 0054
        op.execute(f"""
        ALTER TABLE {t} ENABLE ROW LEVEL SECURITY;
        CREATE POLICY por_hilo ON {t} FOR ALL
            USING (thread_id IN (SELECT 'candidatura-' || id FROM candidaturas))
            WITH CHECK (thread_id IN (SELECT 'candidatura-' || id FROM candidaturas));
        """)
