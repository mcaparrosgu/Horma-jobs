"""Spec 017 (T22, RF-17.45): los lotes de Anthropic que hay que cancelar o borrar. Una fila por lote, solo
para la sesión del sistema: no cuelga de ninguna cuenta ni lleva datos de nadie. Sirve también para T23, que
suma el estado `en_lote` de las tareas y su columna `lote` (el id del lote, las ofertas de cada petición y lo
estimado; solo ids y números). Mientras una tarea está `en_lote`, lo estimado cuenta como gastado en el día,
el periodo y lo que Horma hace sola (RF-17.40): `gastos_usuaria` y `gasto_hoy_usuaria` lo suman al coste; al
volver el lote, la tarea pasa a `hecha` y cuenta lo real. También, los días de actividad de RF-17.39 (valor
de Admin), el permiso de la app para anotar cuándo entra la usuaria y la baja, que cancela sus lotes.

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


# Lo estimado de un lote en marcha, sumado al coste de su tarea (RF-17.40).
RESERVA = "CASE WHEN t.estado = 'en_lote' THEN coalesce((t.lote ->> 'estimado')::numeric, 0) ELSE 0 END"


def _gastos(con_reserva: bool) -> None:
    coste = f"t.coste_acumulado + {RESERVA}" if con_reserva else "t.coste_acumulado"
    op.execute(f"""
    CREATE OR REPLACE FUNCTION gastos_usuaria(p_desde timestamptz)
    RETURNS TABLE (usuaria integer, creada_en timestamptz, coste numeric, sola boolean)
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT coalesce(t.usuaria_id, o.usuaria_id), t.creada_en, {coste}, t.sola
        FROM tareas t LEFT JOIN ofertas o
            ON t.usuaria_id IS NULL AND t.tipo = 'procesar_oferta' AND o.id = t.entidad_id
        WHERE t.creada_en >= p_desde AND coalesce(t.usuaria_id, o.usuaria_id) IS NOT NULL
    $$;
    CREATE OR REPLACE FUNCTION gasto_hoy_usuaria(p_usuaria integer) RETURNS numeric
    LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
        SELECT CASE
            WHEN current_setting('app.sistema', true) = 'on' OR app_usuaria() = p_usuaria THEN (
                SELECT coalesce(sum({coste}), 0) FROM tareas t
                WHERE (t.creada_en AT TIME ZONE 'Europe/Madrid')::date
                      = (now() AT TIME ZONE 'Europe/Madrid')::date
                  AND (t.usuaria_id = p_usuaria OR (t.tipo = 'procesar_oferta' AND t.entidad_id IN (
                        SELECT o.id FROM ofertas o WHERE o.usuaria_id = p_usuaria))))
            ELSE 0 END
    $$;
    """)


# Pedir la baja (RF-15.10, RF-17.46): además de las tareas pendientes, se cancelan los lotes en marcha, que no
# guardarán nada y se borrarán en cuanto Anthropic lo permita.
BAJA_ANTES = ("UPDATE tareas SET estado = 'error', motivo_error = 'cuenta cerrada' "
              "WHERE usuaria_id = p_id AND estado = 'pendiente'; "
              "UPDATE usuarias SET baja_pedida_en = coalesce(baja_pedida_en, now()) WHERE id = p_id")
BAJA = ("INSERT INTO lotes_por_borrar (lote_id, cancelar) SELECT t.lote ->> 'id', true FROM tareas t "
        "WHERE t.usuaria_id = p_id AND t.estado = 'en_lote' AND t.lote ->> 'id' IS NOT NULL "
        "ON CONFLICT (lote_id) DO UPDATE SET cancelar = true; "
        "UPDATE tareas SET estado = 'error', motivo_error = 'cuenta cerrada', lote = NULL "
        "WHERE usuaria_id = p_id AND estado IN ('pendiente', 'en_lote'); "
        "UPDATE usuarias SET baja_pedida_en = coalesce(baja_pedida_en, now()) WHERE id = p_id")


def _baja(cuerpo: str) -> None:
    op.execute("CREATE OR REPLACE FUNCTION pedir_baja_cuenta(p_id integer) RETURNS void LANGUAGE sql "
               f"VOLATILE SECURITY DEFINER SET search_path = public AS $$ {cuerpo} $$")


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
    ALTER TABLE tareas ADD COLUMN lote jsonb, ADD COLUMN limite integer CHECK (limite > 0);
    ALTER TABLE tareas DROP CONSTRAINT tareas_estado_check,
        ADD CONSTRAINT tareas_estado_check
        CHECK (estado IN ('pendiente', 'en_curso', 'en_lote', 'hecha', 'error'));
    INSERT INTO ajustes_sistema (clave, valor, fabrica) VALUES ('puntuar_dias_activa', 3, 3);
    GRANT UPDATE (ultima_entrada) ON usuarias TO horma_app;
    CREATE FUNCTION usuarias_que_han_entrado(p_dias integer) RETURNS SETOF integer LANGUAGE sql STABLE
    SECURITY DEFINER SET search_path = public AS $$
        SELECT id FROM usuarias WHERE baja_pedida_en IS NULL
        AND ultima_entrada > now() - make_interval(days => p_dias) ORDER BY 1
    $$;
    REVOKE ALL ON FUNCTION usuarias_que_han_entrado(integer) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION usuarias_que_han_entrado(integer) TO horma_app;
    """)
    _gastos(con_reserva=True)
    _baja(BAJA)


def downgrade() -> None:
    _baja(BAJA_ANTES)
    _gastos(con_reserva=False)
    op.execute("""
    DROP FUNCTION usuarias_que_han_entrado(integer);
    REVOKE UPDATE (ultima_entrada) ON usuarias FROM horma_app;
    DELETE FROM ajustes_sistema WHERE clave = 'puntuar_dias_activa';
    UPDATE tareas SET estado = 'error', motivo_error = 'lote retirado' WHERE estado = 'en_lote';
    ALTER TABLE tareas DROP CONSTRAINT tareas_estado_check,
        ADD CONSTRAINT tareas_estado_check CHECK (estado IN ('pendiente', 'en_curso', 'hecha', 'error'));
    ALTER TABLE tareas DROP COLUMN lote, DROP COLUMN limite;
    """)
    op.execute(f"DELETE FROM alertas WHERE tipo = {NUEVA}")
    _tipos_de_alerta(ALERTAS)
    op.execute("DROP TABLE lotes_por_borrar")
