"""Spec 013 · T04: contacto en el PDF y lector de programas (RF-13.13, RF-13.25)."""
import io

from fpdf import FPDF
from pypdf import PdfReader

from horma.schemas.contacto import Contacto
from horma.tools.generar_pdf import generar_pdf
from horma.tools.leer_pdf import AVISO_SIN_TELEFONO, leer_pdf

CONTACTO = Contacto(correo="ana.inventada@example.test", telefono="+34 600 111 222", ciudad="Zaragoza")
CV = """# Ana Inventada

Camarera de sala

## Experiencia
**Camarera** · Bar Sol · 2020-2022
- Atendí a clientes en sala y barra con calma.
- Preparé el cierre de caja de cada turno.

## Idiomas
Inglés · Español
"""
CARTA = ("Hola, equipo de selección de Bar Luna:\nMe interesa la plaza de camarera.\n"
         "En Bar Sol atendí sala y barra.\nUn saludo")


def _texto(pdf: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def _claves(fallos):
    return {f.clave for f in fallos}


def test_el_contacto_va_bajo_el_nombre_en_el_cv():
    pdf = generar_pdf(CV, "CV", contacto=CONTACTO.linea())
    lineas = _texto(pdf).splitlines()
    assert lineas[0] == "Ana Inventada"
    assert "ana.inventada@example.test" in lineas[1] and "600 111 222" in lineas[1]
    assert "Zaragoza" in lineas[1]


def test_en_la_carta_el_contacto_va_en_la_cabecera_y_el_nombre_al_pie():
    pdf = generar_pdf(CARTA, "Carta", "carta", contacto=CONTACTO.linea(), nombre="Ana Inventada")
    lineas = [x for x in _texto(pdf).splitlines() if x.strip()]
    assert lineas[0] == "Ana Inventada" and "ana.inventada@example.test" in lineas[1]
    assert lineas[-1] == "Ana Inventada" and lineas[-2] == "Un saludo"


def test_sin_contacto_el_pdf_sale_como_antes():
    assert _texto(generar_pdf(CV, "CV")).splitlines()[1] == "Camarera de sala"


def test_un_pdf_normal_se_lee_bien():
    pdf = generar_pdf(CV, "CV · Camarera", contacto=CONTACTO.linea())
    assert leer_pdf(pdf, CV, CONTACTO, "Ana Inventada") == []
    carta = generar_pdf(CARTA, "Carta", "carta", contacto=CONTACTO.linea(), nombre="Ana Inventada")
    assert leer_pdf(carta, CARTA, CONTACTO, "Ana Inventada", tipo="carta") == []


def test_tildes_enie_y_punto_medio_salen_enteros():
    cv = ("# Begoña Núñez\n\n## Experiencia\n**Camarera** · Bar Peñas · 2020-2022\n"
          "- Gestioné reservas y atención al público.\n")
    c = Contacto(correo="bego@example.test", telefono="600 000 000")
    pdf = generar_pdf(cv, "CV", contacto=c.linea())
    texto = _texto(pdf)
    assert "Begoña Núñez" in texto and "Gestioné reservas y atención" in texto and "·" in texto
    assert leer_pdf(pdf, cv, c, "Begoña Núñez") == []


def test_si_falta_el_contacto_en_la_primera_pagina_falla_grave():
    pdf = generar_pdf(CV, "CV")   # sin contacto en el PDF
    fallos = leer_pdf(pdf, CV, CONTACTO, "Ana Inventada")
    contacto = [f for f in fallos if f.clave == "contacto"]
    assert contacto and contacto[0].grave and "correo" in contacto[0].mensaje


def test_sin_telefono_sale_el_aviso_y_no_es_grave():
    c = Contacto(correo="ana.inventada@example.test")
    pdf = generar_pdf(CV, "CV", contacto=c.linea())
    fallos = leer_pdf(pdf, CV, c, "Ana Inventada")
    assert [f.mensaje for f in fallos] == [AVISO_SIN_TELEFONO] and not fallos[0].grave


def _pdf_con(cuerpo, titulo="CV", **meta) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_title(titulo)
    for k, v in meta.items():
        getattr(pdf, f"set_{k}")(v)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    cuerpo(pdf)
    return bytes(pdf.output())


def test_texto_blanco_falla_como_oculto():
    def cuerpo(p):
        p.multi_cell(0, 6, "Ana Inventada\nCamarera en Bar Sol", new_x="LMARGIN", new_y="NEXT")
        p.set_text_color(255, 255, 255)
        p.multi_cell(0, 6, "palabras clave escondidas para el programa", new_x="LMARGIN", new_y="NEXT")
    markdown = "Ana Inventada\nCamarera en Bar Sol\npalabras clave escondidas para el programa"
    fallos = leer_pdf(_pdf_con(cuerpo), markdown)
    assert "oculto" in _claves(fallos) and any(f.clave == "oculto" and f.grave for f in fallos)


def test_texto_de_tamano_cero_falla_como_oculto():
    def cuerpo(p):
        p.multi_cell(0, 6, "Ana Inventada", new_x="LMARGIN", new_y="NEXT")
        p.set_font("Helvetica", size=0.1)
        p.multi_cell(0, 6, "texto diminuto escondido", new_x="LMARGIN", new_y="NEXT")
    assert "oculto" in _claves(leer_pdf(_pdf_con(cuerpo), "Ana Inventada"))


def test_palabras_en_los_metadatos_fallan():
    def cuerpo(p):
        p.multi_cell(0, 6, "Ana Inventada", new_x="LMARGIN", new_y="NEXT")
    fallos = leer_pdf(_pdf_con(cuerpo, keywords="python, sql, liderazgo, excel"), "Ana Inventada")
    assert "metadatos" in _claves(fallos)
    assert "metadatos" not in _claves(leer_pdf(_pdf_con(cuerpo), "Ana Inventada"))


def test_una_linea_que_falta_en_el_pdf_es_grave():
    pdf = generar_pdf(CV, "CV", contacto=CONTACTO.linea())
    fallos = leer_pdf(pdf, CV + "- Una línea que el PDF no tiene.\n", CONTACTO, "Ana Inventada")
    texto = [f for f in fallos if f.clave == "texto"]
    assert texto and texto[0].grave and "Una línea que el PDF no tiene" in texto[0].mensaje


def test_un_orden_cambiado_es_grave():
    pdf = generar_pdf(CV, "CV", contacto=CONTACTO.linea())
    a = "- Atendí a clientes en sala y barra con calma.\n"
    b = "- Preparé el cierre de caja de cada turno.\n"
    cambiado = CV.replace(a + b, b + a)
    assert "orden" in _claves(leer_pdf(pdf, cambiado, CONTACTO, "Ana Inventada"))


def test_un_puesto_partido_entre_dos_paginas_sale_seguido():
    def puesto(i):
        vinetas = "\n".join(f"- Atendí la barra número {i}.{k} con constancia y orden." for k in range(5))
        return f"**Camarera {i}** · Bar Sol {i} · 2010-2012\n{vinetas}"

    puestos = "\n".join(puesto(i) for i in range(1, 9))
    cv = f"# Ana Inventada\n\n## Experiencia\n{puestos}\n"
    pdf = generar_pdf(cv, "CV", contacto=CONTACTO.linea())
    assert len(PdfReader(io.BytesIO(pdf)).pages) >= 2
    assert leer_pdf(pdf, cv, CONTACTO, "Ana Inventada") == []


def test_las_fuentes_van_incrustadas_y_se_detecta_la_que_no():
    assert "fuentes" not in _claves(leer_pdf(generar_pdf(CV, "CV", contacto=CONTACTO.linea()), CV, CONTACTO))

    def cuerpo(p):
        p.multi_cell(0, 6, "Ana Inventada", new_x="LMARGIN", new_y="NEXT")
    assert "fuentes" in _claves(leer_pdf(_pdf_con(cuerpo), "Ana Inventada"))   # Helvetica sin incrustar
