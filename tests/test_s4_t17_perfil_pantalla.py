"""Simplificación S4 · T17: Perfil en una pantalla (RF-10.4, RF-10.5). La vista en el navegador, a 1280 y
390 px, se comprueba aparte."""
import re
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
PROHIBIDAS = re.compile(r"\b(match|ATS|trazabilidad)\b", re.IGNORECASE)


def leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_sin_perfil_solo_sube_tu_cv_y_con_perfil_salen_los_cinco_bloques_en_su_vista():
    # El orden de una sola página lo sustituye el de las cinco vistas (spec 020, RF-20.6 y RF-20.15)
    html, js = leer("perfil.html"), leer("perfil.js")
    assert 'id="sube-cv"' in html and ">Sube tu CV<" in html
    pantalla = html.split('id="pantalla"')[1]
    orden = [pantalla.index(x) for x in ('id="pendientes"', 'id="mi-perfil"', 'id="maestro"',
                                         'id="cvs-subidos"', 'id="estilo"')]
    assert orden == sorted(orden)
    for titulo in ("Tus datos", "Tu CV completo", "Tus documentos", "Tu guía de estilo"):
        assert titulo in html, titulo
    assert '"Por hacer"' in js
    assert '$("pantalla").hidden = !perfil' in js and '$("sube-cv").hidden = !!perfil' in js
    assert not PROHIBIDAS.search(re.sub(r"<[^>]+>", " ", html))


def test_menu_y_vista_a_1280_y_una_columna_a_390():
    # Sustituye las dos columnas (RF-10.5b) por el menú de apartados y la vista (spec 020, RF-20.9 y RF-20.10)
    css = leer("estilo.css")
    assert ".pantalla-perfil{ display: grid; grid-template-columns: 14rem minmax(0, 1fr)" in css
    assert ".pantalla-perfil{ display: flex; flex-direction: column; align-items: stretch; }" in css


def test_documentos_lleva_cv_completo_documentos_y_al_pie_subir_archivos():
    # Sustituye el orden de la columna derecha (RF-10.5b) por el de RF-20.13
    html = leer("perfil.html")
    doc = html.split('data-vista="documentos"')[1].split('data-vista="como-escribes"')[0]
    orden = [doc.index(x) for x in ('id="maestro"', 'id="cvs-subidos"', 'id="subir-otro"')]
    assert orden == sorted(orden) and ">Subir archivo<" in html and 'id="subir-doc"' in doc


def test_por_resolver_junta_preguntas_huecos_y_avisos_con_dos_acciones():
    js = leer("perfil.js")
    # RF-20.11 y 20.12: en «Por hacer», una fila por tarea con un botón; el aviso entero, junto a su dato
    assert "preguntas.map(pregunta)" in js and "items.map(avisoTarea)" in js and "avisoFila(a)" in js
    assert js.count('"Dar por visto"') == 2          # preguntas y avisos/huecos
    assert "Está bien así" not in js and "Está bien así" not in leer("perfil.html")
    html = leer("perfil.html")
    assert 'id="avisos"' not in html and 'id="lista-avisos"' not in html
    for texto in ("Responder", "Añadir", "Corregir"):
        assert f'"{texto}"' in js, texto
    for ya_no in ("No lo sé / descartar", "Añadir en tu perfil", "t-avisos"):
        assert ya_no not in js and ya_no not in leer("perfil.html"), ya_no


def test_la_eleccion_de_longitud_esta_solo_en_el_aviso_de_cv_largo():
    js = leer("perfil.js")
    assert "maestro-longitud" not in js and "longitudElegida" not in js
    assert js.count('"Mantener la longitud"') == 1 and js.count("elegirLongitud(") == 2


def test_tu_cv_completo_tiene_ver_y_descargar_pdf_con_editar_por_seccion():
    html, js = leer("perfil.html"), leer("perfil.js")
    assert 'id="maestro-ver"' in html and ">Ver<" in html
    assert 'href="/api/perfil/cv.pdf"' in html and "Descargar PDF" in html
    assert "cvBonito(maestroActual)" in js and "irASeccion(clave)" in js and "innerHTML" not in js


def test_documentos_subidos_con_cv_y_carta_y_los_antiguos_como_documento():
    html, js = leer("perfil.html"), leer("perfil.js")
    assert 'id="clase-doc"' not in html   # la clase se detecta sola (RF-10.14b, S8)
    assert "estetico" not in html
    assert '{ carta: "Carta", fuente: "CV" }[c.clase] || "Documento"' in js
