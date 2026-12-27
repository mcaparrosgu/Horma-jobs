"""Spec 021, T09: la portada (RF-21.44 a 21.47)."""

import re
import struct
from pathlib import Path

ESTATICOS = Path(__file__).parent.parent / "horma" / "web" / "static"
PORTADA = " ".join((ESTATICOS / "index.html").read_text(encoding="utf-8").split())


def test_el_orden_de_los_apartados():
    hitos = ["<h1", 'href="/auth/google/login"', 'src="/static/portada/oferta.png"', "Sabes por qué encaja",
             "Tu CV y tu carta para cada oferta", "Una entrevista que te pregunta lo que tu CV no cuenta",
             'id="t-garantias"', 'id="t-empezar"', 'id="t-precios"', 
             "Puedes descargar tus datos", "pie-legal"]
    sitios = [PORTADA.index(h) for h in hitos]
    assert sitios == sorted(sitios)
    garantias = PORTADA.split('id="t-garantias"')[1].split("</section>")[0]
    assert garantias.count("<li>") == 3


def test_la_linea_de_al_entrar_acompana_a_cada_boton_de_entrar():
    botones = PORTADA.split('href="/auth/google/login"')[1:]
    assert len(botones) == 2   # arriba y en «Cómo empezar»; la cabecera, sin botón
    for resto in botones:
        assert resto.split("</a>", 1)[1].strip().startswith('<p class="suave">Al entrar aceptas las ')


def test_cada_imagen_tiene_texto_alternativo_medidas_y_su_version_oscura():
    imagenes = re.findall(r"<img [^>]*>", PORTADA)
    assert len(imagenes) == 8
    for img in imagenes:
        a = dict(re.findall(r'([a-z]+)="([^"]*)"', img))
        assert a["alt"].strip() and a["loading"] == "lazy" and a["src"].startswith("/static/portada/")
        cabecera = (ESTATICOS / a["src"].removeprefix("/static/")).read_bytes()[:24]
        ancho, alto = struct.unpack(">II", cabecera[16:24])
        assert (int(a["width"]) * 2, int(a["height"]) * 2) == (ancho, alto)   # capturadas al doble
        assert a["class"] in ("img-clara", "img-oscura")


def test_los_precios_con_iva_y_sin_venta():
    precios = PORTADA.split('id="t-precios"')[1].split("</section>")[0]
    assert "Todavía no se vende" in precios and precios.count("(IVA incluido)") == 2


def test_no_promete_nada_que_horma_no_haga_ni_pide_nada_de_fuera():
    assert "envíala por mí" not in PORTADA.lower() and "envío automático" not in PORTADA.lower()
    assert not re.search(r'(src|href)="(https?:)?//', PORTADA)


def test_el_formulario_de_avisame_va_separado():
    css = (ESTATICOS / "estilo.css").read_text(encoding="utf-8")
    assert "#avisame-form:not([hidden]){ display: grid; gap: 12px;" in css
