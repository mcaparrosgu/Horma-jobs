"""Spec 013 (RF-13.4b, D-055): las «Ideas para medirlo» de cada experiencia, guardadas con la huella de su
cargo y su descripción para no volver a pedirlas mientras no cambien.

Revision ID: 0047
Revises: 0046
"""
from alembic import op

revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE ideas_logros (
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        huella text NOT NULL,
        preguntas jsonb NOT NULL,
        creada_en timestamptz NOT NULL DEFAULT now(),
        PRIMARY KEY (usuaria_id, huella)
    );
    ALTER TABLE ideas_logros ENABLE ROW LEVEL SECURITY;
    CREATE POLICY propia ON ideas_logros FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    GRANT SELECT, INSERT, DELETE ON ideas_logros TO horma_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ideas_logros")
