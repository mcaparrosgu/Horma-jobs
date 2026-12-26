"""La entrevista como conversación (spec 021, T07; RF-21.33 a 21.39), sobre lo que sigue de la 020 (D-332).
El comportamiento en un navegador: `tests/entrevista_navegador.js`."""
import re

from tests.test_s16_t06_dictado import _js


def _en_curso() -> str:
    return _js("entrevista.js").split("function vistaEnCurso(e)")[1].split("// --- Respuesta sugerida")[0]


def test_en_curso_chips_encima_de_la_caja_y_la_salida_debajo():
    codigo = _en_curso()
    orden = ['nodo("h3", p.texto, "pregunta-entrevista")', "chips, sugerencia, ideas", "campo.caja",
             "TE.soloProfesional", "fallo, salida"]
    posiciones = [codigo.index(c) for c in orden]
    assert posiciones == sorted(posiciones)
    assert "botonEnviar: TE.guardarSeguir" in codigo and "TEXTOS.ideasBoton" in codigo
    assert "TE.saltar" in codigo and "TE.noContar" in codigo and "TE.terminar" in codigo


def test_los_textos_son_los_de_la_spec():
    t = _js("textos.js")
    textos = ('terminar: "Terminar por hoy"', 'sugerenciaBoton: "Dame una orientación"', 'saltar: "Saltar"',
              "avance: (i, n) => `Pregunta ${i} de ${n}`", 'soloProfesional: "Cuenta solo lo profesional"',
              'reintentar: "Reintentar"')
    for texto in textos:
        assert texto in t, texto
    assert "He terminado" not in t and "Tus respuestas" not in t and "¿Te cuesta empezar?" not in t


def test_contar_algo_mas_solo_tras_la_ultima_pregunta_y_en_hecha():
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
    assert "await guardarRespuesta(p, campo.value, false)" in por_hoy
    assert '"/api/entrevista/pausar"' in por_hoy and 'location.assign("/perfil")' in por_hoy
    assert "saltadas.clear();" in por_hoy and "/terminar" not in js
