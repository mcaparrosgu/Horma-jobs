"""017, T02 (RF-17.1, 17.3, 17.5, 17.27): tablas del gasto por usuaria. Base real."""
import importlib

import pytest
from alembic import command
from alembic.config import Config
from conftest import RAIZ
from sqlalchemy import text

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
from horma.web.db import sesion_de, sesion_sistema
from horma.web.privacidad import registro

pytestmark = pytest.mark.bd


def _usuaria(motor, sub):
    with motor.begin() as c:
        return c.execute(text("insert into usuarias (google_sub) values (:s) returning id"), {"s": sub}).scalar_one()


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def test_valores_de_fabrica(motor_migrador, bd_limpia):
    filas = _sql(motor_migrador, "select clave, candidaturas_periodo, tope_periodo_usd, tope_dia_usd, "
                                 "tope_dia_paquete_usd, puntuar_dia_usd from planes order by clave")
    assert [(f[0], *map(float, f[1:])) for f in filas] == [
        ("gratuito", 0, 0.30, 0.30, 0.50, 0), ("pase", 20, 8, 2, 2, 0.10)]
    ajustes = dict(_sql(motor_migrador, "select clave, valor from ajustes_sistema"))
    assert [float(ajustes[k]) for k in
            ("pase_dias", "paquete_candidaturas", "paquete_usd", "gratuito_puntuar")] == [30, 5, 1.2, 10]


def test_una_usuaria_nueva_queda_en_el_gratuito_con_el_mes_de_madrid(motor_app, motor_migrador, bd_limpia,
                                                                     sin_pase_de_prueba):
    ana = _usuaria(motor_migrador, "ana")
    with sesion_de(motor_app, ana) as s:
        f = s.execute(text("select plan, desde at time zone 'Europe/Madrid', hasta at time zone 'Europe/Madrid' "
                           "from periodo_usuaria(:u, timestamptz '2026-12-31 23:30+00')"), {"u": ana}).one()
    assert (f[0], str(f[1]), str(f[2])) == ("gratuito", "2027-01-01 00:00:00", "2027-02-01 00:00:00")


def test_la_cuenta_que_ya_existia_recibe_un_pase_y_su_candidatura_preparada_ya_cuenta(bd_migrada, motor_migrador,
                                                                                      bd_limpia, sin_pase_de_prueba):
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0065")
    try:
        ana = _usuaria(motor_migrador, "ana")
    finally:
        command.upgrade(cfg, "head")
    assert _sql(motor_migrador, "select usuaria_id, origen, hasta - desde = interval '30 days' from pases") == [
        (ana, "migracion", True)]


def test_pases_paquetes_y_consumo_son_de_su_duena(motor_app, motor_migrador, bd_limpia):
    assert {"pases", "paquetes", "consumo"} <= registro.NOMBRES
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    _sql(motor_migrador, "insert into paquetes (usuaria_id, candidaturas, origen) values (:u, 5, 'compra')", u=ana)
    _sql(motor_migrador, "insert into consumo (usuaria_id, periodo_desde, de_paquete) values (:u, now(), 2)", u=ana)
    for usuaria, filas, saldo in ((ana, 1, 3), (eva, 0, 0)):
        with sesion_de(motor_app, usuaria) as s:
            assert s.execute(text("select count(*) from paquetes")).scalar_one() == filas
            assert s.execute(text("select count(*) from consumo")).scalar_one() == filas
            assert s.execute(text("select count(*) from pases where usuaria_id = :u"), {"u": ana}).scalar_one() == filas
            assert s.execute(text("select saldo_paquete(:u)"), {"u": ana}).scalar_one() == saldo


def test_el_gasto_del_periodo_suma_desde_su_inicio_tambien_sus_ofertas_propias(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador, "ana")
    oferta = _sql(motor_migrador, "insert into ofertas (usuaria_id, texto_crudo) values (:u, 'x') returning id",
                  u=ana)[0][0]
    catalogo = _sql(motor_migrador, "insert into ofertas (usuaria_id, texto_crudo) values (null, 'y') "
                                    "returning id")[0][0]
    alta = ("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, coste_acumulado, creada_en, sola) "
            "values (:u, :t, :e, 1, :c, now() - make_interval(days => :d), :s)")
    for u, t, e, c, d, sola in ((ana, "recomendar", 1, 0.10, 0, True), (ana, "candidatura", 1, 0.20, 3, False),
                                (None, "procesar_oferta", oferta, 0.05, 0, False),
                                (None, "procesar_oferta", catalogo, 9.0, 0, False),
                                (ana, "perfilar", 1, 5.0, 40, False)):
        _sql(motor_migrador, alta, u=u, t=t, e=e, c=c, d=d, s=sola)
    with sesion_de(motor_app, ana) as s:
        periodo = s.execute(text("select gasto_periodo_usuaria(:u, now() - interval '10 days')"), {"u": ana})
        assert float(periodo.scalar_one()) == pytest.approx(0.35)
        assert float(s.execute(text("select gasto_sola_hoy(:u)"), {"u": ana}).scalar_one()) == pytest.approx(0.10)


def test_el_uso_por_usuaria_no_devuelve_identificadores(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador, "ana-sub-inventado")
    _sql(motor_migrador, "insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, coste_acumulado) "
                         "values (:u, 'candidatura', 4321, 1, 0.2)", u=ana)
    with sesion_sistema(motor_app) as s:
        uso = s.execute(text("select uso_por_usuaria()")).scalar_one()
    assert uso["activas_mes"] == 1 and uso["gasto_hoy"]["pase"]["media"] == pytest.approx(0.2)
    assert not any(clave in str(uso) for clave in ("usuaria_id", "ana-sub-inventado", "4321"))
    with sesion_de(motor_app, ana) as s:
        assert s.execute(text("select uso_por_usuaria()")).scalar_one() is None


def test_la_usuaria_lee_los_planes_pero_no_los_cambia_ni_ve_los_codigos(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador, "ana")
    _sql(motor_migrador, "insert into codigos_pase (codigo) values ('ABCDEFGHJKMN')")
    with sesion_de(motor_app, ana) as s:
        assert s.execute(text("update planes set tope_dia_usd = 99")).rowcount == 0
        assert s.execute(text("select count(*) from planes")).scalar_one() == 2
        assert s.execute(text("select count(*) from codigos_pase")).scalar_one() == 0
        assert s.execute(text("select valor from ajustes_sistema where clave = 'pase_dias'")).scalar_one() == 30
        assert s.execute(text("select count(*) from ajustes_sistema where clave = 'tope_ingesta_usd'")).scalar_one() == 0


def test_la_0064_va_tras_la_0065_y_no_borra_los_tipos_de_alerta_del_buzon():
    m = importlib.import_module("horma.web.migrations.versions.0064_s17_gasto")
    assert (m.revision, m.down_revision) == ("0064", "0065")
    for tipo in ("envio_buzon", "envio_limite", "envio_rebote"):
        assert f"'{tipo}'" in m.ALERTAS
