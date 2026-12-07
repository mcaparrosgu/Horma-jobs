"""Spec 018 (RF-18.1 a 18.3): varios `worker` a la vez sobre la misma cola.

`reclamar_tarea()` pasa a plpgsql: una reclamación a la vez (cerrojo de transacción), una tarea en curso
por dueña y las «en curso» sin latido desde hace 5 minutos vuelven a la cola (el intento ya cuenta). Una
que ya agotó sus reintentos sin latido pasa a «error» en vez de volver: una tarea que tumba al `worker`
no se repite sin fin. Dueña: la usuaria de la tarea o, en `procesar_oferta`, la de la oferta; sin dueña
(catálogo, fuentes), sin freno.
Sin columnas nuevas: `tareas.actualizada_en` ya existe (0020).

Revision ID: 0048
Revises: 0045
"""
from alembic import op

revision = "0048"
down_revision = "0045"  # se reapunta a la última de `main` antes de fusionar
branch_labels = None
depends_on = None

CERROJO = 1800018


def upgrade() -> None:
    op.execute(f"""
CREATE FUNCTION duena_de_tarea(p_usuaria integer, p_tipo text, p_entidad integer) RETURNS integer
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
    SELECT coalesce(p_usuaria,
        CASE WHEN p_tipo = 'procesar_oferta' THEN (SELECT usuaria_id FROM ofertas WHERE id = p_entidad) END)
$$;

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
                   = duena_de_tarea(t.usuaria_id, t.tipo, t.entidad_id)))
    ORDER BY t.id FOR UPDATE SKIP LOCKED LIMIT 1;
    IF v_id IS NULL THEN
        RETURN;
    END IF;
    RETURN QUERY WITH r AS (
        UPDATE tareas SET estado = 'en_curso', intentos = intentos + 1, actualizada_en = now()
        WHERE id = v_id RETURNING *) SELECT * FROM r;
END $$;

-- El latido (RF-18.2): el `worker` marca que sigue vivo, con una conexión propia y sin usuaria.
CREATE FUNCTION latir_tarea(p_id integer) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = public AS $$
    UPDATE tareas SET actualizada_en = now() WHERE id = p_id AND estado = 'en_curso'
$$;

-- `/salud/cola` (RF-18.6): ¿hay trabajo esperando más de 10 minutos y nadie trabajando? Sí o no.
CREATE FUNCTION cola_parada() RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
    SELECT EXISTS (SELECT 1 FROM tareas WHERE estado = 'pendiente'
                   AND creada_en < now() - interval '10 minutes')
       AND NOT EXISTS (SELECT 1 FROM tareas WHERE estado = 'en_curso'
                       AND actualizada_en > now() - interval '5 minutes')
$$;

REVOKE ALL ON FUNCTION duena_de_tarea(integer, text, integer), latir_tarea(integer),
    cola_parada() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION duena_de_tarea(integer, text, integer), latir_tarea(integer), cola_parada()
    TO horma_app;
""")


def downgrade() -> None:
    op.execute("""
CREATE OR REPLACE FUNCTION reclamar_tarea() RETURNS SETOF tareas
LANGUAGE sql SECURITY DEFINER SET search_path = public AS $$
    UPDATE tareas SET estado = 'en_curso', intentos = intentos + 1
    WHERE id = (SELECT id FROM tareas WHERE estado = 'pendiente'
                ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1)
    RETURNING *
$$;
DROP FUNCTION cola_parada(), latir_tarea(integer), duena_de_tarea(integer, text, integer);
""")
