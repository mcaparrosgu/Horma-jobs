"""Spec 016 (RF-16.13 a 16.28): la entrevista por texto.

`entrevistas` (las preguntas que se le hicieron), `respuestas` (compartida con el envío de la 011), el ajuste
`ajustes_perfil.entrevista_dificiles` (apagado de fábrica) y `candidaturas.preparada_en`. Las dos tablas, con
RLS y con `DELETE` para la app («Borrar mi cuenta»); entran en el registro de tablas con dueña de la 015.

Revision ID: 0056
Revises: 0055
"""
from alembic import op

revision = "0056"
down_revision = "0055"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE entrevistas (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        tipo text NOT NULL CHECK (tipo IN ('inicial', 'seguimiento')),
        catalogo_version integer NOT NULL,
        preguntas jsonb NOT NULL DEFAULT '[]',
        creada_en timestamptz NOT NULL DEFAULT now(),
        terminada_en timestamptz
    );
    CREATE INDEX entrevistas_usuaria ON entrevistas (usuaria_id);

    CREATE TABLE respuestas (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        origen text NOT NULL CHECK (origen IN ('entrevista', 'contado', 'formulario')),
        clave text,
        entrevista_id integer REFERENCES entrevistas(id) ON DELETE SET NULL,
        catalogo integer,
        pregunta text NOT NULL,
        pregunta_normalizada text NOT NULL,
        respuesta text NOT NULL DEFAULT '',
        prefiere_no boolean NOT NULL DEFAULT false,
        confirmada_en timestamptz,
        creada_en timestamptz NOT NULL DEFAULT now(),
        actualizada_en timestamptz NOT NULL DEFAULT now()
    );
    CREATE UNIQUE INDEX respuestas_clave ON respuestas (usuaria_id, clave) WHERE clave IS NOT NULL;
    CREATE INDEX respuestas_pregunta ON respuestas (usuaria_id, pregunta_normalizada);

    ALTER TABLE entrevistas ENABLE ROW LEVEL SECURITY;
    ALTER TABLE respuestas ENABLE ROW LEVEL SECURITY;
    CREATE POLICY propia ON entrevistas FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    CREATE POLICY propia ON respuestas FOR ALL
        USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
    GRANT SELECT, INSERT, UPDATE, DELETE ON entrevistas, respuestas TO horma_app;
    GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app;

    ALTER TABLE ajustes_perfil ADD COLUMN entrevista_dificiles boolean NOT NULL DEFAULT false;
    -- Cuándo se preparó el borrador: si hay respuestas más nuevas, se ofrece «Volver a preparar» (RF-16.26).
    ALTER TABLE candidaturas ADD COLUMN preparada_en timestamptz;
    """)


def downgrade() -> None:
    op.execute("""
    ALTER TABLE candidaturas DROP COLUMN preparada_en;
    ALTER TABLE ajustes_perfil DROP COLUMN entrevista_dificiles;
    DROP TABLE respuestas;
    DROP TABLE entrevistas;
    """)
