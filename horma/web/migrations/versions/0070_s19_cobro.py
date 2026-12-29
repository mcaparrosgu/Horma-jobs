"""Spec 019 (paso 8b): el cobro. La tabla `compras`, con dueña, los precios de Admin, la baja del aviso de fin
de pase, lo que pide desistir y `confirmar_compra`, que activa lo comprado una sola vez.

Revision ID: 0070
Revises: 0072
"""
from alembic import op

revision = "0070"
down_revision = "0072"  # al fusionar, la última que haya en main
branch_labels = None
depends_on = None

# La lista de la 0072, más las cuatro del cobro (RF-19.7, 19.10, 19.16 y 19.18).
ALERTAS = ("'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible', 'envio_pausa', "
           "'envio_tanda', 'envio_buzon', 'envio_limite', 'envio_rebote', 'tope_usuarias', 'envio_avisame'")
DEL_COBRO = "'cobro_importe', 'cobro_devolucion', 'cobro_disputa', 'cobro_pdf'"
PRECIOS = "'precio_pase_cent', 'precio_paquete_cent'"

TABLAS = f"""
CREATE TABLE compras (
    id serial PRIMARY KEY,
    ref uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
    producto text NOT NULL CHECK (producto IN ('pase', 'paquete')),
    importe_cent integer NOT NULL CHECK (importe_cent > 0),
    candidaturas integer NOT NULL CHECK (candidaturas > 0),
    estado text NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'pagada', 'caducada', 'fallida', 'desistida')),
    casillas jsonb NOT NULL,
    condiciones_version text NOT NULL,
    stripe_sesion text UNIQUE,
    stripe_pago text,
    factura_url text,
    pase_id integer REFERENCES pases(id) ON DELETE SET NULL,
    paquete_id integer REFERENCES paquetes(id) ON DELETE SET NULL,
    creada_en timestamptz NOT NULL DEFAULT now(),
    pagada_en timestamptz,
    desistida_en timestamptz,
    devuelto_cent integer CHECK (devuelto_cent >= 0),
    devolucion text CHECK (devolucion IN ('pendiente', 'hecha', 'fallida')),
    devolucion_intentos integer NOT NULL DEFAULT 0,
    correo_confirmacion_en timestamptz,
    acuse_en timestamptz,
    aviso_fin_en timestamptz
);
CREATE INDEX compras_usuaria ON compras (usuaria_id, pagada_en);

ALTER TABLE paquetes ADD COLUMN desistido_en timestamptz,
    DROP CONSTRAINT paquetes_candidaturas_check,
    ADD CONSTRAINT paquetes_candidaturas_check CHECK (candidaturas >= 0);
ALTER TABLE usuarias ADD COLUMN avisos_fin_pase boolean NOT NULL DEFAULT true;
GRANT UPDATE (avisos_fin_pase) ON usuarias TO horma_app;

INSERT INTO ajustes_sistema (clave, valor, fabrica) VALUES
    ('precio_pase_cent', 1299, 1299), ('precio_paquete_cent', 399, 399);
CREATE POLICY lectura_precios ON ajustes_sistema FOR SELECT USING (clave IN ({PRECIOS}));

ALTER TABLE compras ENABLE ROW LEVEL SECURITY;
-- Ella ve y borra las suyas y solo las puede crear pendientes; pagarlas y cambiarlas, solo el sistema.
CREATE POLICY propia_ver ON compras FOR SELECT USING (usuaria_id = app_usuaria() OR app_sistema());
CREATE POLICY propia_borrar ON compras FOR DELETE USING (usuaria_id = app_usuaria());
CREATE POLICY alta ON compras FOR INSERT
    WITH CHECK (app_sistema() OR (usuaria_id = app_usuaria() AND estado = 'pendiente'));
CREATE POLICY cambio ON compras FOR UPDATE USING (app_sistema()) WITH CHECK (app_sistema());
GRANT SELECT, INSERT, UPDATE, DELETE ON compras TO horma_app;
GRANT USAGE ON SEQUENCE compras_id_seq TO horma_app;
-- Desistir acaba o mueve un pase y recorta un paquete.
CREATE POLICY cambio ON pases FOR UPDATE USING (app_sistema()) WITH CHECK (app_sistema());
CREATE POLICY cambio ON paquetes FOR UPDATE USING (app_sistema()) WITH CHECK (app_sistema());
GRANT UPDATE (desde, hasta) ON pases TO horma_app;
GRANT UPDATE (candidaturas, desistido_en) ON paquetes TO horma_app;
"""

