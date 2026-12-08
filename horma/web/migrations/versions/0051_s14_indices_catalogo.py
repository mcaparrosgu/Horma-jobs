"""Spec 014 (5b): índices de `tareas`, `llm_llamadas` y `ofertas` para el catálogo grande (cientos de miles).

Revision ID: 0051
Revises: 0050
"""
from alembic import op

revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None

INDICES = {
    "tareas_tipo_entidad_idx": "tareas (tipo, entidad_id)",  # los «not exists» de procesar_oferta y perfilar
    "tareas_cola_idx": "tareas (id) WHERE estado IN ('pendiente', 'en_curso')",  # la cola del worker
    "llm_llamadas_creada_idx": "llm_llamadas (creada_en)",  # el gasto del día y el panel de coste
    "llm_llamadas_tarea_idx": "llm_llamadas (tarea_id) WHERE tarea_id IS NOT NULL",
    "ofertas_vista_fuente_idx": "ofertas (fuente_id, vista_ultima) WHERE cerrada_en IS NULL",  # vigía
    "ofertas_en_lote_idx": "ofertas (id) WHERE analisis = 'en_lote'",  # la espera del script de ingesta
}


def upgrade() -> None:
    for nombre, definicion in INDICES.items():
        op.execute(f"CREATE INDEX IF NOT EXISTS {nombre} ON {definicion}")


def downgrade() -> None:
    for nombre in INDICES:
        op.execute(f"DROP INDEX IF EXISTS {nombre}")
