"""Spec 017 (paso 8 del PRD): gasto por usuaria. Dos planes con sus topes, pases de 30 días y códigos para
activarlos, saldo de paquetes, contador de candidaturas, la candidatura en espera y lo que Horma puntúa sola.

El plan y su periodo se calculan en un solo sitio, `periodo_usuaria` (RF-17.4); el gasto de una usuaria, en
`gastos_usuaria` (sus tareas y el análisis de las ofertas que añadió; nunca la ingesta, RF-17.5). Admin
solo ve agregados (`uso_por_usuaria`, RF-15.24). Cada cuenta que ya existe recibe un pase de 30 días.

Revision ID: 0064
Revises: 0065
"""
from alembic import op

revision = "0064"
down_revision = "0065"
branch_labels = None
depends_on = None

ALERTAS = ("'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible', "
           "'envio_pausa', 'envio_tanda', "   # las de 0061
           "'envio_buzon', 'envio_limite', 'envio_rebote'")   # las de la 0065: la lista es fija
AJUSTES = "'pase_dias', 'paquete_candidaturas', 'paquete_usd', 'gratuito_puntuar'"
HOY = "(date_trunc('day', now() AT TIME ZONE 'Europe/Madrid') AT TIME ZONE 'Europe/Madrid')"
# Solo la propia sesión o la del sistema, como `gasto_hoy_usuaria` (0022).
SUYA = "(current_setting('app.sistema', true) = 'on' OR app_usuaria() = p_usuaria)"

