"""Spec 020, bloque R: las once rápidas de F23 (RF-20.1 a 20.5)."""
from pathlib import Path

from tests.test_s16_t06_dictado import _js

ESTATICO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
VIEJOS = ["Ambiguo", "Clasificación: ${etiqueta(t.sector)}", '"Otros"]]', "Ver la regla", "Marcar la casilla",
          "solo lo das tú", "No dice el contrato", "Sueldo que no se puede comparar", '"Misma pregunta"']


def _css() -> str:
    return (ESTATICO / "estilo.css").read_text(encoding="utf-8")


def test_ningun_texto_viejo_queda():
    todo = "".join(p.read_text(encoding="utf-8") for p in [*ESTATICO.glob("*.js"), *ESTATICO.glob("*.html")])
    todo += (ESTATICO.parent.parent / "tools" / "evaluar_condiciones.py").read_text(encoding="utf-8")
    assert [v for v in VIEJOS if v in todo] == []


def test_el_boton_de_tema_dice_a_cual_cambia():
    assert 'esOscuro() ? "Cambiar a tema claro" : "Cambiar a tema oscuro"' in _js("tema.js")


def test_parar_todo_es_secundario_en_candidaturas_y_en_envio_automatico():
    assert 'botonDePendiente(t.pararTodo, "secundario"' in _js("pendientes.js")
    assert 'avisar(TEXTOS.envio.parado);\n      }, "secundario")' in _js("envio-automatico.js")


def test_el_foco_no_queda_bajo_la_cabecera():
    assert "html{ scroll-padding-top:" in _css()


def test_un_contador_vacio_no_mueve_el_chevron():
    # las rápidas 1 y 9 dejan de hacer falta con el menú de apartados (RF-20.5, 1 y 9; spec 020, T09)
    assert "details > summary:has(> .estado:not(:empty):not([hidden]))::after" in _css()


def test_en_el_movil_un_boton_largo_ocupa_su_fila_y_el_primario_va_primero():
    assert ".largo{ grid-column: 1 / -1; }" in _css()
    assert "length > 14" in _js("comun.js")
    assert ".detalle .acciones :is(.primario-mov," in _css()


def test_la_lista_vacia_dice_donde_estan_las_ofertas():
    js = _js("ofertas.js")
    assert "No hay ofertas nuevas. Tienes ${conCandidatura} con candidatura" in js
    assert 'mostrarVista("candidatura")' in js


def test_la_pregunta_en_curso_es_un_encabezado_con_su_clase():
    assert 'nodo("h3", p.texto, "pregunta-entrevista")' in _js("entrevista.js")
    regla = _css().split(".pregunta-entrevista{")[1].split("}")[0]
    assert "font-size: 21px" in regla and "font-weight: 600" in regla and "text-transform" not in regla
    html = (ESTATICO / "entrevista.html").read_text(encoding="utf-8")
    assert '<label class="casilla"><input id="dificiles"' in html


def test_reutilizar_respuestas_es_una_sola_eleccion():
    js = _js("envio.js")
    assert 'i.type = "radio";' in js and 'nodo("legend", TEXTOS.envio.reutilizar)' in js
    assert '["nunca", TEXTOS.envio.nunca, []]' in js and '["misma", "parecida"]' in js