# Devuelve «pagada» (y activa), «ya», «no_coincide» (importe o sesión) o «no_existe»; NULL fuera del sistema.
# El candado es el de `canjear_codigo`: un código y una compra a la vez no se pisan las fechas. Vale también
# desde «caducada» o «fallida»: si Stripe dice que ha cobrado, manda el cobro.
CONFIRMAR = """
CREATE FUNCTION confirmar_compra(p_ref uuid, p_sesion text, p_pago text, p_importe integer) RETURNS text
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = public AS $$
DECLARE c compras%ROWTYPE; v_desde timestamptz; v_id integer;
BEGIN
    IF NOT app_sistema() THEN RETURN NULL; END IF;
    SELECT * INTO c FROM compras WHERE ref = p_ref FOR UPDATE;
    IF NOT FOUND THEN RETURN 'no_existe'; END IF;
    IF c.estado IN ('pagada', 'desistida') THEN RETURN 'ya'; END IF;
    IF p_importe IS DISTINCT FROM c.importe_cent
        OR (c.stripe_sesion IS NOT NULL AND c.stripe_sesion <> p_sesion)
    THEN RETURN 'no_coincide'; END IF;
    PERFORM pg_advisory_xact_lock(1700001, c.usuaria_id);
    IF c.producto = 'pase' THEN
        SELECT greatest(now(), coalesce(max(hasta), now())) INTO v_desde
            FROM pases WHERE usuaria_id = c.usuaria_id;
        INSERT INTO pases (usuaria_id, desde, hasta, origen)
            VALUES (c.usuaria_id, v_desde, v_desde + make_interval(days =>
                (SELECT valor::integer FROM ajustes_sistema WHERE clave = 'pase_dias')), 'compra')
            RETURNING id INTO v_id;
        UPDATE compras SET pase_id = v_id WHERE id = c.id;
    ELSE
        INSERT INTO paquetes (usuaria_id, candidaturas, origen)
            VALUES (c.usuaria_id, c.candidaturas, 'compra') RETURNING id INTO v_id;
        UPDATE compras SET paquete_id = v_id WHERE id = c.id;
    END IF;
    UPDATE compras SET estado = 'pagada', pagada_en = now(), stripe_sesion = p_sesion, stripe_pago = p_pago
        WHERE id = c.id;
    RETURN 'pagada';
END $$;
REVOKE ALL ON FUNCTION confirmar_compra(uuid, text, text, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION confirmar_compra(uuid, text, text, integer) TO horma_app;
"""


def _tipos_de_alerta(tipos: str) -> None:
    op.execute("ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, "
               f"ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({tipos}))")


def upgrade() -> None:
    op.execute(TABLAS)
    op.execute(CONFIRMAR)
    _tipos_de_alerta(f"{ALERTAS}, {DEL_COBRO}")


def downgrade() -> None:
    op.execute(f"DELETE FROM alertas WHERE tipo IN ({DEL_COBRO})")
    _tipos_de_alerta(ALERTAS)
    op.execute(f"""
    DROP FUNCTION confirmar_compra(uuid, text, text, integer);
    DROP TABLE compras;
    DROP POLICY cambio ON pases;
    DROP POLICY cambio ON paquetes;
    REVOKE UPDATE (desde, hasta) ON pases FROM horma_app;
    REVOKE UPDATE (candidaturas, desistido_en) ON paquetes FROM horma_app;
    DELETE FROM paquetes WHERE candidaturas = 0;
    ALTER TABLE paquetes DROP COLUMN desistido_en,
        DROP CONSTRAINT paquetes_candidaturas_check,
        ADD CONSTRAINT paquetes_candidaturas_check CHECK (candidaturas > 0);
    ALTER TABLE usuarias DROP COLUMN avisos_fin_pase;
    DROP POLICY lectura_precios ON ajustes_sistema;
    DELETE FROM ajustes_sistema WHERE clave IN ({PRECIOS});
    """)
