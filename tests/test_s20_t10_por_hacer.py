"""Spec 020, T10 (RF-20.11): «Por hacer», una fila por tarea y un solo botón cada una."""
from pathlib import Path

from tests.test_s16_t06_dictado import _js

ESTATICO = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def test_cada_aviso_agrupado_es_una_fila_con_un_solo_boton_que_lleva_al_dato():
    js = _js("perfil.js")
    fila = js.split("function avisoTarea(a)")[1].split("function filaDeEntrevista")[0]
    assert fila.count('nodo("button"') == 1
    assert '"Añadir"' in fila and '"Corregir"' in fila
    assert "irAlAviso(a)" in fila
    assert "...preguntas.map(pregunta), ...items.map(avisoTarea)" in js


def test_la_entrevista_es_una_fila_con_empezar_o_continuar():
    js = _js("perfil.js")   # la entrevista tiene su página (spec 021, RF-21.16); aquí queda la fila
    assert "boton: TE.tareaEmpezar" in js and "boton: TE.tareaContinuar" in js
    fila = _js("perfil.js").split("function filaDeEntrevista()")[1].split("function actualizarPorHacer")[0]
    assert fila.count('nodo("button"') == 1 and 'location.assign("/entrevista")' in fila
    textos = _js("textos.js")
    assert 'tareaEmpezar: "Empezar"' in textos and 'tareaContinuar: "Continuar"' in textos


def test_corregir_lleva_a_la_vista_y_al_dato_con_el_foco():
    js = _js("perfil.js")
    irA = js.split("function irASeccion(")[1].split("\n}\n")[0]
    assert 'irAVista("tu-perfil", { foco: false })' in irA
    assert "s.tabIndex = -1" in irA and "s.focus({ preventScroll: true })" in irA


def test_sin_tareas_dice_que_el_perfil_esta_al_dia_y_el_contador_suma_las_filas():
    html = (ESTATICO / "perfil.html").read_text(encoding="utf-8")
    assert 'id="al-dia"' in html and "Tu perfil está al día." in html
    js = _js("perfil.js")
    assert '$("al-dia").hidden = total > 0' in js
    assert 'contadores["por-hacer"] = total' in js
