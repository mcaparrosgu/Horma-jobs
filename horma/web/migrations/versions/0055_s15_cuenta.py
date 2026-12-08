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


# nombre → tipos de sus argumentos (para REVOKE y GRANT)
TIPOS = {"registrar_entrada": "integer, text", "politica_vista": "integer",
         "ver_politica": "integer, text", "pedir_baja_cuenta": "integer", "recuperar_cuenta": "integer",
         "cuentas_para_borrar": "timestamptz", "borrar_usuaria": "integer",
         "cuenta_cerrada": "integer", "avisar_inactivas": "timestamptz"}

FUNCIONES = (
    # Entrar: anota la entrada, anula el aviso de inactividad y dice si la cuenta está en baja.
    # La primera vez que entra, la política que ve en el botón de Google es la vigente (RF-15.22).
    ("registrar_entrada(p_id integer, p_version text)", "timestamptz",
     "UPDATE usuarias SET ultima_entrada = now(), aviso_inactividad_en = NULL, "
     "politica_version = coalesce(politica_version, p_version), "
     "politica_vista_en = coalesce(politica_vista_en, now()) WHERE id = p_id RETURNING baja_pedida_en"),
    ("politica_vista(p_id integer)", "text", "SELECT politica_version FROM usuarias WHERE id = p_id"),
    ("ver_politica(p_id integer, p_version text)", "void",
     "UPDATE usuarias SET politica_version = p_version, politica_vista_en = now() WHERE id = p_id"),
    # Pedir la baja: la cuenta se cierra y sus tareas pendientes se cancelan (RF-15.10).
    ("pedir_baja_cuenta(p_id integer)", "void",
     "UPDATE tareas SET estado = 'error', motivo_error = 'cuenta cerrada' "
     "WHERE usuaria_id = p_id AND estado = 'pendiente'; "
     "UPDATE usuarias SET baja_pedida_en = coalesce(baja_pedida_en, now()) WHERE id = p_id"),
    # A los 12 meses sin entrar: anota el aviso (sin canal de correo, no se envía nada; al mes se borra).
    ("avisar_inactivas(p_ahora timestamptz)", "integer",
     "WITH a AS (UPDATE usuarias SET aviso_inactividad_en = p_ahora WHERE aviso_inactividad_en IS NULL "
     "AND baja_pedida_en IS NULL AND ultima_entrada < p_ahora - interval '12 months' RETURNING 1) "
     "SELECT count(*)::integer FROM a"),
    ("cuenta_cerrada(p_id integer)", "boolean",
     "SELECT coalesce((SELECT baja_pedida_en IS NOT NULL FROM usuarias WHERE id = p_id), false)"),
    ("recuperar_cuenta(p_id integer)", "void",
     "UPDATE usuarias SET baja_pedida_en = NULL, aviso_inactividad_en = NULL, ultima_entrada = now() "
     "WHERE id = p_id"),
    # Las que ya pasaron su plazo: 30 días de baja, o un mes tras el aviso de inactividad (RF-15.11, 15.16).
    ("cuentas_para_borrar(p_ahora timestamptz)", "SETOF integer",
     "SELECT id FROM usuarias WHERE baja_pedida_en < p_ahora - interval '30 days' "
     "OR aviso_inactividad_en < p_ahora - interval '1 month'"),
    # La fila de la usuaria y la línea sin datos personales (RF-15.11).
    ("borrar_usuaria(p_id integer)", "void",
     "DELETE FROM usuarias WHERE id = p_id; INSERT INTO cuentas_borradas (usuaria_numero) VALUES (p_id)"),
)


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
    # Funciones que ven más allá de una usuaria (como `obtener_o_crear_usuaria`): solo cifras y ids propios.
    for firma, retorno, cuerpo in FUNCIONES:
        op.execute(f"CREATE FUNCTION {firma} RETURNS {retorno} LANGUAGE sql VOLATILE SECURITY DEFINER "
                   f"SET search_path = public AS $$ {cuerpo} $$")
        nombre = firma.split("(")[0]
        op.execute(f"REVOKE ALL ON FUNCTION {nombre}({TIPOS[nombre]}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {nombre}({TIPOS[nombre]}) TO horma_app")


def downgrade() -> None:
    for nombre, tipos in TIPOS.items():
        op.execute(f"DROP FUNCTION IF EXISTS {nombre}({tipos})")
    op.execute("""
    DROP TABLE IF EXISTS cuentas_borradas, consentimientos;
    ALTER TABLE usuarias DROP COLUMN IF EXISTS politica_vista_en, DROP COLUMN IF EXISTS politica_version,
        DROP COLUMN IF EXISTS aviso_inactividad_en, DROP COLUMN IF EXISTS baja_pedida_en,
        DROP COLUMN IF EXISTS ultima_entrada;
    """)
