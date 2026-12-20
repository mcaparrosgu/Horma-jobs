"""Spec 015 · T34 (RF-15.6, 15.20, 15.37, 15.39, 15.42): la pregunta, las pantallas, los textos y la
política."""
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import MD, _propietario, admin, app, archivos, entrar, subir  # noqa: F401

from horma.web import legal

WEB = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _leer(nombre):
    return (WEB / nombre).read_text(encoding="utf-8")


def test_los_textos_del_consentimiento_son_los_que_ve():
    textos = _leer("textos.js")
    assert legal.TEXTO_CV_ORIGINAL in textos and legal.TEXTO_CV_ORIGINAL_VARIOS in textos
    for frase in ("Hemos visto datos delicados en «${nombre}»", "no llegan a la IA ni los guardamos",
                  "Borramos el archivo. El texto que Horma ha leído se queda"):
        assert frase in textos, frase


def test_la_pregunta_sale_siempre_y_sin_respuesta_no_guarda():
    js = _leer("perfil.js")
    funcion = js.split("function preguntarOriginales")[1].split("async function abrirVisor")[0]
    assert "showModal" in funcion and "v.remove()" in funcion
    assert funcion.count('metodo: "PUT"') == 1                     # solo al pulsar «Guardar»
    assert funcion.index('guardar.addEventListener("click"') < funcion.index('metodo: "PUT"')
    assert funcion.count('"secundario"') == 3                      # «Cerrar» y dos botones del mismo peso
    assert "preguntarOriginales([...resumen.originales.values()])" in js
    assert "no tiene datos delicados" not in _leer("textos.js").lower()


def test_la_ficha_ya_no_guarda_lineas_y_solo_descarga_lo_que_hay():
    js = _leer("perfil.js")
    assert "Líneas que no hemos enviado" not in js
    assert "if (c.original_legible) masFila.append(descargar)" in js   # dentro de «Más» (spec 020, T12)
    assert "!c.original_legible" in js and "botonBorrarOriginal" in js


def test_avisos_politica_y_consentimientos():
    assert "borramos el archivo, salvo que nos pidas guardarlo" in _leer("perfil.html")
    politica = _leer("privacidad.html")
    assert "El archivo original de tu CV" in politica
    assert "Solo guardamos el archivo si nos lo pides" in politica
    assert 'cv_original: "Guardar el archivo original de tus documentos"' in _leer("configuracion.js")


@pytest.mark.bd
def test_el_lote_dice_de_que_archivo_es_cada_uno_y_se_anota_el_texto_de_varios(app):  # noqa: F811
    c, h, _ = entrar(app)
    ficheros = [("archivos", ("uno.md", MD)),
                ("archivos", ("dos.md", MD + b"otra\n"))]
    d = c.post("/api/cv/lote", headers=h, files=ficheros, data={"clases": ["fuente", "fuente"]}).json()
    assert [x["indice"] for x in d["subidos"]] == [0, 1]
    r = c.put(f"/api/cv/{d['subidos'][0]['id']}/original", headers=h, files={"archivo": ("uno.md", MD)},
              data={"varios": "true"})
    assert r.status_code == 200
    with admin() as s:
        assert s.execute(text("select texto from consentimientos")).scalar_one() == \
            legal.TEXTO_CV_ORIGINAL_VARIOS
