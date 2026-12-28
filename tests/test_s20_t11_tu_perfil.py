"""Spec 020, T11 (RF-20.11 y 20.12, D-425): los avisos, solo en «Por hacer»; junto al dato, el motivo al llegar."""
from tests.test_s16_t06_dictado import _js


def _funcion(cabecera: str) -> str:
    return _js("perfil.js").split(cabecera)[1].split("\n}\n")[0]


def test_la_fila_de_por_hacer_lleva_un_boton_y_dar_por_visto_e_ideas_como_enlaces():
    fila = _funcion("function avisoTarea(a)")
    assert 'boton("Dar por visto", () => verAviso(a), "boton-texto")' in fila
    assert 'boton(TEXTOS.ideasBoton, () => mostrarIdeas(ideas, unica), "boton-texto")' in fila
    assert "preguntarTipoDeHueco(li, acciones, a)" in fila and '"Corregir"' in fila and '"Elegir"' in fila


def test_junto_a_los_datos_no_hay_avisos_fijos():
    js = _js("perfil.js")
    assert "function avisoFila" not in js and "function colocarAvisos" not in js
    assert "aviso-colocado" not in js
    cargar = _funcion("async function cargarAvisos(preguntas)")
    assert "actualizarPorHacer();" in cargar and "quitarMotivos();" in cargar
    assert '$("aviso-largo")' in cargar and "eleccionLongitud(largo)" in cargar   # RF-10.5d: su elección, en Documentos


def test_al_llegar_desde_corregir_el_motivo_sale_junto_al_dato_con_el_foco():
    assert "mostrarMotivo(a," in _funcion("function irAlAviso(a)")
    assert "mostrarMotivo(a, clave)" in _funcion("function preguntarTipoDeHueco(li, acciones, a)")
    mostrar = _funcion("function mostrarMotivo(a, clave)")
    assert ".focus(" in mostrar and "a.elementos.filter" in mostrar   # en un grupo, junto a cada experiencia
    motivo = _funcion("function motivo(a, texto, indice = null)")
    assert "TEXTOS.ejemplosCifras" in motivo and "mostrarIdeas(ideas, indice)" in motivo


def test_el_motivo_se_quita_al_cambiar_de_pestana():
    assert "quitarMotivos();" in _funcion("function mostrarVista(")


def test_dar_por_visto_recarga_los_avisos_y_con_ello_quita_la_fila_de_por_hacer():
    assert "await cargarAvisos(" in _funcion("async function verAviso(a)")
