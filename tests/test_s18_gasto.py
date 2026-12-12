"""Spec 018 · T08 (RF-18.7): el gasto queda registrado aunque el proveedor falle, se corte el proceso o falle el
guardado, y el presupuesto del día lo ven todas las tareas de la dueña. Base real; proveedor simulado."""
# ruff: noqa: E501 - nombres de test largos y datos inventados
import json

import pytest
from conftest import respuesta_analizador
from sqlalchemy import text

from horma.config import ajustes
from horma.llm.proveedor import Respuesta
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from horma.web.queue import worker
from horma.web.services import ofertas as servicio
from horma.web.services import presupuesto

pytestmark = pytest.mark.bd

TEXTO = ("Se busca camarera en Bar La Marina, Valencia.\nContrato indefinido, presencial.\n"
         "Salario: entre 16000 y 18000 euros brutos anuales.\nSe requiere inglés.\n"
         "Publicada el 2026-11-03.")
BUENA = {"titulo": "Camarera", "empresa": "Bar La Marina", "ubicacion": "Valencia",
         "remoto": False, "contrato": "indefinido", "fecha_publicacion": "2026-11-03",
         "salario": {"minimo": 16000, "maximo": 18000, "moneda": "EUR"}, "idiomas": ["inglés"]}
AUDITOR = {"generica": False, "fraude": False}
TAX = {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "sin_especificar"}
ANALISIS = respuesta_analizador(BUENA, AUDITOR, TAX)


def _oferta(motor, texto=TEXTO, usuaria_id=None):
    return servicio.recibir(motor, texto, usuaria_id=usuaria_id)["id"]


def _usuaria(motor, sub):
    with motor.begin() as c:
        return c.execute(text("insert into usuarias (google_sub) values (:s) returning id"), {"s": sub}).scalar_one()


def _llamadas(motor_migrador):
    """Lo lee el rol propietario: la app no puede leer `llm_llamadas` (RF-15.24)."""
    with motor_migrador.begin() as c:
        return [tuple(f) for f in c.execute(text("select resultado, coste from llm_llamadas order by id")).all()]


def _tareas(motor):
    with sesion_sistema(motor) as s:
        return [tuple(f) for f in s.execute(text("select estado, coste_acumulado, motivo_error from tareas order by id")).all()]


def test_un_error_del_proveedor_que_no_es_de_tiempo_ni_de_conexion_queda_registrado(motor_app, motor_migrador, bd_limpia):
    _oferta(motor_app)
    worker.procesar_una(motor_app, ProveedorSimulado([RuntimeError("500 del proveedor")]), resolver=None)
    assert [r for r, _ in _llamadas(motor_migrador)] == ["error"]


def test_si_se_corta_el_proceso_el_gasto_ya_hecho_queda_escrito(motor_app, motor_migrador, bd_limpia):
    _oferta(motor_app)
    with pytest.raises(KeyboardInterrupt):   # se corta en el reintento: el primer intento ya está pagado
        worker.procesar_una(motor_app, ProveedorSimulado([{"mal": 1}, KeyboardInterrupt()]), resolver=None)
    (resultado, pagado), = _llamadas(motor_migrador)
    (_, coste, _), = _tareas(motor_app)
    assert resultado == "error" and pagado > 0 and float(coste) == pytest.approx(float(pagado))


def test_un_fallo_al_guardar_deja_la_tarea_en_error_con_su_gasto_y_el_worker_sigue(monkeypatch, motor_app, motor_migrador, bd_limpia):
    _oferta(motor_app)
    _oferta(motor_app, TEXTO + " (otra)")
    manejador = worker.MANEJADORES["procesar_oferta"]
    original, veces = manejador.guardar, []

    def guardar(s, tarea, estado):
        veces.append(1)
        if len(veces) == 1:
            raise RuntimeError("se cayó la conexión")
        return original(s, tarea, estado)

    monkeypatch.setattr(manejador, "guardar", guardar)
    p = ProveedorSimulado([ANALISIS, ANALISIS])
    assert worker.procesar_una(motor_app, p, resolver=None) == "error"
    assert worker.procesar_una(motor_app, p, resolver=None) == "hecha"
    (e1, c1, m1), (e2, _, _) = _tareas(motor_app)
    assert (e1, e2) == ("error", "hecha") and float(c1) > 0 and "guardar" in m1
    assert len(_llamadas(motor_migrador)) == 2


# --- presupuesto del día --------------------------------------------------------------------------------
class Caro:
    """Cada llamada cuesta `usd`: devuelve las respuestas buenas con los tokens justos."""

    def __init__(self, usd, respuestas):
        self.llamadas, self._r = [], list(respuestas)
        self._tokens = int(usd * 1_000_000 / ajustes().precio_pequeno[1])

    def generar(self, **kw):
        self.llamadas.append(kw)
        return Respuesta(texto=json.dumps(self._r.pop(0)), tokens_entrada=0, tokens_salida=self._tokens)


def test_dos_tareas_seguidas_de_la_misma_usuaria_la_segunda_ve_lo_gastado_por_la_primera(monkeypatch, motor_app, motor_migrador, bd_limpia):
    monkeypatch.setattr(ajustes(), "presupuesto_diario_usd", 0.05)
    ana = _usuaria(motor_migrador, "ana")
    _oferta(motor_app, usuaria_id=ana)
    _oferta(motor_app, TEXTO + " (otra)", usuaria_id=ana)
    primero = Caro(0.06, [ANALISIS])
    assert worker.procesar_una(motor_app, primero, resolver=None) == "error"  # 0,06: pasa el tope por una llamada
    segundo = Caro(0.06, [ANALISIS])
    assert worker.procesar_una(motor_app, segundo, resolver=None) == "error"
    assert segundo.llamadas == []  # sin presupuesto al empezar, ni se llama al modelo
    assert _tareas(motor_app)[1][2] == presupuesto.TEXTO
    gasto = sum(float(c) for _, c in _llamadas(motor_migrador))
    assert 0.05 <= gasto <= 0.06 + 1e-6


def test_cada_usuaria_con_su_tope_lo_de_una_no_frena_a_la_otra(monkeypatch, motor_app, motor_migrador, bd_limpia):
    monkeypatch.setattr(ajustes(), "presupuesto_diario_usd", 0.05)
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    _oferta(motor_app, usuaria_id=ana)
    _oferta(motor_app, TEXTO + " (de Eva)", usuaria_id=eva)
    assert worker.procesar_una(motor_app, Caro(0.06, [ANALISIS]), resolver=None) == "error"
    barata = ProveedorSimulado([ANALISIS])
    assert worker.procesar_una(motor_app, barata, resolver=None) == "hecha"  # la de Eva sigue con todo su día


def test_sin_presupuesto_al_empezar_no_llama_al_modelo_y_termina_con_el_texto_de_rf_10_9c(monkeypatch, motor_app, motor_migrador, bd_limpia):
    ana = _usuaria(motor_migrador, "ana")
    _oferta(motor_app, usuaria_id=ana)
    monkeypatch.setattr(ajustes(), "presupuesto_diario_usd", 0.0)
    p = ProveedorSimulado([ANALISIS])
    assert worker.procesar_una(motor_app, p, resolver=None) == "error"
    assert p.llamadas == [] and _tareas(motor_app)[0][2] == presupuesto.TEXTO
