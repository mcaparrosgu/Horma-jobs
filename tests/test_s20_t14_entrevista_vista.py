"""Spec 020, T14 y T15 (RF-20.17 a RF-20.22, D-332): la entrevista, hoy en su página (spec 021, RF-21.16)."""
import re

from tests.test_s16_t06_dictado import _js


def _en_curso() -> str:
    return _js("entrevista.js").split("function vistaEnCurso(e)")[1].split("// --- Respuesta sugerida")[0]


def test_en_curso_el_orden_de_arriba_a_abajo_con_un_primario_y_un_secundario():
    codigo = _en_curso()
    orden = ["TE.partes[p.parte]", 'nodo("h3", p.texto, "pregunta-entrevista")', "campo.caja", "fila, ayuda",
             "sugerencia, ideas, salida"]
    posiciones = [codigo.index(c) for c in orden]
    assert posiciones == sorted(posiciones)
    assert codigo.count('"primario"') == 1 and codigo.count("TE.saltar, \"secundario\"") == 1
    assert "TE.ayudaEmpezar" in codigo and "TEXTOS.ideasBoton" in codigo
    assert "TE.noContar" in codigo and "TE.terminar" in codigo
    assert codigo.count('"secundario"') == 1   # la ayuda y la salida van con botones de texto


def test_tus_respuestas_va_plegado_y_el_texto_de_los_botones_es_el_de_la_spec():
    js = _js("entrevista.js")
    assert 'nodo("summary", `${TE.tusRespuestas} (${e.respuestas.length})`)' in js
    t = _js("textos.js")
    assert 'terminar: "Terminar por hoy"' in t and 'sugerenciaBoton: "Ver una orientación"' in t
    assert "avance: (i, n) => `pregunta ${i} de ${n}`" in t and "He terminado" not in t


def test_contar_algo_mas_y_la_lista_solo_tras_la_ultima_pregunta_y_en_hecha():
    js = _js("entrevista.js")
    cargar = js.split("async function cargarEntrevista()")[1].split("function avisoDeEntrevista")[0]
    assert 'if (enCurso) $("entrevista-contar").replaceChildren();' in cargar
    assert "else pintarContarAlgoMas();" in cargar
    assert 'e.estado === "en_curso" && preguntaActual(e)' in cargar


def test_el_aviso_del_modo_del_dictado_sale_al_pulsar_dictar():
    js = _js("dictado.js")
    assert "descargaPendiente ? avisoDeDescarga() : empezar()" in js
    assert 'if (modo === "descargar") return avisoDeDescarga();' not in js


def test_al_cambiar_de_pregunta_el_foco_va_a_la_nueva_y_el_avance_se_anuncia():
    js = _js("entrevista.js")
    assert "h.tabIndex = -1; h.focus();" in js and "enfocarPregunta(enCurso);" in js
    assert 'avanceVivo().textContent = ultimaPregunta && ultimaPregunta !== p.clave ? avance : ""' in js
    html = open("horma/web/static/entrevista.html", encoding="utf-8").read()
    assert re.search(r'id="avance-entrevista"[^>]*aria-live="polite"', html)


def test_terminar_por_hoy_guarda_va_a_perfil_y_deja_la_entrevista_en_curso():
    js = _js("entrevista.js")
    por_hoy = js.split("async function terminarPorHoy(")[1].split("// --- Hecha")[0]
    assert "if (campo.value.trim() && !(await guardarRespuesta(p, campo.value, false))) return;" in por_hoy
    assert '"/api/entrevista/pausar"' in por_hoy and 'location.assign("/perfil")' in por_hoy
    assert "saltadas.clear();" in por_hoy and "/terminar" not in js
