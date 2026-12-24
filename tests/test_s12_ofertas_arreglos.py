"""Arreglos de Ofertas (28-nov): «Añadidas por mí primero» (RF-11.33), los datos de cada oferta ordenados
y con la misma letra (RF-6.5c y 6.5e) y «Mi valoración» (RF-12.26)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def leer(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def _fn(src, nombre):
    m = re.search(rf"function {nombre}\(.*?\n\}}", src, re.S)
    assert m, f"falta la función {nombre}"
    return m.group(0)


def test_anadidas_por_mi_primero_y_por_llegada_dentro_de_cada_grupo():
    assert '<option value="propias">Añadidas por mí primero</option>' in leer("ofertas.html")
    node = shutil.which("node")
    if not node:
        pytest.skip("node no disponible")
    js = leer("ofertas.js")
    codigo = "".join(_fn(js, n) for n in ("fechaOrden", "ordenar")) + """
let vista = { orden: "propias" };
const o = (id, dia, nota, propia) => ({ id, nota, propia, creada_en: `2026-11-${dia}` });
const todas = [o(1, "28", 90), o(2, "01", 30, true), o(3, "27", 60), o(4, "02", 45, true)];
console.log(JSON.stringify(ordenar(todas).map((x) => x.id)));"""
    salida = subprocess.run([node, "-e", codigo], capture_output=True, text=True, check=True).stdout
    assert json.loads(salida) == [4, 2, 1, 3]


def test_las_lineas_van_condiciones_primero_y_lo_suyo_junto_al_final():
    fila = _fn(leer("ofertas.js"), "filaOferta")
    orden = [fila.index(p) for p in ("o.veredicto", "o.faltas.join", "TEXTOS.pideMenos", "TEXTOS.tuNota",
                                     "o.correccion.comentario")]
    assert orden == sorted(orden)


def test_los_datos_llevan_la_misma_letra_y_rotulo():
    js, css = leer("ofertas.js"), leer("estilo.css")
    assert "c-publicado suave" not in js
    assert 'content: "Publicado "' not in css
    rotulos = re.search(r"([^{}]*)\{\s*content: attr\(data-etiqueta\);([^}]*)\}", css)
    for celda in ("c-compat", "c-salario", "c-lugar", "c-publicado"):
        assert f"td.{celda}::before" in rotulos.group(1)
    assert "var(--fs-label)" in rotulos.group(2) and "var(--f-mono)" not in rotulos.group(2)   # RF-21.5
    for celda in ("c-lugar", "c-publicado"):   # sin letra ni color propios
        assert not re.search(rf"td\.{celda}\{{[^}}]*(font-size|color)", css)
    assert '"salario lugar lugar"' in css


def test_los_textos_de_la_valoracion():
    textos = leer("textos.js")
    assert "Mi valoración: ${tuya} · Horma: ${horma}" in textos
    assert 'quitarNota: "Quitar mi valoración"' in textos
    assert "La tuya:" not in textos and "Quitar la mía" not in textos


def test_en_el_movil_ordenar_y_mostrar_ocupan_todo_el_ancho():
    movil = leer("estilo.css").split("@media (max-width: 900px)", 1)[1]
    assert re.search(r"#vista > label\{[^}]*grid-column: 1 / -1", movil)
