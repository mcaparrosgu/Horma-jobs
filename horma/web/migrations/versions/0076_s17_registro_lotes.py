"""Spec 017 (T21, RF-17.48): el registro del bloque X, antes de medir.

`llm_llamadas.tokens_pensamiento` (de los de salida) y `llm_llamadas.ofertas` (las de una tanda del
`matcher`), nulas en lo anterior y en los agentes que no las dan; `tareas.primeras_notas_en`, cuándo se
vieron las primeras notas de una tarea de puntuar. Solo números y fechas: nada de la usuaria (RT-06).
Los permisos de las dos tablas ya cubren las columnas nuevas.

Revision ID: 0076
Revises: 0071
"""
from alembic import op

revision = "0076"
down_revision = "0071"  # la última que haya en main al fusionar
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    ALTER TABLE llm_llamadas ADD COLUMN tokens_pensamiento integer, ADD COLUMN ofertas smallint;
    ALTER TABLE tareas ADD COLUMN primeras_notas_en timestamptz;
    """)


def downgrade() -> None:
    op.execute("""
    ALTER TABLE tareas DROP COLUMN primeras_notas_en;
    ALTER TABLE llm_llamadas DROP COLUMN ofertas, DROP COLUMN tokens_pensamiento;
    """)
