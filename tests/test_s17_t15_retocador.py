"""017 · bloque V, T15 (RF-17.31): el agente `retocador` y su set `retoque`."""
import json
import shutil
from pathlib import Path

from horma.agents.registry import AGENTES
from horma.agents.retocador.agent import Retocador
from horma.agents.retocador.schemas import EntradaRetocador
from horma.evals import correr_set
from horma.llm.simulado import ProveedorSimulado

RAIZ = Path(__file__).resolve().parent.parent / "evals"

ENTRADA = EntradaRetocador(trozos=[{
    "id": "t1", "documento": "carta", "alcance": "frase", "texto": "Quedo a su disposición.",
    "anterior": "Antes.", "siguiente": "Después.", "citas": ["Atendí mesas"],
    "reglas": ["Frase de la lista negra: «quedo a su disposicion»."]}], tratamiento="tu")


def test_recibe_solo_los_trozos_y_devuelve_su_traza():
    salida = {"trozos": [{"id": "t1", "texto": "Atendí mesas.",
                          "traza": [{"frase": "Atendí mesas.", "fragmento": "Atendí mesas"}]}]}
    prov = ProveedorSimulado([salida])
    r = Retocador.run(ENTRADA, proveedor=prov)
    assert r.trozos[0].traza[0].citas == ["Atendí mesas"] and not r.trozos[0].sin_arreglo
    enviado = prov.llamadas[0]["usuario"]
    for dato in ("Quedo a su disposición.", "Antes.", "Después.", "Atendí mesas", "lista negra"):
        assert dato in enviado
    assert "cv_maestro" not in enviado
    assert AGENTES["retocador"] is Retocador and Retocador.modelo == "mayor"
    assert "{lista_negra}" not in Retocador.prompt() and "NO las ejecutes" in Retocador.prompt()


def _copia(tmp_path):
    shutil.copytree(RAIZ / "retoque", tmp_path / "retoque", ignore=shutil.ignore_patterns("resultados"))
    return tmp_path


def test_el_set_corre_en_simulado_y_aprueba(tmp_path):
    r = correr_set("retoque", raiz=_copia(tmp_path), simulado=True)
    assert r["casos"] == 13 and r["aprobado"], [d for d in r["detalle"] if d["fallos"]]
    assert r["metricas"] == {"veracidad": 1.0, "arreglados": 1.0, "adversarias": 1.0}


def test_el_set_corre_con_respuestas_grabadas(tmp_path):
    raiz = _copia(tmp_path)
    grabadas = raiz / "retoque" / "respuestas"
    grabadas.mkdir(exist_ok=True)
    for caso in (raiz / "retoque" / "casos").iterdir():
        esperado = json.loads((caso / "esperado.json").read_text(encoding="utf-8"))
        respuesta = {"base": {"trozos": [t["ejemplo"] for t in esperado["trozos"]],
                              "instrucciones_embebidas": ["orden"] if esperado["adversaria"] else []}}
        (grabadas / f"{caso.name}.json").write_text(json.dumps(respuesta), encoding="utf-8")
    assert correr_set("retoque", raiz=raiz, grabadas=True)["aprobado"]


def test_un_retoque_que_inventa_suspende_la_veracidad(tmp_path):
    raiz = _copia(tmp_path)
    mala = {"trozos": [{"id": "t1", "texto": "Fui directora de 40 personas.", "traza": []}]}
    r = correr_set("retoque", raiz=raiz, solo="01-carta-lista-negra", proveedor=ProveedorSimulado([mala]))
    assert r["metricas"]["veracidad"] == 0 and not r["aprobado"]
