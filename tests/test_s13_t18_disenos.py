"""Spec 013 · T18: tres diseños de CV y papelería de la carta; el lector de programas pasa con los tres
(RF-13.26, RF-10.4b)."""
import io

import pytest
from pypdf import PdfReader

from horma.schemas.contacto import Contacto
from horma.tools.generar_pdf import DISENO_POR_DEFECTO, DISENOS, generar_pdf
from horma.tools.leer_pdf import leer_pdf

CONTACTO = Contacto(correo="begona.nunez@example.test", telefono="+34 600 111 222", ciudad="Zaragoza")
NOMBRE = "Begoña Núñez de la Fuente-Castellanos"   # largo y con tildes
EXPERIENCIAS = "\n".join(
    f"**Puesto número {i} · Empresa Inventada {i} · {2000 + i}-{2001 + i}**\n"
    + "\n".join(f"- Tarea {j} del puesto {i}, hecha con atención y orden" for j in range(1, 5))
    for i in range(1, 9))
CV_LARGO = (f"# {NOMBRE}\n\nAuxiliar administrativa\n\n## Experiencia\n{EXPERIENCIAS}\n\n"
            "## Idiomas\nInglés B1\n")
CV_CORTO = ("# Ana Inventada\n\nCamarera\n\n## Experiencia\n**Camarera · Bar Sol · 2020-2022**\n"
            "- Atendí sala y barra\n")
CARTA = ("Hola, equipo de selección de Bar Luna:\nMe interesa la plaza de camarera.\n"
         "En Bar Sol atendí sala y barra.\nUn saludo")


def _texto(pdf: bytes) -> str:
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def test_hay_tres_disenos_y_el_de_siempre_es_el_de_por_defecto():
    assert list(DISENOS) == ["clasico", "acento", "compacto"] and DISENO_POR_DEFECTO == "clasico"
    assert all(d["titulo"] and d["describe"] for d in DISENOS.values())


@pytest.mark.parametrize("diseno", DISENOS)
@pytest.mark.parametrize("cv,nombre", [(CV_CORTO, "Ana Inventada"), (CV_LARGO, NOMBRE)])
def test_el_lector_de_programas_pasa_con_los_tres_disenos(diseno, cv, nombre):
    pdf = generar_pdf(cv, "CV", contacto=CONTACTO.linea(), diseno=diseno)
    assert leer_pdf(pdf, cv, CONTACTO, nombre) == []


@pytest.mark.parametrize("diseno", DISENOS)
def test_la_carta_pasa_con_los_tres_disenos(diseno):
    pdf = generar_pdf(CARTA, "Carta", "carta", contacto=CONTACTO.linea(), nombre=NOMBRE, diseno=diseno)
    assert leer_pdf(pdf, CARTA, CONTACTO, NOMBRE, tipo="carta") == []


def test_un_diseno_desconocido_cae_al_clasico():
    desconocido = generar_pdf(CV_CORTO, "CV", diseno="no-existe")
    clasico = generar_pdf(CV_CORTO, "CV", diseno="clasico")
    assert _texto(desconocido) == _texto(clasico) and len(desconocido) == len(clasico)


def test_los_disenos_se_ven_distintos():
    pdfs = {d: generar_pdf(CV_CORTO, "CV", diseno=d) for d in DISENOS}
    assert len({len(x) for x in pdfs.values()}) == 3
