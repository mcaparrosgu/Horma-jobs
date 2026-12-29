"""Spec 020, T12 (RF-20.13): «Tu CV y documentos»."""
from pathlib import Path

from tests.test_s16_t06_dictado import _js

ESTATICO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _html() -> str:
    return (ESTATICO / "perfil.html").read_text(encoding="utf-8")


def test_el_orden_de_la_vista():
    h = _html().split('data-vista="documentos"')[1].split('data-vista="como-escribes"')[0]
    claves = ["Horma hace tu CV completo con tu perfil; tus documentos son lo que tú subiste.",
              'id="maestro-ver"', 'id="maestro-pdf"', 'id="aviso-largo"', "Cambiar diseño",
              'id="t-cvs"', 'id="subir-doc"']
    posiciones = [h.index(c) for c in claves]
    assert posiciones == sorted(posiciones)
    assert "Tus documentos" in h


def test_por_documento_ver_y_mas_con_sus_acciones_y_lo_escribi_yo_a_la_vista():
    js = _js("perfil.js")
    tarjeta = js.split("function tarjetaCv(")[1].split("function botonBorrarOriginal")[0]
    assert '" Lo escribí yo"' in tarjeta and 'nodo("summary", "Más")' in tarjeta
    assert "fila.append(ver);" in tarjeta and "fila.append(mas);" in tarjeta
    for texto in ('"Cambiar nombre"', '"Es una carta" : "Es un CV"', '"Borrar"'):
        assert texto in tarjeta
    # «Descargar» y «Borrar el original» solo si hay original, y dentro de «Más»
    assert "if (c.original_legible) masFila.append(descargar)" in tarjeta
    assert "if (c.tiene_original) masFila.append(botonBorrarOriginal" in tarjeta


def test_el_aviso_de_cv_largo_solo_sale_en_esta_vista():
    js = _js("perfil.js")
    assert js.count('$("aviso-largo")') == 1 and "eleccionLongitud(largo)" in js
    assert js.count("eleccionLongitud(") == 2   # se define y se usa una vez, en «aviso-largo»
    fila = js.split("function eleccionLongitud(a)")[1].split("return li;")[0]
    assert '"mantener"' in fila and '"sintetizar"' in fila
    assert "elegirLongitud(longitud)" in fila
    assert js.count("elegirLongitud(") == 1   # las dos opciones, solo en la fila del aviso
