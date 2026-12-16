"""017, T03 (RF-17.1c, 17.4 a 17.8, 17.28): un solo cálculo del margen, al encolar y al empezar. Base real y
proveedor simulado."""
import json
from datetime import date, timedelta

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import pytest
from conftest import respuesta_analizador
from sqlalchemy import text

from horma.config import ajustes
from horma.llm.proveedor import Respuesta
from horma.web.db import sesion_de
from horma.web.queue import cola, worker
from horma.web.services import ofertas as servicio_ofertas
from horma.web.services import presupuesto

pytestmark = pytest.mark.bd


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _usuaria(motor, sub="ana"):
    return _sql(motor, "insert into usuarias (google_sub) values (:s) returning id", s=sub)[0][0]


def _pase(motor, u, desde="now() - interval '1 minute'", hasta="now() + interval '30 days'"):
    _sql(motor, f"insert into pases (usuaria_id, desde, hasta, origen) values (:u, {desde}, {hasta}, 'codigo')", u=u)


def _gasto(motor, u, usd, hace_dias=0, sola=False):
    _sql(motor, "insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, coste_acumulado, creada_en, sola, "
                "estado) values (:u, 'perfilar', 1, 1, :c, now() - make_interval(days => :d), :s, 'hecha')",
         u=u, c=usd, d=hace_dias, s=sola)


def _plan(motor, clave, **valores):
    for columna, valor in valores.items():
        _sql(motor, f"update planes set {columna} = :v where clave = :c", v=valor, c=clave)


def _margen(motor_app, u, tipo="recomendar", **mas):
    with sesion_de(motor_app, u) as s:
        return presupuesto.margen(s, u, tipo, **mas)


def _hoy(motor):
    return _sql(motor, "select (now() at time zone 'Europe/Madrid')::date")[0][0]


