"""Spec 015 (RF-15.3, RF-15.5): el nombre sale del perfil y pasa al contacto, que no ve el modelo. Se copia al
contacto si está vacío, se quita de todas las versiones del perfil y del encabezado del CV maestro guardado.
Los CV guardan las líneas con datos delicados que se quitaron al subirlos.

Revision ID: 0051
Revises: 0050
"""
from alembic import op

revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE cv_archivos ADD COLUMN lineas_quitadas jsonb NOT NULL DEFAULT '[]'")
    op.execute("""
        UPDATE usuarias u
           SET contacto = u.contacto || jsonb_build_object('nombre', n.nombre)
          FROM (SELECT DISTINCT ON (usuaria_id) usuaria_id, btrim(datos->>'nombre') AS nombre
                  FROM perfiles
                 WHERE btrim(coalesce(datos->>'nombre', '')) <> ''
                 ORDER BY usuaria_id, version DESC) n
         WHERE n.usuaria_id = u.id AND coalesce(btrim(u.contacto->>'nombre'), '') = ''
    """)
    op.execute("UPDATE perfiles SET datos = datos - 'nombre' WHERE datos ? 'nombre'")
    op.execute(r"""
        UPDATE perfiles SET cv_maestro = regexp_replace(cv_maestro, '^# [^\n]*\n+', '')
         WHERE cv_maestro ~ '^# [^\n]'
    """)


def downgrade() -> None:
    # el nombre queda en el contacto: no se devuelve a un perfil que ya no lo admite
    op.execute("ALTER TABLE cv_archivos DROP COLUMN lineas_quitadas")