TABLAS = f"""
CREATE TABLE planes (
    clave text PRIMARY KEY CHECK (clave IN ('gratuito', 'pase')),
    nombre text NOT NULL,
    candidaturas_periodo integer NOT NULL CHECK (candidaturas_periodo >= 0),
    tope_periodo_usd numeric NOT NULL CHECK (tope_periodo_usd >= 0),
    tope_dia_usd numeric NOT NULL CHECK (tope_dia_usd >= 0),
    tope_dia_paquete_usd numeric NOT NULL CHECK (tope_dia_paquete_usd >= 0),
    puntuar_dia_usd numeric NOT NULL CHECK (puntuar_dia_usd >= 0),
    fabrica jsonb NOT NULL DEFAULT '{{}}'
);
INSERT INTO planes (clave, nombre, candidaturas_periodo, tope_periodo_usd, tope_dia_usd,
                    tope_dia_paquete_usd, puntuar_dia_usd)
VALUES ('pase', 'Pase', 20, 8.00, 2.00, 2.00, 0.10), ('gratuito', 'Gratuito', 0, 0.30, 0.30, 0.50, 0);
UPDATE planes SET fabrica = jsonb_build_object(
    'candidaturas_periodo', candidaturas_periodo, 'tope_periodo_usd', tope_periodo_usd,
    'tope_dia_usd', tope_dia_usd, 'tope_dia_paquete_usd', tope_dia_paquete_usd,
    'puntuar_dia_usd', puntuar_dia_usd);

INSERT INTO ajustes_sistema (clave, valor, fabrica) VALUES
    ('pase_dias', 30, 30), ('paquete_candidaturas', 5, 5), ('paquete_usd', 1.20, 1.20),
    ('gratuito_puntuar', 10, 10);

CREATE TABLE pases (
    id serial PRIMARY KEY,
    usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
    desde timestamptz NOT NULL,
    hasta timestamptz NOT NULL,
    origen text NOT NULL CHECK (origen IN ('codigo', 'compra', 'migracion')),
    codigo text,
    creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX pases_usuaria ON pases (usuaria_id, hasta);
CREATE TABLE paquetes (
    id serial PRIMARY KEY,
    usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
    candidaturas integer NOT NULL CHECK (candidaturas > 0),
    origen text NOT NULL CHECK (origen IN ('compra')),
    creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX paquetes_usuaria ON paquetes (usuaria_id);
CREATE TABLE consumo (
    usuaria_id integer NOT NULL REFERENCES usuarias(id) ON DELETE CASCADE,
    periodo_desde timestamptz NOT NULL,
    del_pase integer NOT NULL DEFAULT 0 CHECK (del_pase >= 0),
    de_paquete integer NOT NULL DEFAULT 0 CHECK (de_paquete >= 0),
    PRIMARY KEY (usuaria_id, periodo_desde)
);
CREATE TABLE codigos_pase (
    codigo text PRIMARY KEY,
    usos_max integer NOT NULL DEFAULT 1 CHECK (usos_max > 0),
    usos integer NOT NULL DEFAULT 0 CHECK (usos >= 0),
    caduca_en timestamptz,
    activo boolean NOT NULL DEFAULT true,
    creado_en timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE usuarias ADD COLUMN puntuadas_gratis_en timestamptz;
ALTER TABLE tareas ADD COLUMN sola boolean NOT NULL DEFAULT false;
ALTER TABLE candidaturas
    ADD COLUMN contada_en timestamptz,
    ADD COLUMN contada_de text CHECK (contada_de IN ('pase', 'paquete')),
    ADD COLUMN espera text CHECK (espera IN ('manana', 'guardada')),
    ADD COLUMN espera_desde timestamptz,
    DROP CONSTRAINT candidaturas_preparacion_check,
    ADD CONSTRAINT candidaturas_preparacion_check
        CHECK (preparacion IN ('en_curso', 'lista', 'pendiente_de_ti', 'error', 'en_espera')),
    ADD CONSTRAINT candidaturas_espera_si_en_espera
        CHECK ((espera IS NOT NULL) = (preparacion = 'en_espera'));
-- Las ya preparadas no vuelven a contar al rehacerlas (RF-17.9).
UPDATE candidaturas SET contada_en = now() WHERE preparacion IN ('lista', 'pendiente_de_ti');
INSERT INTO pases (usuaria_id, desde, hasta, origen)
    SELECT id, now(), now() + interval '30 days', 'migracion' FROM usuarias;

ALTER TABLE planes ENABLE ROW LEVEL SECURITY;
ALTER TABLE pases ENABLE ROW LEVEL SECURITY;
ALTER TABLE paquetes ENABLE ROW LEVEL SECURITY;
ALTER TABLE consumo ENABLE ROW LEVEL SECURITY;
ALTER TABLE codigos_pase ENABLE ROW LEVEL SECURITY;
CREATE POLICY lectura ON planes FOR SELECT USING (true);
CREATE POLICY sistema ON planes FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
CREATE POLICY lectura_gasto ON ajustes_sistema FOR SELECT USING (clave IN ({AJUSTES}));
CREATE POLICY sistema ON codigos_pase FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
-- Un pase o un paquete solo los da el sistema (o `canjear_codigo`); ella los lee y los borra con su cuenta.
CREATE POLICY propia_ver ON pases FOR SELECT USING (usuaria_id = app_usuaria() OR app_sistema());
CREATE POLICY propia_borrar ON pases FOR DELETE USING (usuaria_id = app_usuaria());
CREATE POLICY alta ON pases FOR INSERT WITH CHECK (app_sistema());
CREATE POLICY propia_ver ON paquetes FOR SELECT USING (usuaria_id = app_usuaria() OR app_sistema());
CREATE POLICY propia_borrar ON paquetes FOR DELETE USING (usuaria_id = app_usuaria());
CREATE POLICY alta ON paquetes FOR INSERT WITH CHECK (app_sistema());
CREATE POLICY propia ON consumo FOR ALL
    USING (usuaria_id = app_usuaria()) WITH CHECK (usuaria_id = app_usuaria());
CREATE POLICY sistema_ver ON consumo FOR SELECT USING (app_sistema());
GRANT SELECT, UPDATE ON planes TO horma_app;
GRANT SELECT, INSERT, DELETE ON pases, paquetes TO horma_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON consumo TO horma_app;
GRANT SELECT, INSERT, UPDATE ON codigos_pase TO horma_app;
GRANT UPDATE (puntuadas_gratis_en) ON usuarias TO horma_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app;
"""