def test_el_menor_de_lo_que_queda_del_dia_y_del_periodo_en_los_dos_planes(motor_app, motor_migrador, bd_limpia,
                                                                          sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    _gasto(motor_migrador, ana, 0.05)
    assert _margen(motor_app, ana).usd == pytest.approx(0.25)  # gratuito: 0,30 al día y al mes
    _pase(motor_migrador, ana)
    assert _margen(motor_app, ana).usd == pytest.approx(1.95)  # pase: 2 al día
    _plan(motor_migrador, "pase", tope_periodo_usd=0.08)
    assert _margen(motor_app, ana).usd == pytest.approx(0.03)


def test_el_motivo_y_la_fecha_en_que_vuelve(motor_app, motor_migrador, bd_limpia, sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    _pase(motor_migrador, ana, hasta="timestamptz '2099-01-07 12:00+01'")
    _gasto(motor_migrador, ana, 2.0)
    dia = _margen(motor_app, ana)
    assert (dia.usd, dia.motivo, dia.vuelve) == (0, "dia", _hoy(motor_migrador) + timedelta(days=1))
    _plan(motor_migrador, "pase", tope_periodo_usd=1.0)
    periodo = _margen(motor_app, ana)
    assert (periodo.motivo, periodo.vuelve) == ("periodo", date(2099, 1, 7))
    assert presupuesto.mensaje(periodo) == ("Con tu pase ya hemos trabajado todo lo posible para ti. Tu pase acaba "
                                            "el 7 de enero. Todo lo que has hecho sigue aquí.")


def test_a_las_00_de_madrid_vuelve_el_dia(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    _gasto(motor_migrador, ana, 2.0, hace_dias=1)
    assert _margen(motor_app, ana).usd == pytest.approx(2.0)


def test_al_acabar_el_pase_vuelve_al_gratuito_y_uno_encadenado_empieza_despues(motor_app, motor_migrador, bd_limpia,
                                                                             sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    _pase(motor_migrador, ana, desde="now() - interval '30 days'", hasta="now() - interval '1 second'")
    assert _margen(motor_app, ana).plan == "gratuito"
    _pase(motor_migrador, ana, desde="now() + interval '1 day'", hasta="now() + interval '31 days'")
    assert _margen(motor_app, ana).plan == "gratuito"  # el encadenado aún no ha empezado


def test_cada_candidatura_de_paquete_sube_el_periodo_0_24_y_el_dia_del_gratuito_es_0_50(motor_app, motor_migrador,
                                                                                        bd_limpia, sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    _plan(motor_migrador, "gratuito", tope_dia_paquete_usd=9)
    _sql(motor_migrador, "insert into paquetes (usuaria_id, candidaturas, origen) values (:u, 5, 'compra')", u=ana)
    assert _margen(motor_app, ana).usd == pytest.approx(0.30 + 5 * 0.24)
    with sesion_de(motor_app, ana) as s:
        s.execute(text("insert into consumo (usuaria_id, periodo_desde, de_paquete) select :u, desde, 2 "
                       "from periodo_usuaria(:u, now())"), {"u": ana})
    assert _margen(motor_app, ana).usd == pytest.approx(0.30 + 5 * 0.24)  # 3 que quedan y 2 gastadas
    _plan(motor_migrador, "gratuito", tope_dia_paquete_usd=0.50)
    assert _margen(motor_app, ana).usd == pytest.approx(0.50)


def test_lo_que_hace_sola_tiene_su_tope_solo_con_pase(motor_app, motor_migrador, bd_limpia, sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    _gasto(motor_migrador, ana, 0.08, sola=True)
    assert _margen(motor_app, ana, sola=True).usd == pytest.approx(0.22)  # gratuito: sin tope propio
    _pase(motor_migrador, ana)
    assert _margen(motor_app, ana, sola=True).usd == pytest.approx(0.02)
    assert _margen(motor_app, ana).usd == pytest.approx(1.92)  # lo que pide ella no gasta de él
    _gasto(motor_migrador, ana, 0.02, sola=True)
    assert _margen(motor_app, ana, sola=True).motivo == "sola"


def test_encolar_pone_de_tope_el_margen_y_marca_lo_que_hace_sola(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    with sesion_de(motor_app, ana) as s:
        presupuesto.encolar(s, ana, "recomendar", 1, 5.0, 3, sola=True)
    assert _sql(motor_migrador, "select tope_coste::float, sola from tareas") == [(0.10, True)]
    _gasto(motor_migrador, ana, 2.0)
    with pytest.raises(presupuesto.SinPresupuesto) as e, sesion_de(motor_app, ana) as s:
        presupuesto.encolar(s, ana, "recomendar", 1, 5.0, 3)
    assert e.value.motivo == "dia" and str(e.value) == presupuesto.TEXTO


def test_un_cambio_en_planes_vale_en_la_tarea_que_ya_estaba_en_cola(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    oferta = _oferta(motor_app, ana, "Se busca camarera en Bar La Marina, Valencia.")
    _plan(motor_migrador, "pase", tope_dia_usd=0)
    proveedor = Caro(0.02)
    assert worker.procesar_una(motor_app, proveedor, resolver=None) == "error" and proveedor.llamadas == 0
    assert oferta


def _oferta(motor, usuaria, texto):
    return servicio_ofertas.recibir(motor, texto, usuaria_id=usuaria)["id"]


ANALISIS = respuesta_analizador(
    {"titulo": "Camarera", "empresa": "Bar La Marina", "ubicacion": "Valencia"},
    {"generica": False, "fraude": False},
    {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "sin_especificar"})


class Caro:
    """Cada llamada cuesta `usd`; la respuesta es la buena del analizador de una sola llamada (RF-10.20)."""

    def __init__(self, usd):
        self.llamadas = 0
        self._tokens = int(usd * 1_000_000 / ajustes().precio_pequeno[1])

    def generar(self, **kw):
        self.llamadas += 1
        return Respuesta(texto=json.dumps(ANALISIS), tokens_entrada=0, tokens_salida=self._tokens)


@pytest.mark.parametrize("tope", ["tope_dia_usd", "tope_periodo_usd"])
@pytest.mark.parametrize("plan", ["gratuito", "pase"])
def test_ninguna_tarea_pasa_un_tope_en_mas_de_una_llamada(motor_app, motor_migrador, bd_limpia, plan, tope,
                                                          sin_pase_de_prueba):
    ana = _usuaria(motor_migrador)
    if plan == "pase":
        _pase(motor_migrador, ana)
    _plan(motor_migrador, plan, **{tope: 0.05})
    for n in range(4):
        _sql(motor_migrador, "update tareas set estado = 'hecha' where estado = 'pendiente'")
        try:
            _oferta(motor_app, ana, f"Se busca camarera número {n} en Bar La Marina, Valencia.")
        except presupuesto.SinPresupuesto:
            pass
        worker.procesar_una(motor_app, Caro(0.02), resolver=None)
    gasto = float(_sql(motor_migrador, "select coalesce(sum(coste), 0) from llm_llamadas")[0][0])
    assert gasto <= 0.05 + 0.02 + 1e-6


def test_con_dos_workers_la_misma_usuaria_no_tiene_dos_tareas_a_la_vez(motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador)
    with sesion_de(motor_app, ana) as s:
        presupuesto.encolar(s, ana, "recomendar", 1, 1.0, 3)
        presupuesto.encolar(s, ana, "puntuar_una", 2, 1.0, 3)
    assert cola.reclamar(motor_app) and cola.reclamar(motor_app) is None
