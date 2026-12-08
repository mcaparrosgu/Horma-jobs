"""Spec 014 · T23 (RF-14.17, 14.18): el analizador de la ingesta va por lotes, dentro del tope diario. Modelo
y
API de lotes simulados: sin red y sin gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import json

import pytest
from sqlalchemy import text

from horma.llm import lotes
from horma.llm.proveedor import Respuesta
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from horma.web.queue import lotes as tarea
from horma.web.services import ofertas as servicio

pytestmark = [pytest.mark.bd, pytest.mark.lotes]

ANALISIS = {"oferta": {"titulo": "Dependiente", "empresa": "Acme"}, "generica": False, "fraude": False,
            "taxonomia": {"sector": "tecnologia", "familia": "desarrollo_software", "nivel": "junior"}}


class Lotes:
    def __init__(self, salida=ANALISIS):
        self.salida, self.enviados, self.terminados = salida, [], True

    def enviar(self, peticiones):
        self.enviados.append(peticiones)
        return f"lote-{len(self.enviados)}"

    def recoger(self, lote_id):
        if not self.terminados:
            return None
        peticiones = self.enviados[int(lote_id.split("-")[1]) - 1]
        return {p["id"]: Respuesta(json.dumps(self.salida), 1000, 400) for p in peticiones}


@pytest.fixture
def catalogo(motor_app, bd_limpia, monkeypatch):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true where nombre='arbeitnow'"))
    return [servicio.recibir(motor_app, f"Dependiente {i}\nTienda en Madrid.", fuente="arbeitnow",
                             id_externo=str(i))["id"] for i in range(3)]


def _estados(motor):
    with sesion_sistema(motor) as s:
        return [tuple(f) for f in s.execute(text("select estado, analisis from ofertas order by id"))]


def _tope(motor, usd):
    with sesion_sistema(motor) as s:
        s.execute(text("update ajustes_sistema set valor=:v where clave='tope_ingesta_usd'"), {"v": usd})


def test_una_oferta_del_catalogo_no_crea_tarea(motor_app, catalogo):
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from tareas")).scalar_one() == 0


def test_solo_se_manda_lo_que_cabe_en_el_tope(motor_app, catalogo):
    api = Lotes()
    api.terminados = False
    _tope(motor_app, 1.5 * lotes.estimar(tarea.peticiones(motor_app, 1)[0]))
    assert tarea.avanzar(motor_app, api)["enviadas"] == 1
    assert tarea.avanzar(motor_app, api)["enviadas"] == 0  # lo que está en camino también cuenta
    assert [a for _, a in _estados(motor_app)].count("pendiente") == 2
    _tope(motor_app, 3)
    assert tarea.avanzar(motor_app, api)["enviadas"] == 2


def test_al_volver_el_lote_se_guardan_y_se_registra_cada_llamada_a_mitad_de_precio(
        motor_app, motor_migrador, catalogo):
    api = Lotes()
    tarea.avanzar(motor_app, api)
    assert tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))["analizadas"] == 3
    assert _estados(motor_app) == [("procesada", "hecho")] * 3
    with motor_migrador.begin() as c:   # la app no lee `llm_llamadas` (RF-15.24)
        filas = c.execute(text("select agente, coste::float, tarea_id from llm_llamadas")).all()
    entero = (1000 * lotes.precios("pequeno")[0] + 400 * lotes.precios("pequeno")[1]) / 1_000_000
    assert len(filas) == 3
    assert all(a == "analizador-oferta" and t is None and c == pytest.approx(entero / 2, abs=1e-6)
               for a, c, t in filas)


def test_una_salida_invalida_va_por_una_llamada_normal(motor_app, catalogo):
    api = Lotes(salida={"mal": 1})
    tarea.avanzar(motor_app, api)
    proveedor = ProveedorSimulado([ANALISIS] * 3)
    tarea.avanzar(motor_app, api, proveedor=proveedor)
    assert len(proveedor.llamadas) == 3 and _estados(motor_app) == [("procesada", "hecho")] * 3


def test_un_lote_sin_volver_en_24_horas_devuelve_sus_ofertas_a_la_cola(motor_app, motor_migrador, catalogo):
    api = Lotes()
    api.terminados = False
    tarea.avanzar(motor_app, api)
    _tope(motor_app, 0)  # para ver la devolución sin que se reenvíen
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set lote_enviado_en = now() - interval '25 hours'"))
    assert tarea.avanzar(motor_app, api)["devueltas"] == 3
    assert [a for _, a in _estados(motor_app)] == ["pendiente"] * 3


def test_al_llegar_al_tope_se_espera_al_dia_siguiente(motor_app, motor_migrador, catalogo):
    with motor_migrador.begin() as c:
        c.execute(text("insert into llm_llamadas (agente, modelo, tokens_entrada, tokens_salida, coste, "
                       "latencia_ms, resultado) values ('analizador-oferta', 'm', 1, 1, 3, 1, 'ok')"))
    api = Lotes()
    assert tarea.avanzar(motor_app, api)["enviadas"] == 0 and api.enviados == []
    with motor_migrador.begin() as c:
        c.execute(text("update llm_llamadas set creada_en = now() - interval '2 days'"))
    assert tarea.avanzar(motor_app, api)["enviadas"] == 3
