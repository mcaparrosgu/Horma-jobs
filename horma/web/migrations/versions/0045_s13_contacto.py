"""Spec 013 (RF-13.24, D-039): el contacto de la usuaria (correo, teléfono, ciudad y LinkedIn) vive en su fila
de
`usuarias`, aparte del perfil y de las preferencias que leen los agentes. Solo la ve su dueña (RLS «propia»,
ya existente para leer) y solo ella puede cambiarlo.

Los PDF que se leen mal (RF-13.20) crean una alerta `pdf_ilegible`.

Revision ID: 0045
Revises: 0044
"""
from alembic import op

revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
ALTER TABLE usuarias ADD COLUMN contacto jsonb NOT NULL DEFAULT '{}';
CREATE POLICY propia_contacto ON usuarias FOR UPDATE
    USING (id = app_usuaria()) WITH CHECK (id = app_usuaria());
GRANT UPDATE (contacto) ON usuarias TO horma_app;
-- RF-13.20: un PDF que se lee mal avisa a la administradora (solo claves de fallo, sin datos personales).
ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check,
    ADD CONSTRAINT alertas_tipo_check
        CHECK (tipo IN ('gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible'));
""")


def downgrade() -> None:
    op.execute("""
DELETE FROM alertas WHERE tipo = 'pdf_ilegible';
ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check,
    ADD CONSTRAINT alertas_tipo_check
        CHECK (tipo IN ('gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa'));
DROP POLICY propia_contacto ON usuarias;
REVOKE UPDATE (contacto) ON usuarias FROM horma_app;
ALTER TABLE usuarias DROP COLUMN contacto;
""")
