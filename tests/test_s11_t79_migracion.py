"""Spec 010 · T79 (RF-10.19d y 10.19g): la migración 0066 borra las cuatro tablas de puntos de control y vacía
los PDF guardados al aprobar y sus copias en los envíos sin salir."""
import sys
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

pytestmark = pytest.mark.bd
RAIZ = Path(__file__).resolve().parent.parent
TABLAS = {"checkpoints", "checkpoint_blobs", "checkpoint_writes", "checkpoint_migrations"}


def _cfg(urls):
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", urls[1])
    return cfg


def _tablas(motor):
    with motor.connect() as c:
        return {r[0] for r in c.execute(text(
            "select table_name from information_schema.tables where table_schema = 'public'"))}


def test_una_base_de_cero_llega_al_final_sin_la_libreria_y_sin_las_tablas(urls_bd, bd_migrada,
                                                                          motor_migrador, monkeypatch):
    for modulo in [m for m in sys.modules if m.startswith("lang" + "graph")]:
        monkeypatch.delitem(sys.modules, modulo)
    monkeypatch.setitem(sys.modules, "lang" + "graph", None)   # importarla daría error
    propietario = create_engine(urls_bd[1], isolation_level="AUTOCOMMIT")
    with propietario.connect() as c:
        c.execute(text("DROP SCHEMA public CASCADE"))
        c.execute(text("CREATE SCHEMA public AUTHORIZATION horma_migrador"))
        c.execute(text("GRANT USAGE ON SCHEMA public TO horma_app"))
    propietario.dispose()
    command.upgrade(_cfg(bd_migrada), "head")
    assert not TABLAS & _tablas(motor_migrador)


def test_bajar_a_la_0053_y_volver_a_subir(bd_migrada, motor_migrador):
    command.downgrade(_cfg(bd_migrada), "0053")
    assert TABLAS <= _tablas(motor_migrador)
    command.upgrade(_cfg(bd_migrada), "head")
    assert not TABLAS & _tablas(motor_migrador)


def _candidatura_con_envio(c, usuaria, estado):
    oferta = c.execute(text("insert into ofertas (texto_crudo, estado) values (:t, 'procesada') "
                            "returning id"), {"t": estado}).scalar_one()
    cid = c.execute(text("insert into candidaturas (usuaria_id, oferta_id, cv_pdf, carta_pdf, entregada_en) "
                         "values (:u, :o, :p, :p, now()) returning id"),
                    {"u": usuaria, "o": oferta, "p": b"%PDF-viejo"}).scalar_one()
    c.execute(text("insert into envios (usuaria_id, candidatura_id, origen, estado, cv_pdf, carta_pdf) "
                   "values (:u, :c, 'por_mi', :e, :p, :p)"),
              {"u": usuaria, "c": cid, "e": estado, "p": b"%PDF-viejo"})


def test_con_datos_vacia_los_pdf_y_respeta_los_envios_que_salieron(bd_migrada, motor_migrador, bd_limpia):
    cfg = _cfg(bd_migrada)
    command.downgrade(cfg, "0064")
    try:
        assert TABLAS <= _tablas(motor_migrador)
        with motor_migrador.begin() as c:
            # lo que dejaba la 0054: RLS por hilo, y permisos para la app
            assert c.execute(text("select count(*) from pg_policies where policyname = 'por_hilo'")
                             ).scalar_one() == 3
            assert c.execute(text("select has_table_privilege('horma_app', 'checkpoint_blobs', 'insert')")
                             ).scalar_one()
            c.execute(text("insert into checkpoint_blobs (thread_id, channel, version, type, blob) "
                           "values ('candidatura-1', 'cv_contenido', '1', 'msgpack', :b)"), {"b": b"mi CV"})
            usuaria = c.execute(text("insert into usuarias (google_sub) values ('p') returning id")
                                ).scalar_one()
            for estado in ("preparando", "en_tanda", "pendiente_de_ti", "enviala_tu", "cancelada", "fallida",
                           "enviada", "sin_confirmar"):
                _candidatura_con_envio(c, usuaria, estado)
    finally:
        command.upgrade(cfg, "head")
    assert not TABLAS & _tablas(motor_migrador)
    with motor_migrador.connect() as c:
        assert c.execute(text("select count(*) from candidaturas where cv_pdf is not null "
                              "or carta_pdf is not null")).scalar_one() == 0
        assert c.execute(text("select count(*) from candidaturas where entregada_en is not null")
                         ).scalar_one() == 8   # siguen aprobadas y entregadas: solo se rehace el archivo
        con_copia = c.execute(text("select estado from envios where cv_pdf is not null "
                                   "and carta_pdf is not null")).scalars()
        assert sorted(con_copia) == ["enviada", "sin_confirmar"]
