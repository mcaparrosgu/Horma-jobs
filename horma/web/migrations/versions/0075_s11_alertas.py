"""Spec 011, bloque I: las ofertas de las alertas de empleo (RF-11.36b, 11.36d) llevan su portal y no se
repiten por usuaria; y los dos avisos de RF-11.36h.

Revision ID: 0075
Revises: 0070
"""
from alembic import op

revision = "0075"
down_revision = "0070"  # al fusionar, la última que haya en main
branch_labels = None
depends_on = None

# La lista de la 0070. Si al fusionar `main` la amplió otra migración (la 0080), se conservan sus valores.
ALERTAS = ("'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible', 'envio_pausa', "
           "'envio_tanda', 'envio_buzon', 'envio_limite', 'envio_rebote', 'tope_usuarias', 'envio_avisame', "
           "'cobro_importe', 'cobro_devolucion', 'cobro_disputa', 'cobro_pdf'")
DE_ALERTAS = "'alerta_sin_ofertas', 'alerta_tope'"
# La purga de la 0035 (RF-14.19): la del catálogo, cerrada hace 30 días o excluida.
DEL_CATALOGO = ("usuaria_id IS NULL AND (cerrada_en < now() - interval '30 days' "
                "OR motivo_cierre = 'excluida')")


def _tipos_de_alerta(tipos: str) -> None:
    op.execute("ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, "
               f"ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({tipos}))")


def upgrade() -> None:
    op.execute("ALTER TABLE ofertas ADD COLUMN alerta_portal text "
               "CHECK (alerta_portal IN ('indeed', 'infojobs', 'linkedin'))")
    op.execute("CREATE UNIQUE INDEX ofertas_alerta_uq ON ofertas (usuaria_id, alerta_portal, id_externo) "
               "WHERE alerta_portal IS NOT NULL")
    op.execute("CREATE INDEX ofertas_catalogo_externo_idx ON ofertas (id_externo) "
               "WHERE usuaria_id IS NULL AND id_externo IS NOT NULL")   # el cruce con las alertas
    # La purga (RF-11.36e) borra también las suyas de alertas, ya cerradas y sin candidatura.
    op.execute(f"ALTER POLICY caducada ON ofertas USING (app_sistema() AND (({DEL_CATALOGO}) "
               "OR (alerta_portal IS NOT NULL AND cerrada_en < now() - interval '30 days')))")
    _tipos_de_alerta(f"{ALERTAS}, {DE_ALERTAS}")


def downgrade() -> None:
    op.execute(f"DELETE FROM alertas WHERE tipo IN ({DE_ALERTAS})")
    _tipos_de_alerta(ALERTAS)
    op.execute(f"ALTER POLICY caducada ON ofertas USING (app_sistema() AND {DEL_CATALOGO})")
    op.execute("DROP INDEX ofertas_catalogo_externo_idx")
    op.execute("DROP INDEX ofertas_alerta_uq")
    op.execute("ALTER TABLE ofertas DROP COLUMN alerta_portal")
