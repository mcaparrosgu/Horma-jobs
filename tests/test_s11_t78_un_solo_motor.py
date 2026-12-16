"""Spec 010 · T78 (RF-10.19): un solo motor de flujos; la librería de antes no se cita fuera de las
migraciones y de las specs."""
import subprocess
from pathlib import Path

from horma.flows.plain import PlainFlow
from horma.flows.registry import crear_flujo
from horma.llm.simulado import ProveedorSimulado

RAIZ = Path(__file__).resolve().parent.parent
NOMBRE = "lang" + "graph"   # partido para que este test no se cite a sí mismo


def test_candidatura_corre_con_plainflow_y_se_para_antes_de_entregar():
    flujo = crear_flujo("candidatura", proveedor=ProveedorSimulado([]))
    assert type(flujo) is PlainFlow and flujo.pausas == {"entregar"}


def test_el_repo_solo_la_cita_en_migraciones_y_specs():
    r = subprocess.run(["git", "grep", "-iI", NOMBRE, "--", ".", ":!specs", ":!horma/web/migrations"],
                       cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode in (0, 1), r.stderr
    assert r.stdout.splitlines() == []
