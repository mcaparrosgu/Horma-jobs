"""Spec 014 (D-247): huella blanda de repetidas (RF-14.13: cada oferta del catálogo guarda su huella, empresa
+ título + municipio, y cada fuente dice si es directa, un portal o un agregador) y fecha de publicación de
la oferta al entrar, para ordenar la cola de análisis (RF-14.18).

Revision ID: 0044
Revises: 0043
"""
import sqlalchemy as sa
from alembic import op

revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None

PORTALES = ("infojobs", "infoempleo", "stratos", "hacesfalta", "manfred")
AGREGADORES = ("arbeitnow", "adzuna", "jobicy", "himalayas")


def upgrade() -> None:
    op.execute("ALTER TABLE fuentes ADD COLUMN origen text NOT NULL DEFAULT 'directa' "
               "CHECK (origen IN ('directa', 'portal', 'agregador'))")
    op.execute("ALTER TABLE ofertas ADD COLUMN huella_blanda text")
    op.execute("CREATE INDEX ofertas_huella_blanda_idx ON ofertas (huella_blanda) "
               "WHERE huella_blanda IS NOT NULL")
    op.execute("CREATE INDEX ofertas_repetida_de_idx ON ofertas (repetida_de) WHERE repetida_de IS NOT NULL")
    op.execute("ALTER TABLE ofertas ADD COLUMN publicada_en date")
    op.execute("CREATE INDEX ofertas_cola_idx ON ofertas (fuente_id, publicada_en DESC, id DESC) "
               "WHERE analisis = 'pendiente' AND usuaria_id IS NULL")
    conexion = op.get_bind()
    from horma.tools.normalizar import fecha_publicada

    pendientes = conexion.execute(sa.text(
        "select id, texto_crudo from ofertas where analisis = 'pendiente' and usuaria_id is null")).all()
    for oferta_id, texto in pendientes:
        if fecha := fecha_publicada(texto):
            conexion.execute(sa.text("update ofertas set publicada_en=:f where id=:i"),
                             {"f": fecha, "i": oferta_id})
    for origen, nombres in (("portal", PORTALES), ("agregador", AGREGADORES)):
        conexion.execute(sa.text("update fuentes set origen=:o where nombre = any(:n)"),
                         {"o": origen, "n": list(nombres)})


def downgrade() -> None:
    op.execute("DROP INDEX ofertas_cola_idx")
    op.execute("ALTER TABLE ofertas DROP COLUMN publicada_en")
    op.execute("DROP INDEX ofertas_repetida_de_idx")
    op.execute("DROP INDEX ofertas_huella_blanda_idx")
    op.execute("ALTER TABLE ofertas DROP COLUMN huella_blanda")
    op.execute("ALTER TABLE fuentes DROP COLUMN origen")
