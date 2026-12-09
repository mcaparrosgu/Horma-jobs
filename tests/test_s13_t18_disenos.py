"""Spec 013 · T18: seis diseños de CV y papelería de la carta, con color de acento de una paleta cerrada;
el lector de programas pasa con todos (RF-13.26, RF-13.26b, RF-10.4b; D-281)."""
import io

import pytest
from pypdf import PdfReader

from horma.schemas.contacto import Contacto
from horma.tools.generar_pdf import (
    DISENO_POR_DEFECTO,
    DISENOS,
    PALETA_CLARA,
    PALETA_OSCURA,
    elegir,
    generar_pdf,
    paletas,
)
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


CON_FI = ("# Ana Inventada\n\nCamarera\n\n## Experiencia\n**Camarera · Bar Sol · 2020-2022**\n"
          "- Orden de la cámara frigorífica con control de fechas; oficina y final de turno\n")
COMBINACIONES = [(n, c) for n, d in DISENOS.items() for c in d["paleta"]]


def _luminancia(hexa: str) -> float:
    canales = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contraste(a: str, b: str) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_hay_seis_disenos_numerados_y_el_de_siempre_es_el_1():
    assert list(DISENOS) == ["1", "2", "3", "4", "5", "6"] and DISENO_POR_DEFECTO == "1"
    assert [d["titulo"] for d in DISENOS.values()] == [
        "Minimalista", "Clásico", "Compacto", "Oscuro", "Cartel", "Centrado"]
    assert all(d["titulo"] and d["describe"] and d["color"] in d["paleta"] for d in DISENOS.values())


def test_las_paletas_son_las_de_mar_y_solo_el_oscuro_usa_la_de_fondo_negro():
    assert [v[1] for v in PALETA_CLARA.values()] == [
        "#2E43B0", "#9B2335", "#1F5F7A", "#3A3F45", "#0E6E66", "#B3125F", "#5A33D6", "#08794F", "#AC4108",
        "#C4262E"]
    assert [v[1] for v in PALETA_OSCURA.values()] == [
        "#EFE8DA", "#B9D3B0", "#A9C8E8", "#F2B99A", "#C9B8EA", "#E6C770", "#E4F25C", "#FF86C8", "#5CF0DC",
        "#FF9F43", "#74A7FF", "#9BF06B"]
    assert [n for n, d in DISENOS.items() if d["paleta"] is PALETA_OSCURA] == ["4"]


@pytest.mark.parametrize("hexa", [v[1] for v in PALETA_CLARA.values()])
def test_cada_color_claro_se_lee_sobre_papel_y_sostiene_la_banda_blanca(hexa):
    assert _contraste(hexa, "#FFFFFF") >= 4.5 and _contraste(hexa, "#EEEAE4") >= 4.5   # texto y banda del 5


@pytest.mark.parametrize("hexa", [v[1] for v in PALETA_OSCURA.values()])
def test_cada_color_oscuro_se_lee_sobre_fondo_negro(hexa):
    assert _contraste(hexa, "#161616") >= 4.5


def test_elegir_acepta_numero_y_color_y_lee_los_ids_antiguos():
    assert elegir("2") == "2:cobalto" and elegir("2:granate") == "2:granate" and elegir("4") == "4:crema"
    assert elegir("clasico") == "1:grafito" and elegir("acento") == "2:cobalto"
    assert elegir("compacto") == "3:grafito"
    assert elegir("2:crema") is None and elegir("4:cobalto") is None and elegir("7") is None
    assert elegir("nada") is None and elegir("") is None and elegir(None) is None
    assert paletas()["4"]["colores"][0] == {"id": "crema", "nombre": "Crema", "hex": "#EFE8DA"}


@pytest.mark.parametrize("diseno", DISENOS)
@pytest.mark.parametrize("cv,nombre", [(CV_CORTO, "Ana Inventada"), (CV_LARGO, NOMBRE)])
def test_el_lector_de_programas_pasa_con_los_seis_disenos(diseno, cv, nombre):
    pdf = generar_pdf(cv, "CV", contacto=CONTACTO.linea(), diseno=diseno)
    assert leer_pdf(pdf, cv, CONTACTO, nombre) == []


@pytest.mark.parametrize("numero,color", COMBINACIONES)
def test_el_lector_pasa_con_cada_color_y_la_fi_no_se_rompe(numero, color):
    pdf = generar_pdf(CON_FI, "CV", contacto=CONTACTO.linea(), diseno=f"{numero}:{color}")
    assert leer_pdf(pdf, CON_FI, CONTACTO, "Ana Inventada") == []
    assert "frigorífica" in _texto(pdf)


@pytest.mark.parametrize("diseno", DISENOS)
def test_la_carta_pasa_con_los_seis_disenos(diseno):
    pdf = generar_pdf(CARTA, "Carta", "carta", contacto=CONTACTO.linea(), nombre=NOMBRE, diseno=diseno)
    assert leer_pdf(pdf, CARTA, CONTACTO, NOMBRE, tipo="carta") == []


def test_un_diseno_o_un_color_desconocido_cae_al_de_fabrica():
    de_fabrica = generar_pdf(CV_CORTO, "CV", diseno=DISENO_POR_DEFECTO)
    for raro in ("no-existe", "1:cielo", "9"):
        pdf = generar_pdf(CV_CORTO, "CV", diseno=raro)
        assert _texto(pdf) == _texto(de_fabrica) and len(pdf) == len(de_fabrica)


def test_un_id_antiguo_da_el_mismo_pdf_que_su_numero():
    assert len(generar_pdf(CV_CORTO, "CV", diseno="acento")) == len(generar_pdf(CV_CORTO, "CV", diseno="2"))


def test_los_disenos_y_los_colores_se_ven_distintos():
    por_diseno = {d: generar_pdf(CV_CORTO, "CV", diseno=d) for d in DISENOS}
    assert len({len(x) for x in por_diseno.values()}) == 6
    assert generar_pdf(CV_CORTO, "CV", diseno="2:cobalto") != generar_pdf(CV_CORTO, "CV", diseno="2:granate")


def test_el_oscuro_pinta_el_fondo_en_cada_pagina():
    pdf = generar_pdf(CV_LARGO, "CV", diseno="4")
    paginas = PdfReader(io.BytesIO(pdf)).pages
    fondo = b"0.0863 0.0863 0.0863 rg"
    assert len(paginas) >= 2 and all(fondo in p.get_contents().get_data() for p in paginas)

