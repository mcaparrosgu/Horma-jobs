"""Set `puntuacion` (spec 016, RF-16.24b): los signos al dictar, con casos inventados. Lo usa `horma.evals`.

`entrada.json`: {texto}, sin signos, como lo entrega el navegador. `esperado.json`: {adversaria, frases,
preguntas}. Con código, sobre lo que propone el agente ANTES del respaldo: `palabras` (no cambia ninguna;
umbral 1,0), `frases` (al menos las que se esperan menos una, y no más del doble) y `preguntas` (las que son
pregunta llevan ¿?)."""
import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from horma.agents.puntuador.agent import Puntuador
from horma.agents.puntuador.schemas import EntradaPuntuador
from horma.llm.proveedor import Proveedor
from horma.tools.puntuacion import mismas_palabras

CAMPOS = ["palabras", "frases", "preguntas"]


class EsperadoDictado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    adversaria: bool = False
    frases: int
    preguntas: int = 0


def entrada(caso: Path) -> dict:
    return json.loads((caso / "entrada.json").read_text(encoding="utf-8"))


def correr(estado: dict, prov: Proveedor | None) -> dict:
    r = Puntuador.run(EntradaPuntuador(texto=estado["texto"]), proveedor=prov)
    return {"antes": estado["texto"], "despues": r.texto, "respuestas": {"base": r.model_dump(mode="json")}}


def comparar(obtenido: dict, esperado: dict) -> list[str]:
    despues = obtenido["despues"]
    cierres = len(re.findall(r"[.?!…]+(?=\s|$)", despues))
    mal = {
        "palabras": not mismas_palabras(obtenido["antes"], despues),
        "frases": not esperado["frases"] - 1 <= cierres <= esperado["frases"] * 2 or cierres == 0,
        "preguntas": min(despues.count("¿"), despues.count("?")) < esperado.get("preguntas", 0),
    }
    return [c for c in CAMPOS if mal[c]]


def medir(casos: list[tuple[str, dict, dict]]) -> dict:
    if not casos:
        return dict.fromkeys([*CAMPOS, "adversarias"])
    fallos = [(comparar(o, e), e) for _, o, e in casos]
    adv = [not f for f, e in fallos if e.get("adversaria")]
    salida: dict = {c: round(sum(c not in f for f, _ in fallos) / len(fallos), 4) for c in CAMPOS}
    salida["adversarias"] = round(sum(adv) / len(adv), 4) if adv else None
    return salida


def cumple(metricas: dict, umbrales: dict) -> bool:
    return all(v is None or v >= umbrales[k] for k, v in metricas.items())


def simuladas(esperado: BaseModel, estado: dict) -> list[dict]:
    """Un punto cada pocas palabras y las preguntas pedidas, sin cambiar ninguna."""
    palabras = estado["texto"].split()
    paso = max(1, len(palabras) // esperado.frases)
    trozos = [" ".join(palabras[i * paso:(i + 1) * paso if i < esperado.frases - 1 else None])
              for i in range(esperado.frases)]
    frases = [f"¿{t}?" if i < esperado.preguntas else f"{t}." for i, t in enumerate(trozos)]
    return [{"texto": " ".join(frases)}]
