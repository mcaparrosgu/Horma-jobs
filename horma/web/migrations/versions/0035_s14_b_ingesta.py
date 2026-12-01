"""Spec 014, rama ingesta-b (T12): pasadas, vigencia, exclusiones, ajustes e informes del vigía.

Revision ID: 0035
Revises: 0034
"""
import sqlalchemy as sa
from alembic import op

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def _sembrar_conectores() -> None:
    """Las fuentes de la tanda 1 (T26 a T29), inactivas: sus columnas de conector, que la siembra antigua
    no pone."""
    from horma.tools.semilla import fuentes_semilla
    from horma.web.semilla import sembrar_fuentes

    conexion = op.get_bind()
    sembrar_fuentes(conexion)
    campos = {"conector", "via", "pausa_s", "licencia_abierta", "extracto", "hosts", "nombre", "url"}
    for f in fuentes_semilla():
        if f.conector != "api_json" or f.licencia_abierta:  # solo las nuevas: no pisa lo editado
            conexion.execute(sa.text(
                "update fuentes set conector=:conector, via=:via, pausa_s=:pausa_s, "
                "licencia_abierta=:licencia_abierta, extracto=:extracto, hosts=:hosts "
                "where nombre=:nombre and url=:url"), f.model_dump(include=campos))


def upgrade() -> None:
    op.execute("""
ALTER TABLE fuentes
    ADD COLUMN hosts text[] NOT NULL DEFAULT '{}',
    ADD COLUMN extracto boolean NOT NULL DEFAULT false,
    ADD COLUMN empleo_publico boolean NOT NULL DEFAULT false;

ALTER TABLE calificaciones_fuente
    ADD COLUMN prohibe_copiar boolean NOT NULL DEFAULT false,
    ADD COLUMN pendiente_revisar boolean NOT NULL DEFAULT false;

ALTER TABLE ejecuciones_ingesta
    ADD COLUMN completa boolean NOT NULL DEFAULT false,
    ADD COLUMN embudo jsonb NOT NULL DEFAULT '{}',
    ADD COLUMN peticiones jsonb NOT NULL DEFAULT '{}',
    ADD COLUMN coste_usd numeric(10, 4) NOT NULL DEFAULT 0,
    DROP CONSTRAINT ejecuciones_ingesta_limite_check,
    ALTER COLUMN limite DROP NOT NULL,
    ADD CONSTRAINT ejecuciones_ingesta_limite_check CHECK (limite >= 1);

ALTER TABLE ofertas
    ADD COLUMN vista_primera timestamptz NOT NULL DEFAULT now(),
    ADD COLUMN vista_ultima timestamptz NOT NULL DEFAULT now(),
    ADD COLUMN vigente_hasta timestamptz,  -- NULL: sin comprobar (RF-14.20)
    ADD COLUMN lote_id text,
    ADD COLUMN lote_enviado_en timestamptz,
    ADD COLUMN ausencias integer NOT NULL DEFAULT 0,
    ADD COLUMN cerrada_en timestamptz,
    ADD COLUMN motivo_cierre text,
    ADD COLUMN repetida_de integer REFERENCES ofertas(id) ON DELETE SET NULL,
    ADD COLUMN url_candidatura text,
    ADD COLUMN sin_texto_completo boolean NOT NULL DEFAULT false,
    ADD COLUMN empleo_publico boolean NOT NULL DEFAULT false,
    ADD COLUMN municipio_ine text,
    ADD COLUMN provincia_ine text,
    ADD COLUMN comunidad_ine text,
    ADD COLUMN analisis text NOT NULL DEFAULT 'pendiente'
        CHECK (analisis IN ('pendiente', 'en_lote', 'hecho'));
UPDATE ofertas SET vista_primera = creada_en, vista_ultima = creada_en,
    analisis = CASE WHEN estado = 'pendiente' THEN 'pendiente' ELSE 'hecho' END;
CREATE INDEX ofertas_url_candidatura_idx ON ofertas (url_candidatura) WHERE url_candidatura IS NOT NULL;

CREATE TABLE exclusiones_ingesta (
    dominio text PRIMARY KEY,
    motivo text NOT NULL,
    creada_en timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE ajustes_sistema (
    clave text PRIMARY KEY,
    valor numeric NOT NULL CHECK (valor >= 0),
    fabrica numeric NOT NULL
);
INSERT INTO ajustes_sistema (clave, valor, fabrica) VALUES
    ('tope_ingesta_usd', 3, 3), ('tope_vigia_usd', 0.30, 0.30), ('antiguedad_dias', 60, 60),
    ('texto_si_prohiben_copiar', 0, 0);
CREATE TABLE informes_vigia (
    id serial PRIMARY KEY,
    fecha date NOT NULL DEFAULT current_date,
    contenido jsonb NOT NULL,
    coste_usd numeric(10, 4) NOT NULL DEFAULT 0
);

ALTER TABLE exclusiones_ingesta ENABLE ROW LEVEL SECURITY;
ALTER TABLE ajustes_sistema ENABLE ROW LEVEL SECURITY;
ALTER TABLE informes_vigia ENABLE ROW LEVEL SECURITY;
CREATE POLICY sistema ON exclusiones_ingesta FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
CREATE POLICY sistema ON ajustes_sistema FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
CREATE POLICY sistema ON informes_vigia FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
-- El sistema solo ve las notas de las ofertas del catálogo que está reanalizando o cerrando (D-174).
CREATE POLICY reanalizada_sistema_ver ON matches FOR SELECT USING (
    app_sistema() AND oferta_id IN (
        SELECT id FROM ofertas WHERE usuaria_id IS NULL
            AND ((analisis <> 'hecho' AND estado = 'procesada') OR cerrada_en IS NOT NULL)));
CREATE POLICY reanalizada_sistema_marcar ON matches FOR UPDATE USING (app_sistema()) WITH CHECK
(app_sistema());
-- Las caducadas se cierran y se borran a los 30 días (sustituye al borrado inmediato de la 0016).
DROP POLICY caducada ON ofertas;
CREATE POLICY caducada ON ofertas FOR DELETE USING (app_sistema() AND usuaria_id IS NULL
    AND (cerrada_en < now() - interval '30 days' OR motivo_cierre = 'excluida'));
ALTER TABLE alertas ADD COLUMN detalle text NOT NULL DEFAULT '',
    DROP CONSTRAINT alertas_tipo_check,
    ADD CONSTRAINT alertas_tipo_check
        CHECK (tipo IN ('gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa'));
GRANT SELECT, INSERT, UPDATE, DELETE ON exclusiones_ingesta TO horma_app;
GRANT SELECT, UPDATE ON ajustes_sistema TO horma_app;
GRANT SELECT, INSERT ON informes_vigia TO horma_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO horma_app;
""")
    _sembrar_conectores()


