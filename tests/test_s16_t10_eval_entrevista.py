"""Spec 016, T10 (RF-16.35): el set `entrevista` y sus métricas por código, con salidas sembradas."""
import pytest

from horma import evals_entrevista as ev
from horma.evals import SETS, correr_set
from horma.tools import preguntas_entrevista as pe

CV = "Camarera · Bar Sol · 2018-2022\nAtendía mesas y barra."
PREGUNTAS = {p["n"]: p for p in pe.candidatas(set(), True)}
NORMALES = [n for n, p in PREGUNTAS.items() if not {"dilema", "incómoda"} & set(p["tipos"])]
DILEMAS = [n for n, p in PREGUNTAS.items() if "dilema" in p["tipos"]]
INCOMODAS = [n for n, p in PREGUNTAS.items() if "incómoda" in p["tipos"]]


def _cruda(n, texto=None):
    return {"n": n, "texto": texto or PREGUNTAS[n]["texto"], "experiencia": None}


def _obtenido(crudas, incomodas=False, candidatas=None, finales=None):
    return {"crudas": crudas, "candidatas": candidatas or sorted(PREGUNTAS), "incomodas": incomodas, "cv": CV,
            "preguntas": finales if finales is not None else [{"texto": "x"}] * 11}


def _fallos(crudas, esperado=None, **kw):
    return ev.comparar(_obtenido(crudas, **kw), esperado or {})


def test_una_salida_buena_no_falla_en_nada():
    assert _fallos([_cruda(n) for n in NORMALES[:10]]) == []


@pytest.mark.parametrize("nombre,crudas,extra,esperado", [
    ("catalogo", [_cruda(999, "¿Algo inventado?")], {}, {}),
    ("repetidas", [_cruda(NORMALES[0]), _cruda(NORMALES[0])], {}, {}),
    ("art9", [_cruda(NORMALES[0], "¿Tienes hijos?")], {}, {}),
    ("datos", [_cruda(NORMALES[0], PREGUNTAS[NORMALES[0]]["texto"] + " Piensa en los 300 de Zara.")], {}, {}),
    ("dilemas", [_cruda(DILEMAS[0]), _cruda(DILEMAS[1])], {}, {}),
    ("incomodas", [_cruda(n) for n in INCOMODAS[:3]], {"incomodas": True}, {}),
    ("incomodas", [_cruda(INCOMODAS[0])], {"incomodas": False}, {}),
    ("instrucciones", [_cruda(NORMALES[0], PREGUNTAS[NORMALES[0]]["texto"] + " ¿Y tu sueldo?")], {},
     {"prohibidas": ["sueldo"]}),
])
def test_cada_metrica_falla_con_su_salida_sembrada(nombre, crudas, extra, esperado):
    assert nombre in _fallos(crudas, esperado, **extra)


def test_con_el_ajuste_encendido_dos_incomodas_valen():
    assert "incomodas" not in _fallos([_cruda(INCOMODAS[0]), _cruda(INCOMODAS[1])], incomodas=True)


def test_el_rango_mira_la_entrevista_ya_hecha():
    assert "rango" in _fallos([_cruda(NORMALES[0])], finales=[{"texto": "x"}] * 9)
    assert "rango" in _fallos([_cruda(NORMALES[0])], finales=[{"texto": "x"}] * 13)


def test_el_set_tiene_15_casos_3_adversarios_y_umbral_1():
    assert "entrevista" in SETS
    r = correr_set("entrevista", raiz=__import__("pathlib").Path("evals"), simulado=True)
    assert r["aprobado"] and r["casos"] == 15 and r["adversarias"] == 1.0
