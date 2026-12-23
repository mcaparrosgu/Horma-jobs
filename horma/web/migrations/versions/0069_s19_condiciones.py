"""Spec 019 (RF-19.22): la versión de las condiciones de uso que vio cada usuario y cuándo.

Como la de la política (0055), pero solo se da por vista al entrar quien crea la cuenta: las que ya existían
las ven antes de seguir.

Revision ID: 0069
Revises: 0068
"""
from alembic import op

revision = "0069"
down_revision = "0068"
branch_labels = None
depends_on = None

TIPOS = {"condiciones_de_cuenta_nueva": "integer, text", "condiciones_vistas": "integer",
         "ver_condiciones": "integer, text"}

FUNCIONES = (
    # Antes de `registrar_entrada`, que rellena `politica_version`: así se sabe si la cuenta es nueva.
    ("condiciones_de_cuenta_nueva(p_id integer, p_version text)", "void",
     "UPDATE usuarias SET condiciones_version = p_version, condiciones_vistas_en = now() "
     "WHERE id = p_id AND politica_version IS NULL"),
    ("condiciones_vistas(p_id integer)", "text", "SELECT condiciones_version FROM usuarias WHERE id = p_id"),
    ("ver_condiciones(p_id integer, p_version text)", "void",
     "UPDATE usuarias SET condiciones_version = p_version, condiciones_vistas_en = now() WHERE id = p_id"),
)


def upgrade() -> None:
    op.execute("""
    ALTER TABLE usuarias
        ADD COLUMN IF NOT EXISTS condiciones_version text,
        ADD COLUMN IF NOT EXISTS condiciones_vistas_en timestamptz;
    """)
    for firma, retorno, cuerpo in FUNCIONES:
        op.execute(f"CREATE FUNCTION {firma} RETURNS {retorno} LANGUAGE sql VOLATILE SECURITY DEFINER "
                   f"SET search_path = public AS $$ {cuerpo} $$")
        nombre = firma.split("(")[0]
        op.execute(f"REVOKE ALL ON FUNCTION {nombre}({TIPOS[nombre]}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION {nombre}({TIPOS[nombre]}) TO horma_app")


def downgrade() -> None:
    for nombre, tipos in TIPOS.items():
        op.execute(f"DROP FUNCTION IF EXISTS {nombre}({tipos})")
    op.execute("ALTER TABLE usuarias DROP COLUMN IF EXISTS condiciones_vistas_en, "
               "DROP COLUMN IF EXISTS condiciones_version")