# nombre(tipos) → (firma, retorno, lenguaje y volatilidad, cuerpo). `gastos_usuaria` no se concede a la app.
FUNCIONES = {
    "gastos_usuaria(timestamptz)": (
        "gastos_usuaria(p_desde timestamptz)",
        "TABLE (usuaria integer, creada_en timestamptz, coste numeric, sola boolean)", "sql STABLE", """
        SELECT coalesce(t.usuaria_id, o.usuaria_id), t.creada_en, t.coste_acumulado, t.sola
        FROM tareas t LEFT JOIN ofertas o
            ON t.usuaria_id IS NULL AND t.tipo = 'procesar_oferta' AND o.id = t.entidad_id
        WHERE t.creada_en >= p_desde AND coalesce(t.usuaria_id, o.usuaria_id) IS NOT NULL"""),
    "gasto_periodo_usuaria(integer, timestamptz)": (
        "gasto_periodo_usuaria(p_usuaria integer, p_desde timestamptz)", "numeric", "sql STABLE", f"""
        SELECT CASE WHEN {SUYA} THEN (
            SELECT coalesce(sum(g.coste), 0) FROM gastos_usuaria(p_desde) g WHERE g.usuaria = p_usuaria)
        ELSE 0 END"""),
    "gasto_sola_hoy(integer)": (
        "gasto_sola_hoy(p_usuaria integer)", "numeric", "sql STABLE", f"""
        SELECT CASE WHEN {SUYA} THEN (
            SELECT coalesce(sum(g.coste), 0) FROM gastos_usuaria({HOY}) g
            WHERE g.usuaria = p_usuaria AND g.sola)
        ELSE 0 END"""),
    "saldo_paquete(integer)": (
        "saldo_paquete(p_usuaria integer)", "integer", "sql STABLE", f"""
        SELECT CASE WHEN {SUYA} THEN greatest(0,
            (SELECT coalesce(sum(candidaturas), 0) FROM paquetes WHERE usuaria_id = p_usuaria)
            - (SELECT coalesce(sum(de_paquete), 0) FROM consumo WHERE usuaria_id = p_usuaria))::integer
        ELSE 0 END"""),
    # El pase en vigor y sus fechas o, sin él, el mes natural de Madrid (RF-17.4).
    "periodo_usuaria(integer, timestamptz)": (
        "periodo_usuaria(p_usuaria integer, p_ahora timestamptz)",
        "TABLE (plan text, desde timestamptz, hasta timestamptz)", "sql STABLE", f"""
        WITH vigente AS (
            SELECT 'pase'::text AS plan, p.desde, p.hasta FROM pases p
            WHERE p.usuaria_id = p_usuaria AND p.desde <= p_ahora AND p_ahora < p.hasta AND {SUYA}
            ORDER BY p.desde LIMIT 1),
        mes AS (SELECT date_trunc('month', p_ahora AT TIME ZONE 'Europe/Madrid') AS dia1)
        SELECT * FROM vigente
        UNION ALL
        SELECT 'gratuito', dia1 AT TIME ZONE 'Europe/Madrid',
               (dia1 + interval '1 month') AT TIME ZONE 'Europe/Madrid'
        FROM mes WHERE NOT EXISTS (SELECT 1 FROM vigente)"""),
    # Devuelve el fin del pase nuevo o NULL si el código no le vale (RF-17.24c): sin decir por qué.
    "canjear_codigo(integer, text)": (
        "canjear_codigo(p_usuaria integer, p_codigo text)", "timestamptz", "plpgsql VOLATILE", """
        DECLARE v_desde timestamptz; v_hasta timestamptz;
        BEGIN
            IF app_usuaria() IS DISTINCT FROM p_usuaria THEN RETURN NULL; END IF;
            PERFORM pg_advisory_xact_lock(1700001, p_usuaria);
            PERFORM 1 FROM codigos_pase WHERE codigo = p_codigo AND activo AND usos < usos_max
                AND (caduca_en IS NULL OR caduca_en > now()) FOR UPDATE;
            IF NOT FOUND OR EXISTS (SELECT 1 FROM pases WHERE usuaria_id = p_usuaria AND codigo = p_codigo)
            THEN RETURN NULL; END IF;
            SELECT greatest(now(), coalesce(max(hasta), now())) INTO v_desde
                FROM pases WHERE usuaria_id = p_usuaria;
            v_hasta := v_desde + make_interval(days =>
                (SELECT valor::integer FROM ajustes_sistema WHERE clave = 'pase_dias'));
            INSERT INTO pases (usuaria_id, desde, hasta, origen, codigo)
                VALUES (p_usuaria, v_desde, v_hasta, 'codigo', p_codigo);
            UPDATE codigos_pase SET usos = usos + 1 WHERE codigo = p_codigo;
            RETURN v_hasta;
        END"""),
}

# Agregados de RF-17.24 y RF-17.26, solo en modo sistema (NULL si no): ni un identificador (RF-15.24).
MES = "(date_trunc('month', now() AT TIME ZONE 'Europe/Madrid') AT TIME ZONE 'Europe/Madrid')"
CIFRAS = ("jsonb_build_object('media', coalesce(avg({c}), 0), "
          "'p90', coalesce(percentile_cont(0.9) WITHIN GROUP (ORDER BY {c}), 0), "
          "'maximo', coalesce(max({c}), 0))")
