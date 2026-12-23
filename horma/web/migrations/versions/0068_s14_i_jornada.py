"""Spec 014, bloque I (RF-14.36, RF-14.39; D-324, D-325): la jornada deja de ser un tipo de contrato.

`ofertas.jornada` y `preferencias.jornadas` reciben lo que antes iba en el contrato. `ofertas.de_fuente` dice
qué datos da la fuente (para el panel, RF-14.43) y las preferencias ganan «solo las que lo dicen».
Para que la siguiente pasada entregue los datos de todas sus ofertas
vigentes, sin coste, se quita lo que la saltaría: el 304 (`etag`, `modificado`) y las marcas de Manfred.
Himalayas pasa a su buscador con `country=ES` (Mar, 23-dic), paginado: su cursor anterior ya no vale.

Revision ID: 0068
Revises: 0067
"""
from alembic import op

revision = "0068"
down_revision = "0067"
branch_labels = None
depends_on = None

_DE_JORNADA = "ARRAY['jornada_completa', 'media_jornada']"


def upgrade() -> None:
    op.execute(f"""
    ALTER TABLE ofertas ADD COLUMN jornada text CHECK (jornada IN ('completa', 'parcial'));
    UPDATE ofertas SET jornada = CASE tipo_contrato WHEN 'jornada_completa' THEN 'completa'
        ELSE 'parcial' END, tipo_contrato = NULL WHERE tipo_contrato = ANY({_DE_JORNADA});
    ALTER TABLE ofertas ADD CONSTRAINT ofertas_tipo_contrato_check
        CHECK (tipo_contrato IN ('indefinido', 'temporal', 'practicas', 'freelance', 'otro'));
    ALTER TABLE ofertas ADD COLUMN de_fuente text[] NOT NULL DEFAULT '{{}}';
    ALTER TABLE preferencias ADD COLUMN jornadas text[] NOT NULL DEFAULT '{{}}';
    ALTER TABLE preferencias ADD COLUMN solo_contrato_dicho boolean NOT NULL DEFAULT false;
    ALTER TABLE preferencias ADD COLUMN solo_jornada_dicha boolean NOT NULL DEFAULT false;
    UPDATE preferencias SET
        jornadas = array_remove(ARRAY[
            CASE WHEN 'jornada_completa' = ANY(contratos) THEN 'completa' END,
            CASE WHEN 'media_jornada' = ANY(contratos) THEN 'parcial' END], NULL),
        contratos = array_remove(array_remove(contratos, 'jornada_completa'), 'media_jornada')
        WHERE contratos && {_DE_JORNADA};
    UPDATE envio_usuaria SET filtros = filtros || jsonb_build_object(
        'solo_contrato_dicho', false, 'solo_jornada_dicha', false,
        'jornadas', to_jsonb(array_remove(ARRAY[
            CASE WHEN filtros->'contratos' ? 'jornada_completa' THEN 'completa' END,
            CASE WHEN filtros->'contratos' ? 'media_jornada' THEN 'parcial' END], NULL)),
        'contratos', coalesce(filtros->'contratos', '[]'::jsonb) - 'jornada_completa' - 'media_jornada')
        WHERE jsonb_typeof(filtros) = 'object';
    UPDATE fuentes SET estado_incremental = estado_incremental - 'etag' - 'modificado'
        WHERE nombre IN ('jobicy', 'arbeitnow', 'adzuna');
    UPDATE fuentes SET estado_incremental = '{{}}'::jsonb WHERE nombre IN ('manfred', 'himalayas');
    UPDATE fuentes SET url = 'https://himalayas.app/jobs/api/search',
        parametros = '{{"country": "ES", "sort": "recent"}}'::jsonb,
        mapeo = (mapeo - 'cursor') || '{{"pagina": "page"}}'::jsonb
        WHERE nombre = 'himalayas';
    """)


def downgrade() -> None:
    op.execute("""
    UPDATE fuentes SET url = 'https://himalayas.app/jobs/api', parametros = '{"limit": 20}'::jsonb,
        mapeo = (mapeo - 'pagina') || '{"cursor": "nextCursor"}'::jsonb, estado_incremental = '{}'::jsonb
        WHERE nombre = 'himalayas';
    ALTER TABLE ofertas DROP CONSTRAINT ofertas_tipo_contrato_check;
    UPDATE ofertas SET tipo_contrato = CASE jornada WHEN 'completa' THEN 'jornada_completa'
        ELSE 'media_jornada' END WHERE tipo_contrato IS NULL AND jornada IS NOT NULL;
    ALTER TABLE ofertas DROP COLUMN jornada;
    ALTER TABLE ofertas DROP COLUMN de_fuente;
    UPDATE preferencias SET contratos = contratos
        || CASE WHEN 'completa' = ANY(jornadas) THEN ARRAY['jornada_completa'] ELSE '{}'::text[] END
        || CASE WHEN 'parcial' = ANY(jornadas) THEN ARRAY['media_jornada'] ELSE '{}'::text[] END;
    ALTER TABLE preferencias DROP COLUMN jornadas;
    ALTER TABLE preferencias DROP COLUMN solo_contrato_dicho;
    ALTER TABLE preferencias DROP COLUMN solo_jornada_dicha;
    UPDATE envio_usuaria SET filtros = filtros - 'jornadas' - 'solo_contrato_dicho' - 'solo_jornada_dicha'
        WHERE jsonb_typeof(filtros) = 'object';
    """)
