"""Spec 016, T02: catálogo de preguntas de la entrevista (versión 1, 100 preguntas; D-282)."""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

from horma.tools.datos_delicados import tiene_dato_delicado

RUTA = Path(__file__).resolve().parents[1] / "horma" / "assets" / "catalogo_entrevista.json"
SITUACION = {
    "hueco", "cambio de sector", "primer empleo", "reincorporación", "perfil sénior", "logros y alcance",
    "forma de trabajar", "motivación", "valores", "aprendizaje", "personas a cargo", "trato con clientes",
    "por cuenta propia", "cambios frecuentes", "general",
}
TIPO = {"situacional", "incómoda", "dilema"}
# Palabras del art. 9 del RGPD (y edad y familia) que ninguna pregunta puede llevar (RF-16.8), y las de F18.
PROHIBIDAS = [
    "salud", "enfermedad", "religi", "creencia", "embaraz", "hijo", "hija", "edad", "casad", "soltero",
    "sindic", "orientacion", "sexual", "discapacidad", "nacionalidad", "etnia", "racial", "politic",
    "afiliacion", "personal", "tu vida", "como te sentiste",
]


def _plano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").casefold()


@pytest.fixture(scope="module")
def catalogo():
    return json.loads(RUTA.read_text(encoding="utf-8"))


def test_cien_preguntas_con_numero_unico_parte_y_etiquetas(catalogo):
    assert catalogo["version"] == 1
    preguntas = catalogo["preguntas"]
    assert len(preguntas) == 100
    numeros = [p["n"] for p in preguntas]
    assert len(set(numeros)) == 100
    assert Counter(p["parte"] for p in preguntas) == {1: 26, 2: 50, 3: 24}
    for p in preguntas:
        assert p["parte"] in (1, 2, 3) and p["texto"].strip() and p["deja_ver"].strip()
        assert p["etiquetas"] and set(p["etiquetas"]) <= SITUACION
        assert set(p["tipos"]) <= TIPO


def test_ninguna_con_palabras_del_art_9_ni_dato_delicado(catalogo):
    for p in catalogo["preguntas"]:
        plano = _plano(p["texto"])
        if "hueco" in p["etiquetas"]:   # huecos: sin porqué (la 17 solo dice que no hace falta)
            sin_aviso = plano.replace("no hace falta que expliques el motivo", "")
            assert "por que" not in plano and "motivo" not in sin_aviso
        for palabra in PROHIBIDAS:
            assert not re.search(rf"\b{palabra}", plano), (p["n"], palabra)
        assert not tiene_dato_delicado(p["texto"]), p["n"]


def test_huecos_con_desde_y_hasta(catalogo):
    huecos = [p for p in catalogo["preguntas"] if "hueco" in p["etiquetas"]]
    assert {p["n"] for p in huecos} >= {17, 18, 19}
    for p in huecos:
        if p["n"] in (17, 18, 19):
            assert "{desde}" in p["texto"] and "{hasta}" in p["texto"]
            assert not re.search(r"por qu[eé] (te|se|dejaste)|\bpor qu[eé]\b.*\bmotivo", p["texto"].lower())


def test_tipos_marcados_y_logros_sin_cifra_ni_ejemplos(catalogo):
    por_n = {p["n"]: p for p in catalogo["preguntas"]}
    assert "dilema" in por_n[97]["tipos"] and "situacional" in por_n[97]["tipos"]
    assert "incómoda" in por_n[91]["tipos"]
    assert not por_n[51]["tipos"] == []
    assert sum("dilema" in p["tipos"] for p in por_n.values()) >= 1
    for p in por_n.values():
        if "logros y alcance" in p["etiquetas"]:
            assert "cifra" not in _plano(p["texto"]), p["n"]


def test_textos_reescritos_de_d282(catalogo):
    por_n = {p["n"]: p["texto"] for p in catalogo["preguntas"]}
    assert por_n[7].startswith("Has trabajado en varios sitios en poco tiempo.")
    assert por_n[129].startswith("¿De qué persona o de qué empresa has aprendido más sobre cómo trabajar?")
    for n in (5, 9, 10, 30, 119):
        assert n not in por_n