ESTADO = f"""
    SELECT u.id, p.plan, p.desde, u.creada_en,
        (SELECT coalesce(sum(g.coste), 0) FROM gastos_usuaria({HOY}) g WHERE g.usuaria = u.id) AS hoy,
        (SELECT coalesce(sum(g.coste), 0) FROM gastos_usuaria(p.desde) g WHERE g.usuaria = u.id) AS periodo,
        saldo_paquete(u.id) AS saldo,
        (SELECT coalesce(sum(c.del_pase + c.de_paquete), 0) FROM consumo c
         WHERE c.usuaria_id = u.id AND c.periodo_desde = p.desde) AS candidaturas,
        (SELECT coalesce(sum(c.de_paquete), 0) FROM consumo c
         WHERE c.usuaria_id = u.id AND c.periodo_desde = p.desde) AS gastadas_paquete
    FROM usuarias u CROSS JOIN LATERAL periodo_usuaria(u.id, now()) p
    WHERE EXISTS (SELECT 1 FROM gastos_usuaria({MES}) g WHERE g.usuaria = u.id)"""
# Con el margen por debajo de 0,01 USD ya no se lanza nada (`presupuesto.MIN_USD`).
EN_TOPE = f"""
    SELECT e.*, e.hoy > 0 AND e.hoy >= (CASE WHEN e.saldo > 0 THEN pl.tope_dia_paquete_usd
                                             ELSE pl.tope_dia_usd END) - 0.01 AS en_dia,
        e.periodo > 0 AND e.periodo >= pl.tope_periodo_usd - 0.01 + (e.saldo + e.gastadas_paquete)
            * (SELECT valor FROM ajustes_sistema WHERE clave = 'paquete_usd')
            / greatest(1, (SELECT valor FROM ajustes_sistema WHERE clave = 'paquete_candidaturas'))
            AS en_periodo
    FROM ({ESTADO}) e JOIN planes pl ON pl.clave = e.plan"""
AGREGADOS = {
    # Las que esperan a mañana, por orden de llegada (RF-17.20): por la RLS, el worker no las ve.
    "candidaturas_en_espera()": (
        "candidaturas_en_espera()", "TABLE (usuaria_id integer, candidatura_id integer)", "sql STABLE", """
        SELECT c.usuaria_id, c.id FROM candidaturas c
        WHERE current_setting('app.sistema', true) = 'on' AND c.preparacion = 'en_espera'
            AND c.espera = 'manana'
        ORDER BY c.actualizado_en, c.id"""),
    "usuarias_en_tope()": (
        "usuarias_en_tope()", "TABLE (del_dia integer, del_periodo integer)", "sql STABLE", f"""
        SELECT (count(*) FILTER (WHERE en_dia))::integer, (count(*) FILTER (WHERE en_periodo))::integer
        FROM ({EN_TOPE}) t WHERE current_setting('app.sistema', true) = 'on'"""),
    "uso_por_usuaria()": (
        "uso_por_usuaria()", "jsonb", "sql STABLE", f"""
        WITH e AS MATERIALIZED ({EN_TOPE}),
        por_plan AS (
            SELECT p.plan,
                (SELECT {CIFRAS.format(c="hoy")} FROM e WHERE e.plan = p.plan) AS hoy,
                (SELECT {CIFRAS.format(c="periodo")} FROM e WHERE e.plan = p.plan) AS periodo
            FROM (VALUES ('gratuito'), ('pase')) p(plan)),
        dias AS (
            SELECT g.usuaria, (g.creada_en AT TIME ZONE 'Europe/Madrid')::date AS dia, sum(g.coste) AS coste,
                (SELECT pl.tope_dia_usd FROM planes pl WHERE pl.clave = CASE WHEN EXISTS (
                    SELECT 1 FROM pases p WHERE p.usuaria_id = g.usuaria AND p.desde <= min(g.creada_en)
                    AND min(g.creada_en) < p.hasta) THEN 'pase' ELSE 'gratuito' END) AS tope
            FROM gastos_usuaria({MES}) g GROUP BY 1, 2)
        SELECT CASE WHEN current_setting('app.sistema', true) = 'on' THEN jsonb_build_object(
            'activas_mes', (SELECT count(*) FROM e),
            'con_pase', (SELECT count(*) FROM e WHERE plan = 'pase'),
            'en_gratuito', (SELECT count(*) FROM e WHERE plan = 'gratuito'),
            'gasto_hoy', (SELECT jsonb_object_agg(plan, hoy) FROM por_plan),
            'gasto_periodo', (SELECT jsonb_object_agg(plan, periodo) FROM por_plan),
            'primer_dia_nuevas', (SELECT coalesce(avg(d.coste), 0) FROM dias d JOIN usuarias u
                ON u.id = d.usuaria AND d.dia = (u.creada_en AT TIME ZONE 'Europe/Madrid')::date),
            'candidaturas', (SELECT jsonb_build_object('media', coalesce(avg(candidaturas), 0),
                'maximo', coalesce(max(candidaturas), 0)) FROM e),
            'de_paquete_mes', (SELECT count(*) FROM candidaturas
                WHERE contada_de = 'paquete' AND contada_en >= {MES}),
            'pases_mes', (SELECT jsonb_build_object(
                'codigo', count(*) FILTER (WHERE origen = 'codigo'),
                'compra', count(*) FILTER (WHERE origen = 'compra')) FROM pases WHERE creado_en >= {MES}),
            'con_paquete', (SELECT count(*) FROM usuarias u WHERE saldo_paquete(u.id) > 0),
            'en_tope_dia', (SELECT count(*) FROM e WHERE en_dia),
            'dias_con_tope', (SELECT count(DISTINCT dia) FROM dias WHERE coste >= tope - 0.01),
            'en_tope_periodo', (SELECT count(*) FROM e WHERE en_periodo),
            'puntuadas_por_dia', (SELECT coalesce(avg(n), 0) FROM (
                SELECT count(*) AS n FROM matches WHERE creada_en >= {MES}
                GROUP BY usuaria_id, (creada_en AT TIME ZONE 'Europe/Madrid')::date) m),
            'perfiles_mes', (SELECT count(*) FROM tareas WHERE tipo = 'perfilar' AND creada_en >= {MES}),
            'coste_candidatura', (SELECT coalesce(avg(coste_acumulado), 0) FROM tareas
                WHERE tipo = 'candidatura' AND estado = 'hecha' AND creada_en >= now() - interval '30 days'))
        END"""),
}


