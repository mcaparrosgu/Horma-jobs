"""Spec 014 · caché de prompt de 1 hora en los lotes (D-247; RF-14.18). Cliente simulado: sin red ni gasto."""
import json
from types import SimpleNamespace

import pytest

from horma.agents.analizador_oferta.agent import AnalizadorOferta
from horma.agents.analizador_oferta.schemas import TextoOferta
from horma.llm import gateway, lotes, metricas
from horma.llm.anthropic_proveedor import LotesAnthropic, _parametros
from horma.llm.proveedor import Respuesta


class _Lotes:
    def __init__(self, resultados=()):
        self.pedidas, self.resultados = [], list(resultados)

    def create(self, requests):
        self.pedidas = requests
        return SimpleNamespace(id="lote-1")

    def retrieve(self, lote_id):
        return SimpleNamespace(processing_status="ended")

    def results(self, lote_id):
        return self.resultados


@pytest.fixture
def cliente(monkeypatch):
    c = LotesAnthropic("clave-falsa")
    c._lotes = _Lotes()
    return c


def _peticiones(n):
    return [lotes.peticion(AnalizadorOferta, TextoOferta(texto=f"Oferta {i}\nTexto.", fuente="f"), str(i))
            for i in range(n)]


def test_todas_las_peticiones_de_un_lote_marcan_igual_la_parte_fija(cliente):
    cliente.enviar(_peticiones(3))
    pedidas = [r["params"] for r in cliente._lotes.pedidas]
    marca = {"type": "ephemeral", "ttl": "1h"}
    assert len(pedidas) == 3
    assert all(p["system"][-1]["cache_control"] == marca for p in pedidas)
    fijas = {json.dumps([p["system"], p["tools"]], sort_keys=True) for p in pedidas}
    assert len(fijas) == 1  # la misma parte fija
    assert len({p["messages"][0]["content"] for p in pedidas}) == 3  # lo que cambia va después de la marca


def test_la_llamada_normal_no_lleva_marca():
    p = _parametros("m", "sistema", "usuario", {"type": "object"})
    assert isinstance(p["system"], str) and "cache_control" not in json.dumps(p)


def test_recoger_cuenta_lo_leido_y_lo_escrito_en_la_cache(cliente):
    uso = SimpleNamespace(input_tokens=120, output_tokens=400, cache_read_input_tokens=3000,
                          cache_creation_input_tokens=500)
    mensaje = SimpleNamespace(content=[SimpleNamespace(type="tool_use", input={"a": 1})], usage=uso)
    cliente._lotes = _Lotes([SimpleNamespace(custom_id="0", result=SimpleNamespace(type="succeeded",
                                                                                   message=mensaje))])
    r = cliente.recoger("lote-1")["0"]
    assert (r.tokens_entrada, r.tokens_salida, r.tokens_cache_lectura, r.tokens_cache_escritura) == (
        120, 400, 3000, 500)


def test_el_coste_registrado_cuenta_las_lecturas_de_cache_a_su_precio():
    class Proveedor:
        def generar(self, **kw):
            return Respuesta(json.dumps({"x": 1}), 100, 50, factor=lotes.DESCUENTO,
                             tokens_cache_lectura=3000, tokens_cache_escritura=500)

    from pydantic import BaseModel

    class Salida(BaseModel):
        x: int

    with metricas.capturar() as llamadas:
        gateway.completar(agente="a", prompt="p", entrada=TextoOferta(texto="t"), esquema_salida=Salida,
                          proveedor=Proveedor())
    p_in, p_out = lotes.precios("pequeno")
    esperado = (100 * p_in + 3000 * p_in * 0.1 + 500 * p_in * 2.0 + 50 * p_out) * lotes.DESCUENTO / 1_000_000
    assert llamadas[0].coste == pytest.approx(esperado, abs=1e-6)
    assert llamadas[0].tokens_entrada == 3600  # se cuentan también los tokens de la caché
