"""Spec 010 (RF-10.21 a 10.21c, D-354): la cola coge antes lo que la usuaria espera mirando.

`reclamar_tarea()` ordena por grupos: primero las tareas con dueña, luego «Cómo escribes» (`analizar_estilo`)
y al final las del sistema (ofertas del catálogo y fuentes). «Cómo escribes» conserva su turno entre las de
su dueña si esa dueña tiene una candidatura pendiente (el CV y la carta salen con su guía de estilo). En cada
grupo, por orden de llegada. Lo demás no cambia: cerrojo, una en curso por dueña, latido y reintentos
(RF-18.1 a 18.4).

Revision ID: 0067
Revises: 0066
"""
from alembic import op

revision = "0067"
down_revision = "0066"
branch_labels = None
depends_on = None

CERROJO = 1800018

ORDEN_NUEVO = """
    ORDER BY CASE
        WHEN duena_de_tarea(t.usuaria_id, t.tipo, t.entidad_id) IS NULL THEN 2
        WHEN t.tipo = 'analizar_estilo' AND NOT EXISTS (
            SELECT 1 FROM tareas c WHERE c.estado = 'pendiente' AND c.tipo = 'candidatura'
                AND c.usuaria_id = t.usuaria_id) THEN 1
        ELSE 0 END, t.id"""
ORDEN_ANTIGUO = "\n    ORDER BY t.id"


def _funcion(orden: str) -> str:
    return f"""
CREATE OR REPLACE FUNCTION reclamar_tarea() RETURNS SETOF tareas
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE v_id integer;
BEGIN
    PERFORM pg_advisory_xact_lock({CERROJO});
    UPDATE tareas SET estado = CASE WHEN intentos >= tope_reintentos THEN 'error' ELSE 'pendiente' END,
        motivo_error = CASE WHEN intentos >= tope_reintentos THEN 'El worker dejó de dar señales' END
    WHERE estado = 'en_curso' AND actualizada_en < now() - interval '5 minutes';
    SELECT t.id INTO v_id FROM tareas t
    WHERE t.estado = 'pendiente'
      AND (duena_de_tarea(t.usuaria_id, t.tipo, t.entidad_id) IS NULL
           OR NOT EXISTS (SELECT 1 FROM tareas e WHERE e.estado = 'en_curso'
               AND duena_de_tarea(e.usuaria_id, e.tipo, e.entidad_id)
                   = duena_de_tarea(t.usuaria_id, t.tipo, t.entidad_id))){orden}
    FOR UPDATE SKIP LOCKED LIMIT 1;
    IF v_id IS NULL THEN
        RETURN;
    END IF;
    RETURN QUERY WITH r AS (
        UPDATE tareas SET estado = 'en_curso', intentos = intentos + 1, actualizada_en = now()
        WHERE id = v_id RETURNING *) SELECT * FROM r;
END $$;
"""


def upgrade() -> None:
    op.execute(_funcion(ORDEN_NUEVO))


def downgrade() -> None:
    op.execute(_funcion(ORDEN_ANTIGUO))