def _crear(funciones: dict, conceder: bool = True) -> None:
    for tipos, (firma, retorno, lenguaje, cuerpo) in funciones.items():
        idioma, volatilidad = lenguaje.split()
        op.execute(f"CREATE FUNCTION {firma} RETURNS {retorno} LANGUAGE {idioma} {volatilidad} "
                   f"SECURITY DEFINER SET search_path = public AS $$ {cuerpo} $$")
        op.execute(f"REVOKE ALL ON FUNCTION {tipos} FROM PUBLIC")
        if conceder and not tipos.startswith("gastos_usuaria"):
            op.execute(f"GRANT EXECUTE ON FUNCTION {tipos} TO horma_app")


def upgrade() -> None:
    op.execute(TABLAS)
    _crear(FUNCIONES)
    _crear(AGREGADOS)
    _tipos_de_alerta(f"{ALERTAS}, 'tope_usuarias'")


def _tipos_de_alerta(tipos: str) -> None:
    op.execute("ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, "
               f"ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({tipos}))")


def downgrade() -> None:
    op.execute("DELETE FROM alertas WHERE tipo = 'tope_usuarias'")
    _tipos_de_alerta(ALERTAS)
    for tipos in [*AGREGADOS, *reversed(FUNCIONES)]:
        op.execute(f"DROP FUNCTION IF EXISTS {tipos}")
    op.execute(f"""
    DROP POLICY lectura_gasto ON ajustes_sistema;
    DELETE FROM ajustes_sistema WHERE clave IN ({AJUSTES});
    DROP TABLE codigos_pase, consumo, paquetes, pases, planes;
    ALTER TABLE usuarias DROP COLUMN puntuadas_gratis_en;
    ALTER TABLE tareas DROP COLUMN sola;
    DELETE FROM candidaturas WHERE preparacion = 'en_espera';
    ALTER TABLE candidaturas DROP CONSTRAINT candidaturas_espera_si_en_espera,
        DROP COLUMN contada_en, DROP COLUMN contada_de, DROP COLUMN espera, DROP COLUMN espera_desde,
        DROP CONSTRAINT candidaturas_preparacion_check,
        ADD CONSTRAINT candidaturas_preparacion_check
            CHECK (preparacion IN ('en_curso', 'lista', 'pendiente_de_ti', 'error'));
    """)
