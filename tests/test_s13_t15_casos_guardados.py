"""Spec 013, T15: el eval guarda cada caso al terminarlo y una ejecución cortada sigue donde se quedó, sin
volver a pagar los casos hechos (0 USD: todo simulado)."""
import json
from pathlib import Path

import pytest

from horma import evals
from horma.evals import correr_set

RAIZ = Path(__file__).resolve().parent.parent / "evals"


def _lineas(p: Path) -> list[str]:
    return [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.fixture
def raiz(tmp_path):
    return tmp_path / "evals"


@pytest.fixture
def copia(raiz):
    """Una copia pequeña del set `perfil`: solo sus tres primeros casos."""
    import shutil

    casos = sorted(p for p in (RAIZ / "perfil" / "casos").iterdir() if p.is_dir())[:3]
    for c in casos:
        shutil.copytree(c, raiz / "perfil" / "casos" / c.name)
    shutil.copy(RAIZ / "umbrales.json", raiz / "umbrales.json")
    return raiz


def test_cada_caso_se_guarda_al_terminar(copia, tmp_path):
    registro = tmp_path / "casos.jsonl"
    correr_set("perfil", raiz=copia, simulado=True, registro=registro)
    recs = [json.loads(x) for x in _lineas(registro)]
    assert [r["caso"] for r in recs] == sorted(p.name for p in (copia / "perfil" / "casos").iterdir())
    assert all({"por_pasada", "del_caso", "detalle", "coste"} <= r.keys() for r in recs)


def test_una_ejecucion_cortada_sigue_sin_repetir_lo_hecho(copia, tmp_path, monkeypatch):
    registro = tmp_path / "casos.jsonl"
    completa = correr_set("perfil", raiz=copia, simulado=True, registro=registro)
    lineas = _lineas(registro)
    registro.write_text(lineas[0] + "\n" + lineas[1][:20], encoding="utf-8")  # cortada: un caso y media línea
    vistos = []
    original = evals._correr_caso
    monkeypatch.setattr(evals, "_correr_caso", lambda nombre, s, caso, **kw: (
        vistos.append(caso.name), original(nombre, s, caso, **kw))[1])
    seguida = correr_set("perfil", raiz=copia, simulado=True, registro=registro)
    assert len(vistos) == 2 and json.loads(lineas[0])["caso"] not in vistos
    for campo in ("campos", "adversarias", "casos_ejecutados", "aprobado", "detalle"):
        assert seguida[campo] == completa[campo]
    assert len(_lineas(registro)) == 3  # la línea cortada se ignora y el caso se vuelve a guardar


def test_el_coste_de_lo_ya_hecho_cuenta_para_el_tope(copia, tmp_path):
    registro = tmp_path / "casos.jsonl"
    correr_set("perfil", raiz=copia, simulado=True, registro=registro)
    primero = json.loads(_lineas(registro)[0])
    primero["coste"] = 4.0
    registro.write_text(json.dumps(primero) + "\n", encoding="utf-8")
    r = correr_set("perfil", raiz=copia, simulado=True, registro=registro, tope_coste=3.0)
    assert r["detenido_por_coste"] is True and r["casos_ejecutados"] == 1 and r["aprobado"] is False


def test_un_caso_que_reventó_se_vuelve_a_correr(copia, tmp_path):
    registro = tmp_path / "casos.jsonl"
    correr_set("perfil", raiz=copia, simulado=True, registro=registro)
    recs = [json.loads(x) for x in _lineas(registro)]
    recs[0]["detalle"]["error"] = "RuntimeError: sin memoria"
    registro.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
    assert evals._leer_casos_guardados(registro).keys() == {recs[1]["caso"], recs[2]["caso"]}
