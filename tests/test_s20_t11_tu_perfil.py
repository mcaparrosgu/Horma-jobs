"""Spec 020, T11 (RF-20.12): «Tu perfil», con cada aviso junto a su dato."""
from tests.test_s16_t06_dictado import _js


def test_un_aviso_de_una_experiencia_sale_bajo_ella_con_su_accion_dar_por_visto_e_ideas():
    js = _js("perfil.js")
    colocar = js.split("function colocarAvisos()")[1].split("function avisoColocado")[0]
    assert "lista.children[indice]" in colocar and "poner(experiencia, avisoFila(a))" in colocar
    fila = js.split("function avisoFila(a)")[1].split("// «Por hacer»")[0]
    assert '"Dar por visto"' in fila and "TEXTOS.ideasBoton" in fila and 'boton("Corregir"' in fila


def test_un_grupo_va_al_principio_de_su_seccion_y_los_de_documentos_en_documentos():
    colocar = _js("perfil.js").split("function colocarAvisos()")[1].split("function avisoColocado")[0]
    assert "poner(lista, avisoFila(a), true)" in colocar
    assert '$("aviso-largo")' in colocar and 'poner($("cvs"), avisoFila(a), true)' in colocar


def test_dar_por_visto_recarga_los_avisos_y_con_ello_quita_la_fila_de_por_hacer():
    js = _js("perfil.js")
    ver = js.split("async function verAviso(a)")[1].split("\n}\n")[0]
    assert "await cargarAvisos(" in ver
    cargar = js.split("async function cargarAvisos(preguntas)")[1].split("\n}\n")[0]
    assert "actualizarPorHacer();" in cargar and "colocarAvisos();" in cargar