def downgrade() -> None:
    op.execute("""
DROP POLICY caducada ON ofertas;
CREATE POLICY caducada ON ofertas FOR DELETE
    USING (app_sistema() AND usuaria_id IS NULL AND caduca_en < now());
DELETE FROM alertas WHERE tipo LIKE 'ingesta%';
ALTER TABLE alertas DROP COLUMN detalle, DROP CONSTRAINT alertas_tipo_check,
    ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ('gasto_dia', 'tasa_errores'));
DROP POLICY reanalizada_sistema_ver ON matches;
DROP POLICY reanalizada_sistema_marcar ON matches;
DROP TABLE informes_vigia, ajustes_sistema, exclusiones_ingesta;
ALTER TABLE ofertas DROP COLUMN vista_primera, DROP COLUMN vista_ultima, DROP COLUMN vigente_hasta,
    DROP COLUMN lote_id, DROP COLUMN lote_enviado_en,
    DROP COLUMN ausencias,
    DROP COLUMN cerrada_en, DROP COLUMN motivo_cierre, DROP COLUMN repetida_de, DROP COLUMN url_candidatura,
    DROP COLUMN sin_texto_completo, DROP COLUMN empleo_publico, DROP COLUMN municipio_ine,
    DROP COLUMN provincia_ine, DROP COLUMN comunidad_ine, DROP COLUMN analisis;
UPDATE ejecuciones_ingesta SET limite = least(coalesce(limite, 500), 500);
ALTER TABLE ejecuciones_ingesta DROP COLUMN completa, DROP COLUMN embudo, DROP COLUMN peticiones,
    DROP COLUMN coste_usd, DROP CONSTRAINT ejecuciones_ingesta_limite_check,
    ALTER COLUMN limite SET NOT NULL,
    ADD CONSTRAINT ejecuciones_ingesta_limite_check CHECK (limite BETWEEN 1 AND 500);
ALTER TABLE calificaciones_fuente DROP COLUMN prohibe_copiar, DROP COLUMN pendiente_revisar;
ALTER TABLE fuentes DROP COLUMN hosts, DROP COLUMN extracto, DROP COLUMN empleo_publico;
""")
