"""Spec 015 (RF-15.9 a 15.22): cuenta, consentimientos y política.

`usuarias` gana la fecha de la última entrada, la de la baja pedida, la del aviso de inactividad y la versión
de la política vista; `consentimientos` (con RLS) y `cuentas_borradas` (sin datos personales, solo inserción).
La app puede borrar de las tablas con dueña (la RLS limita a sus filas) para «borrar mi cuenta».

Revision ID: 0055
Revises: 0054
"""
from alembic import op

revision = "0055"
down_revision = "0054"
branch_labels = None
depends_on = None

# Las tablas con dueña, hojas primero (el mismo orden que `web/privacidad/registro.py`).
DUENAS = ("candidatura_eventos, cv_base_versiones, descartes, matches, importaciones, ideas_logros, estilo, "
          "origen, avisos_vistos, ajustes_perfil, preferencias, cv_archivos, consentimientos, tareas, "
          "candidaturas, cv_base, perfiles, ofertas")


def upgrade() -> None:
    op.execute("""
    ALTER TABLE usuarias
        ADD COLUMN IF NOT EXISTS ultima_entrada timestamptz NOT NULL DEFAULT now(),
        ADD COLUMN IF NOT EXISTS baja_pedida_en timestamptz,
        ADD COLUMN IF NOT EXISTS aviso_inactividad_en timestamptz,
        ADD COLUMN IF NOT EXISTS politica_version text,
        ADD COLUMN IF NOT EXISTS politica_vista_en timestamptz;

    CREATE TABLE consentimientos (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id),
        tipo text NOT NULL,
        version text NOT NULL,
        dado_en timestamptz NOT NULL DEFAULT now(),
        retirado_en timestamptz
    );
    ALTER TABLE consentimientos ENABLE ROW LEVEL SECURITY;
    CREATE POLICY propia ON consentimientos FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    GRANT SELECT, INSERT, UPDATE, DELETE ON consentimientos TO horma_app;
    GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app;

    CREATE TABLE cuentas_borradas (
        id serial PRIMARY KEY,
        usuaria_numero integer NOT NULL,
        borrada_en timestamptz NOT NULL DEFAULT now()
    );
    GRANT INSERT ON cuentas_borradas TO horma_app;
    """)
    op.execute(f"GRANT DELETE ON {DUENAS} TO horma_app")


def downgrade() -> None:
    op.execute("""
    DROP TABLE IF EXISTS cuentas_borradas, consentimientos;
    ALTER TABLE usuarias DROP COLUMN IF EXISTS politica_vista_en, DROP COLUMN IF EXISTS politica_version,
        DROP COLUMN IF EXISTS aviso_inactividad_en, DROP COLUMN IF EXISTS baja_pedida_en,
        DROP COLUMN IF EXISTS ultima_entrada;
    """)
