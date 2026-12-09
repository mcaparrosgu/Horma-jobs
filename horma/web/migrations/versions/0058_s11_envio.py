"""Spec 011, parte 2, bloque B (RF-11.2 a 11.5c): la regla de envío y sus ajustes, sin enviar nada.

`envio_usuaria` (una fila), `puestos_envio`, `portales_envio` (sin dueña), `envios` y `datos_envio` (lo mínimo:
las completan los bloques D y C) y el texto exacto de cada consentimiento (RF-11.2d). Las tablas con dueña
entran en el registro de la 015.

Revision ID: 0058
Revises: 0057
"""
from alembic import op

revision = "0058"
down_revision = "0057"
branch_labels = None
depends_on = None

CON_DUENA = ("envio_usuaria", "puestos_envio", "envios", "datos_envio")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE envio_usuaria (
        usuaria_id integer PRIMARY KEY REFERENCES usuarias(id) ON DELETE CASCADE,
        activo boolean NOT NULL DEFAULT false,
        pausado boolean NOT NULL DEFAULT false,
        filtros jsonb,
        compatibilidad_minima integer NOT NULL DEFAULT 75 CHECK (compatibilidad_minima BETWEEN 0 AND 100),
        tope_diario integer NOT NULL DEFAULT 3 CHECK (tope_diario BETWEEN 1 AND 10),
        hora time NOT NULL DEFAULT '08:30',
        dias integer[] NOT NULL DEFAULT '{1,2,3,4,5}',
        huso text NOT NULL DEFAULT 'Europe/Madrid',
        reutilizar text[] NOT NULL DEFAULT '{}',
        permiso_trabajo jsonb NOT NULL DEFAULT '{}',
        guardar_datos boolean NOT NULL DEFAULT false,
        direccion text UNIQUE
    );
    CREATE TABLE puestos_envio (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        puesto text NOT NULL,
        nivel smallint,
        activo boolean NOT NULL DEFAULT false,
        eliminado boolean NOT NULL DEFAULT false,
        UNIQUE (usuaria_id, puesto)
    );
    CREATE TABLE portales_envio (
        portal text PRIMARY KEY,
        admitido boolean NOT NULL DEFAULT false,
        en_pausa boolean NOT NULL DEFAULT false,
        comprobado_en timestamptz,
        fallos_seguidos integer NOT NULL DEFAULT 0,
        ultimo_fallo text
    );
    CREATE TABLE envios (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        candidatura_id integer NOT NULL UNIQUE REFERENCES candidaturas(id) ON DELETE CASCADE,
        origen text NOT NULL CHECK (origen IN ('por_mi', 'regla', 'igual')),
        modo text NOT NULL DEFAULT 'prueba' CHECK (modo IN ('prueba', 'real')),
        estado text NOT NULL DEFAULT 'preparando' CHECK (estado IN ('preparando', 'pendiente_de_ti',
            'en_tanda', 'enviando', 'enviada', 'sin_confirmar', 'fallida', 'cancelada', 'enviala_tu')),
        creado_en timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX envios_usuaria ON envios (usuaria_id);
    CREATE TABLE datos_envio (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        tipo text NOT NULL CHECK (tipo IN ('nacionalidad', 'fecha_nacimiento', 'tipo_permiso')),
        valor bytea NOT NULL,
        envio_id integer REFERENCES envios(id) ON DELETE CASCADE,
        creado_en timestamptz NOT NULL DEFAULT now()
    );
    CREATE INDEX datos_envio_usuaria ON datos_envio (usuaria_id);
    ALTER TABLE consentimientos ADD COLUMN texto text;
    GRANT SELECT ON portales_envio TO horma_app;
    """)
    for tabla in CON_DUENA:
        op.execute(f"""
        ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY;
        CREATE POLICY propia ON {tabla} FOR ALL
            USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
        GRANT SELECT, INSERT, UPDATE, DELETE ON {tabla} TO horma_app;
        """)
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app")


def downgrade() -> None:
    op.execute("""
    ALTER TABLE consentimientos DROP COLUMN texto;
    DROP TABLE datos_envio, envios, puestos_envio, envio_usuaria, portales_envio;
    """)
