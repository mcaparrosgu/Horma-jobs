"""Spec 014, rama ingesta-c (T33 a T35): las fuentes de la tanda 2, inactivas.

Revision ID: 0038
Revises: 0037
"""
import sqlalchemy as sa
from alembic import op

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None

NUEVAS = ("michael-page", "adecco", "telefonica", "caixabank", "andalucia-empleo-publico", "boe",
          "grifols", "hospiten", "cofares", "lever", "ashby", "manfred", "boa-empleo-publico")


def upgrade() -> None:
    from horma.tools.semilla import fuentes_semilla
    from horma.web.semilla import sembrar_fuentes

    conexion = op.get_bind()
    sembrar_fuentes(conexion)
    campos = {"nombre", "conector", "via", "pausa_s", "hosts", "empleo_publico", "extracto",
              "licencia_abierta"}
    for f in fuentes_semilla():
        if f.nombre in NUEVAS:
            conexion.execute(sa.text(
                "update fuentes set conector=:conector, via=:via, pausa_s=:pausa_s, hosts=:hosts, "
                "empleo_publico=:empleo_publico, extracto=:extracto, licencia_abierta=:licencia_abierta "
                "where nombre=:nombre"), f.model_dump(include=campos))


def downgrade() -> None:
    op.get_bind().execute(sa.text("delete from fuentes where nombre = any(:n) and not activa"),
                          {"n": list(NUEVAS)})
