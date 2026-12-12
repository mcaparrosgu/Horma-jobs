"""Spec 011, parte 2, bloque G (RF-11.18 a 11.19d y 11.20c): la dirección de Horma y su buzón.

`direcciones_horma` (sale de `envio_usuaria`: se podrá crear sin activar el envío), `correos_entrantes` (solo
lo que casa con un envío), `correos_vistos` (para no copiar ni procesar dos veces; sin contenido), el evento
de candidatura con origen `correo` y los avisos del buzón.

Revision ID: 0065
Revises: 0062
"""
from alembic import op
from sqlalchemy import text

revision = "0065"
down_revision = "0062"
branch_labels = None
depends_on = None

CON_DUENA = ("direcciones_horma", "correos_entrantes", "correos_vistos")
ALERTAS = "'envio_buzon', 'envio_limite', 'envio_rebote'"


def _alertas(tipos: str) -> None:
    """Añade tipos a la restricción que haya: otras migraciones también la amplían."""
    definicion = op.get_bind().execute(text(
        "select pg_get_constraintdef(oid) from pg_constraint where conname = 'alertas_tipo_check'"
    )).scalar_one()
    op.execute(f"ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, ADD CONSTRAINT alertas_tipo_check "
               f"CHECK (({definicion.removeprefix('CHECK ')}) OR tipo IN ({tipos}))")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE direcciones_horma (
        usuaria_id integer PRIMARY KEY REFERENCES usuarias(id) ON DELETE CASCADE,
        parte_local text NOT NULL UNIQUE,
        creada_en timestamptz NOT NULL DEFAULT now()
    );
    INSERT INTO direcciones_horma (usuaria_id, parte_local)
        SELECT usuaria_id, direccion FROM envio_usuaria WHERE direccion IS NOT NULL;
    ALTER TABLE envio_usuaria DROP COLUMN direccion;

    CREATE TABLE correos_entrantes (
        id serial PRIMARY KEY,
        usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
        envio_id integer NOT NULL REFERENCES envios(id) ON DELETE CASCADE,
        remitente text NOT NULL,
        asunto text,
        cuerpo text,
        etiqueta text,
        recibido_en timestamptz NOT NULL DEFAULT now(),
        deshecho_en timestamptz
    );
    CREATE INDEX correos_entrantes_usuaria ON correos_entrantes (usuaria_id, envio_id);

    CREATE TABLE correos_vistos (
        clave text PRIMARY KEY,
        usuaria_id integer REFERENCES usuarias(id) ON DELETE CASCADE,
        visto_en timestamptz NOT NULL DEFAULT now(),
        hecho_en timestamptz,
        copiado_en timestamptz
    );
    CREATE INDEX correos_vistos_usuaria ON correos_vistos (usuaria_id, copiado_en);

    ALTER TABLE candidatura_eventos DROP CONSTRAINT candidatura_eventos_origen_check,
        ADD CONSTRAINT candidatura_eventos_origen_check CHECK (origen IN ('usuaria', 'correo'));

    -- El correo llega sin sesión: solo se averigua de quién es la dirección y si pidió la baja.
    CREATE FUNCTION usuaria_de_direccion(p_parte text)
    RETURNS TABLE (usuaria_id integer, de_baja boolean)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT d.usuaria_id, u.baja_pedida_en IS NOT NULL FROM direcciones_horma d
        JOIN usuarias u ON u.id = d.usuaria_id WHERE d.parte_local = lower(p_parte)
    $$;
    -- Para el aviso de buzón callado: cuándo llegó el último y si alguien espera alguno.
    CREATE FUNCTION buzon_estado() RETURNS TABLE (ultimo timestamptz, esperando_desde timestamptz)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT (SELECT max(visto_en) FROM correos_vistos),
               (SELECT min(creada_en) FROM direcciones_horma)
    $$;
    -- La limpieza de los 30 días (RF-11.19d) es de todas y no lee nada.
    CREATE FUNCTION limpiar_correos(p_ahora timestamptz) RETURNS integer
    LANGUAGE sql SECURITY DEFINER SET search_path = public AS $$
        DELETE FROM correos_vistos WHERE visto_en < p_ahora - interval '40 days';
        WITH x AS (UPDATE correos_entrantes SET asunto = NULL, cuerpo = NULL
                   WHERE recibido_en < p_ahora - interval '30 days'
                     AND (asunto IS NOT NULL OR cuerpo IS NOT NULL) RETURNING 1)
        SELECT count(*)::integer FROM x
    $$;
    REVOKE ALL ON FUNCTION usuaria_de_direccion(text), buzon_estado(), limpiar_correos(timestamptz)
        FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION usuaria_de_direccion(text), buzon_estado(), limpiar_correos(timestamptz)
        TO horma_app;
    """)
    for tabla in CON_DUENA:
        op.execute(f"""
        ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY;
        CREATE POLICY propia ON {tabla} FOR ALL
            USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
        GRANT SELECT, INSERT, UPDATE, DELETE ON {tabla} TO horma_app;
        """)
    # La marca de «correo ya tratado» no es de nadie: la escribe y la lee el sistema.
    op.execute("CREATE POLICY del_objeto ON correos_vistos FOR ALL "
               "USING (usuaria_id IS NULL AND current_setting('app.sistema', true) = 'on') "
               "WITH CHECK (usuaria_id IS NULL AND current_setting('app.sistema', true) = 'on')")
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app")
    _alertas(ALERTAS)


def downgrade() -> None:
    op.execute("""
    DROP FUNCTION usuaria_de_direccion(text);
    DROP FUNCTION buzon_estado();
    DROP FUNCTION limpiar_correos(timestamptz);
    ALTER TABLE envio_usuaria ADD COLUMN direccion text UNIQUE;
    INSERT INTO envio_usuaria (usuaria_id) SELECT usuaria_id FROM direcciones_horma ON CONFLICT DO NOTHING;
    UPDATE envio_usuaria e SET direccion = d.parte_local FROM direcciones_horma d
        WHERE d.usuaria_id = e.usuaria_id;
    DELETE FROM candidatura_eventos WHERE origen = 'correo';
    ALTER TABLE candidatura_eventos DROP CONSTRAINT candidatura_eventos_origen_check,
        ADD CONSTRAINT candidatura_eventos_origen_check CHECK (origen = 'usuaria');
    DELETE FROM alertas WHERE tipo IN ('envio_buzon', 'envio_limite', 'envio_rebote');
    DROP TABLE correos_vistos, correos_entrantes, direcciones_horma;
    """)
