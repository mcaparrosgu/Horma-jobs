"""Spec 017 (T22, RF-17.45): los lotes de Anthropic que hay que cancelar o borrar. Una fila por lote, solo
para la sesión del sistema: no cuelga de ninguna cuenta ni lleva datos de nadie. Sirve también para T23, que
suma el estado `en_lote` de las tareas y su columna `lote` (el id del lote, las ofertas de cada petición y lo
estimado; solo ids y números).

Revision ID: 0080
Revises: 0070
"""
from alembic import op

revision = "0080"
down_revision = "0070"  # la última que haya en main al fusionar
branch_labels = None
depends_on = None

# La lista de la 0070 (que ya suma la de la 0072); aquí, además, el aviso de un lote que no se pudo borrar.
ALERTAS = ("'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible', 'envio_pausa', "
           "'envio_tanda', 'envio_buzon', 'envio_limite', 'envio_rebote', 'tope_usuarias', 'envio_avisame', "
           "'cobro_importe', 'cobro_devolucion', 'cobro_disputa', 'cobro_pdf'")
NUEVA = "'ingesta_lote_sin_borrar'"


def _tipos_de_alerta(tipos: str) -> None:
    op.execute("ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, "
               f"ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({tipos}))")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE lotes_por_borrar (
        lote_id text PRIMARY KEY,
        cancelar boolean NOT NULL DEFAULT false,
        creado_en timestamptz NOT NULL DEFAULT now()
    );
    ALTER TABLE lotes_por_borrar ENABLE ROW LEVEL SECURITY;
    CREATE POLICY sistema ON lotes_por_borrar FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
    GRANT SELECT, INSERT, UPDATE, DELETE ON lotes_por_borrar TO horma_app;
    """)
    _tipos_de_alerta(f"{ALERTAS}, {NUEVA}")
    op.execute("""
    ALTER TABLE tareas ADD COLUMN lote jsonb;
    ALTER TABLE tareas DROP CONSTRAINT tareas_estado_check,
        ADD CONSTRAINT tareas_estado_check
        CHECK (estado IN ('pendiente', 'en_curso', 'en_lote', 'hecha', 'error'));
    """)


def downgrade() -> None:
    op.execute("""
    UPDATE tareas SET estado = 'error', motivo_error = 'lote retirado' WHERE estado = 'en_lote';
    ALTER TABLE tareas DROP CONSTRAINT tareas_estado_check,
        ADD CONSTRAINT tareas_estado_check CHECK (estado IN ('pendiente', 'en_curso', 'hecha', 'error'));
    ALTER TABLE tareas DROP COLUMN lote;
    """)
    op.execute(f"DELETE FROM alertas WHERE tipo = {NUEVA}")
    _tipos_de_alerta(ALERTAS)
    op.execute("DROP TABLE lotes_por_borrar")
