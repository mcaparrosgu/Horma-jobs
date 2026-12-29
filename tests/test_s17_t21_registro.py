"""Spec 017, bloque X, T21 (RF-17.48): cada llamada guarda sus tokens de pensamiento y, en el `matcher`, las
ofertas que llevaba. Solo números: nada del usuario (RT-06). Sin Postgres: el guardado en la base va en
`test_s17_t21_registro_bd.py`."""
import json
from types import SimpleNamespace

from pydantic import BaseModel

from horma.agents.matcher.agent import Matcher
from horma.agents.matcher.schemas import EntradaMatcher
from horma.llm import gateway, lotes, metricas
from horma.llm.anthropic_proveedor import LotesAnthropic, _respuesta
from horma.llm.proveedor import Respuesta


class Entrada(BaseModel):
    texto: str


class Salida(BaseModel):
    x: int


def _mensaje(output_tokens=1500, detalles=None):
    uso = SimpleNamespace(input_tokens=100, output_tokens=output_tokens)
    if detalles is not None:
        uso.output_tokens_details = detalles
    return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input={"x": 1})], usage=uso)


def test_una_respuesta_con_700_de_1500_tokens_de_pensamiento_guarda_los_dos():
    r = _respuesta(_mensaje(1500, SimpleNamespace(thinking_tokens=700)))
    assert (r.tokens_salida, r.tokens_pensamiento) == (1500, 700)


def test_sin_desglose_el_pensamiento_es_nulo_y_no_cero():
    assert _respuesta(_mensaje(1500)).tokens_pensamiento is None
    assert _respuesta(_mensaje(1500, SimpleNamespace(thinking_tokens=None))).tokens_pensamiento is None


def _completar(respuestas, ya=None, **kw):
    class Proveedor:
        def __init__(self):
            self.cola = list(respuestas)

        def generar(self, **_):
            return self.cola.pop(0)

    metricas.vaciar()
    with metricas.capturar() as llamadas:
        gateway.completar(agente="a", prompt="p", entrada=Entrada(texto="t"), esquema_salida=Salida,
                          proveedor=lotes.YaRespondida(ya, Proveedor()) if ya else Proveedor(),
                          dormir=lambda s: None, **kw)
    return llamadas[0]


def test_la_llamada_registrada_lleva_el_pensamiento_y_las_ofertas():
    ll = _completar([Respuesta(json.dumps({"x": 1}), 100, 1500, tokens_pensamiento=700)], unidades=10)
    assert (ll.tokens_pensamiento, ll.ofertas) == (700, 10)


def test_sin_desglose_ni_unidades_las_dos_son_nulas():
    ll = _completar([Respuesta(json.dumps({"x": 1}), 100, 1500)])
    assert (ll.tokens_pensamiento, ll.ofertas) == (None, None)


def test_con_reintento_suma_el_pensamiento_de_las_dos_respuestas():
    ll = _completar([Respuesta(json.dumps({"mal": 1}), 100, 500, tokens_pensamiento=200),
                     Respuesta(json.dumps({"x": 1}), 100, 400, tokens_pensamiento=100)])
    assert ll.tokens_pensamiento == 300


def test_si_solo_una_respuesta_trae_desglose_cuenta_esa():
    ll = _completar([Respuesta(json.dumps({"mal": 1}), 100, 500),
                     Respuesta(json.dumps({"x": 1}), 100, 400, tokens_pensamiento=100)])
    assert ll.tokens_pensamiento == 100


def test_el_matcher_da_sus_ofertas_y_los_demas_agentes_nada():
    entrada = EntradaMatcher.model_construct(ofertas=[1, 2, 3])
    assert Matcher.unidades(entrada) == 3
    from horma.agents.extractor_perfil.agent import ExtractorPerfil
    assert ExtractorPerfil.unidades(Entrada(texto="t")) is None


def test_en_un_lote_el_pensamiento_llega_hasta_la_llamada_registrada():
    resultado = SimpleNamespace(custom_id="7", result=SimpleNamespace(
        type="succeeded", message=_mensaje(1500, SimpleNamespace(thinking_tokens=700))))
    cliente = LotesAnthropic("clave-falsa")
    cliente._lotes = SimpleNamespace(retrieve=lambda i: SimpleNamespace(processing_status="ended"),
                                     results=lambda i: [resultado])
    respuesta = cliente.recoger("lote-1")["7"]
    ll = _completar([], ya=respuesta)
    assert (ll.tokens_salida, ll.tokens_pensamiento) == (1500, 700)
