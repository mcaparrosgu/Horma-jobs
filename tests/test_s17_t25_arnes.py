"""017, T25 (RF-17.50): las opciones del arnés de evals para medir el ahorro por tramos. `--agente` cambia solo ese
agente y no el código; varios `--solo` corren solo esos casos; una pasada con un agente cambiado queda marcada y no
cuenta para la puerta del set. Todo simulado: sin red y sin gasto."""
# ruff: noqa: E501
import json
import shutil
from pathlib import Path

import pytest
from pydantic import BaseModel
from typer.testing import CliRunner

from horma.agents.analizador_oferta.agent import AnalizadorOferta
from horma.agents.registry import AGENTES
from horma.cli import app
from horma.config import ajustes
from horma.evals import correr_set
from horma.llm import completar, variaciones
from horma.llm.anthropic_proveedor import _variacion
from horma.llm.proveedor import Respuesta

RAIZ = Path(__file__).resolve().parent.parent


class Salida(BaseModel):
    ok: bool


class Entrada(BaseModel):
    texto: str


class Registro:
    """Un proveedor que apunta con qué se le llamó."""

    def __init__(self):
        self.llamadas: list[dict] = []

    def generar(self, **kw):
        self.llamadas.append(kw)
        return Respuesta(json.dumps({"ok": True}), 10, 5)


def _llamar(agente: str, prov: Registro):
    return completar(agente=agente, prompt="p", entrada=Entrada(texto="x"), esquema_salida=Salida, proveedor=prov)


def test_la_variacion_solo_toca_a_ese_agente_y_solo_dentro_del_bloque():
    prov = Registro()
    with variaciones.aplicar({"analizador-oferta": variaciones.Variacion(modelo="mayor", esfuerzo="low", pensar=False)}):
        _llamar("analizador-oferta", prov)
        _llamar("matcher", prov)
    _llamar("analizador-oferta", prov)
    cambiada, otra, despues = prov.llamadas
    assert cambiada["modelo"] == ajustes().modelo_mayor and cambiada["esfuerzo"] == "low" and cambiada["pensar"] is False
    assert otra["modelo"] == ajustes().modelo_pequeno and "esfuerzo" not in otra and "pensar" not in otra
    assert despues["modelo"] == ajustes().modelo_pequeno and "esfuerzo" not in despues   # fuera del bloque, como en producción
    assert AnalizadorOferta.modelo == "pequeno"   # el código del agente no cambia


def test_sin_variacion_el_proveedor_no_recibe_nada_nuevo():
    prov = Registro()
    _llamar("analizador-oferta", prov)
    assert set(prov.llamadas[0]) == {"modelo", "sistema", "usuario", "esquema", "timeout"}


@pytest.mark.parametrize("texto,esperado", [
    ("analizador-oferta:pensar=no", variaciones.Variacion(pensar=False)),
    ("matcher:modelo=pequeno,esfuerzo=high", variaciones.Variacion(modelo="pequeno", esfuerzo="high")),
    ("juez-candidatura:modelo=pequeno", variaciones.Variacion(modelo="pequeno")),
])
def test_se_lee_agente_y_clave_valor(texto, esperado):
    assert variaciones.parsear(texto, set(AGENTES))[1] == esperado


@pytest.mark.parametrize("texto", ["no-existe:pensar=no", "matcher", "matcher:", "matcher:modelo=enorme",
                                   "matcher:esfuerzo=altisimo", "matcher:pensar=quizas", "matcher:tono=alto",
                                   "matcher:pensar=no,esfuerzo=max"])
def test_lo_que_no_vale_se_rechaza(texto):
    with pytest.raises(ValueError):
        variaciones.parsear(texto, set(AGENTES))


def test_el_proveedor_de_anthropic_apaga_el_pensamiento_como_dice_la_documentacion():
    assert _variacion("claude-haiku-5-5", None, None) == {}
    assert _variacion("claude-haiku-5-5", "high", None) == {"output_config": {"effort": "high"}}
    assert _variacion("claude-haiku-5-5", None, False) == {"thinking": {"type": "disabled"}}
    assert _variacion("claude-sonnet-5-5", "low", False) == {
        "output_config": {"effort": "low"}, "thinking": {"type": "between_tools"}}
    with pytest.raises(ValueError):
        _variacion("claude-sonnet-5-6", None, False)   # otro modelo: no se adivina
    with pytest.raises(ValueError):
        _variacion("claude-haiku-5-5", "max", False)   # a xhigh y max no se puede apagar


@pytest.fixture
def evals_ofertas(tmp_path):
    shutil.copytree(RAIZ / "evals" / "ofertas", tmp_path / "ofertas")
    return tmp_path


def test_varios_solo_corren_solo_esos_casos(evals_ofertas):
    res = correr_set("ofertas", raiz=evals_ofertas, simulado=True,
                     solo=["01-camarera-hosteleria", "02-enfermera-sanidad"])
    assert res["casos_ejecutados"] == 2 and [d["caso"] for d in res["detalle"]] == [
        "01-camarera-hosteleria", "02-enfermera-sanidad"]
    uno = correr_set("ofertas", raiz=evals_ofertas, simulado=True, solo="01-camarera-hosteleria")   # como antes
    assert uno["casos_ejecutados"] == 1


def test_una_pasada_con_un_agente_cambiado_queda_marcada_y_no_cuenta_para_la_puerta(evals_ofertas):
    normal = correr_set("ofertas", raiz=evals_ofertas, simulado=True, solo="01-camarera-hosteleria")
    assert "agentes_cambiados" not in normal and "cuenta_para_la_puerta" not in normal
    cambiada = correr_set("ofertas", raiz=evals_ofertas, simulado=True, solo="01-camarera-hosteleria",
                          agentes={"analizador-oferta": variaciones.Variacion(pensar=False)})
    assert cambiada["agentes_cambiados"] == {"analizador-oferta": {"pensar": False}}
    assert cambiada["cuenta_para_la_puerta"] is False
    guardado = json.loads(sorted((evals_ofertas / "resultados").glob("*-ofertas.json"))[-1].read_text("utf-8"))
    assert guardado["cuenta_para_la_puerta"] is False


def test_la_consola_acepta_agente_y_varios_solo_y_rechaza_lo_que_no_vale(evals_ofertas):
    r = CliRunner().invoke(app, ["eval", "correr", "ofertas", "--simulado", "--raiz", str(evals_ofertas),
                                 "--solo", "01-camarera-hosteleria", "--solo", "02-enfermera-sanidad",
                                 "--agente", "analizador-oferta:pensar=no"])
    assert r.exit_code == 0, r.output
    assert "2 de 2 casos" in r.output and "no cuenta para la puerta del set" in r.output
    malo = CliRunner().invoke(app, ["eval", "correr", "ofertas", "--simulado", "--raiz", str(evals_ofertas),
                                    "--agente", "matcher:modelo=enorme"])
    assert malo.exit_code == 2
