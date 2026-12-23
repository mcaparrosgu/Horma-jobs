"""Spec 021 (T10): «Avísame cuando se pueda comprar». Los correos confirmados y los números por día y plan,
solo para la sesión del sistema: no cuelgan de ninguna cuenta (S18).

Revision ID: 0072
Revises: 0069
"""
from alembic import op

revision = "0072"
down_revision = "0069"  # 0070 y 0071, reservadas: al fusionar, la última que haya en main
branch_labels = None
depends_on = None

# La lista de la 0064, que es fija; aquí se le suma la del tope de «Avísame».
ALERTAS = ("'gasto_dia', 'tasa_errores', 'ingesta_caida', 'ingesta_pausa', 'pdf_ilegible', 'envio_pausa', "
           "'envio_tanda', 'envio_buzon', 'envio_limite', 'envio_rebote', 'tope_usuarias'")


def _tipos_de_alerta(tipos: str) -> None:
    op.execute("ALTER TABLE alertas DROP CONSTRAINT alertas_tipo_check, "
               f"ADD CONSTRAINT alertas_tipo_check CHECK (tipo IN ({tipos}))")


def upgrade() -> None:
    op.execute("""
    CREATE TABLE avisos_venta (
        id serial PRIMARY KEY,
        correo_cifrado bytea NOT NULL,
        correo_huella text NOT NULL UNIQUE,
        plan text NOT NULL CHECK (plan IN ('pase', 'paquete')),
        version_consentimiento text NOT NULL,
        confirmado_en timestamptz NOT NULL DEFAULT now(),
        enviando_en timestamptz
    );
    CREATE TABLE avisos_venta_dias (
        dia date NOT NULL,
        plan text NOT NULL CHECK (plan IN ('pase', 'paquete')),
        clics integer NOT NULL DEFAULT 0,
        correos integer NOT NULL DEFAULT 0,
        confirmados integer NOT NULL DEFAULT 0,
        PRIMARY KEY (dia, plan)
    );
    ALTER TABLE avisos_venta ENABLE ROW LEVEL SECURITY;
    ALTER TABLE avisos_venta_dias ENABLE ROW LEVEL SECURITY;
    CREATE POLICY sistema ON avisos_venta FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
    CREATE POLICY sistema ON avisos_venta_dias FOR ALL USING (app_sistema()) WITH CHECK (app_sistema());
    GRANT SELECT, INSERT, UPDATE, DELETE ON avisos_venta TO horma_app;
    GRANT SELECT, INSERT, UPDATE ON avisos_venta_dias TO horma_app;
    GRANT USAGE ON SEQUENCE avisos_venta_id_seq TO horma_app;
    """)
    _tipos_de_alerta(f"{ALERTAS}, 'envio_avisame'")


def downgrade() -> None:
    op.execute("DELETE FROM alertas WHERE tipo = 'envio_avisame'")
    _tipos_de_alerta(ALERTAS)
    op.execute("DROP TABLE avisos_venta, avisos_venta_dias")
