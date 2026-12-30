"""Spec 014 · T12: migración 0035 (resto de columnas y las tablas de exclusiones, ajustes e informes)."""
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from horma.web.db import sesion_de, sesion_sistema
from tests.conftest import RAIZ

pytestmark = pytest.mark.bd

NUEVAS = {
    "calificaciones_fuente": {"prohibe_copiar", "pendiente_revisar"},
    "fuentes": {"hosts", "extracto", "empleo_publico"},
    "ejecuciones_ingesta": {"completa", "embudo", "peticiones", "coste_usd"},
    "ofertas": {"vista_primera", "vista_ultima", "ausencias", "cerrada_en", "motivo_cierre", "repetida_de",
                "url_candidatura", "sin_texto_completo", "empleo_publico", "municipio_ine", "provincia_ine",
                "comunidad_ine", "analisis"},
}
TABLAS = {"exclusiones_ingesta", "ajustes_sistema", "informes_vigia"}
# Las de las usuarias; la de borrado del sistema cambia con la vigencia (RF-14.19).
POLITICAS = ("select policyname, cmd, qual, with_check from pg_policies where tablename='ofertas' "
             "and policyname <> 'caducada' order by 1")


def _esquema(c) -> tuple[dict, set]:
    columnas = c.execute(text("select table_name, column_name from information_schema.columns "
                              "where table_schema='public'")).all()
    porta = {t: {col for tabla, col in columnas if tabla == t} for t in NUEVAS}
    return porta, {t for t, _ in columnas}


def test_la_0035_sube_y_baja_sin_tocar_la_rls_de_ofertas(bd_migrada, motor_migrador, bd_limpia):
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0034")
    with motor_migrador.connect() as c:
        columnas, tablas = _esquema(c)
        antes = c.execute(text(POLITICAS)).all()
        assert not TABLAS & tablas and not any(NUEVAS[t] & columnas[t] for t in NUEVAS)
    with motor_migrador.begin() as c:
        c.execute(text("insert into ofertas (texto_crudo, huella, estado) values ('t', 'h', 'procesada'), "
                       "('u', 'i', 'pendiente')"))
    command.upgrade(cfg, "head")
    with motor_migrador.connect() as c:
        columnas, tablas = _esquema(c)
        assert TABLAS <= tablas and all(NUEVAS[t] <= columnas[t] for t in NUEVAS)
        assert c.execute(text(POLITICAS)).all() == antes
        filas = c.execute(text("select analisis, vista_ultima = creada_en from ofertas order by id")).all()
        assert [tuple(f) for f in filas] == [("hecho", True), ("pendiente", True)]
        ajustes = dict(c.execute(text("select clave, fabrica::float from ajustes_sistema")).all())
    assert ajustes == {"tope_ingesta_usd": 3.0, "tope_vigia_usd": 0.3, "antiguedad_dias": 60.0,
                       "envio_apagado": 0.0, "pase_dias": 30.0, "paquete_candidaturas": 5.0,
                       "paquete_usd": 1.2, "gratuito_puntuar": 10.0,   # de la 0064
                       "precio_pase_cent": 1299.0, "precio_paquete_cent": 399.0,   # de la 0070
                       "puntuar_dias_activa": 3.0}   # de la 0080


def test_las_tablas_nuevas_son_solo_del_sistema(motor_app, motor_migrador, bd_limpia):
    with sesion_sistema(motor_app) as s:
        s.execute(text("insert into exclusiones_ingesta (dominio, motivo) values ('x.es', 'lo piden')"))
        s.execute(text("update ajustes_sistema set valor = 2 where clave = 'tope_ingesta_usd'"))
    with motor_migrador.begin() as c:
        u = c.execute(text("insert into usuarias (google_sub) values ('a') returning id")).scalar_one()
    with sesion_de(motor_app, u) as s:
        for tabla in TABLAS:
            # De los ajustes, ella solo lee los cuatro del gasto por usuaria (spec 017).
            filtro = " where clave like 'tope%'" if tabla == "ajustes_sistema" else ""
            assert s.execute(text(f"select count(*) from {tabla}{filtro}")).scalar_one() == 0
