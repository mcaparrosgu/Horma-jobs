"""La limpieza puede alargar un texto ya recortado y la API rechaza el lote entero (D-303)."""
from horma.ingesta.limpiar import oferta_limpia
from horma.tools.normalizar import MAX_TEXTO


def test_el_texto_limpio_no_pasa_del_maximo_de_la_api():
    item = {"id": "1", "titulo": "Convocatoria", "descripcion": "a@b.es " * 4000}
    o = oferta_limpia(item, {"id": "id", "titulo": "titulo", "descripcion": "descripcion"})
    assert len(o.texto) <= MAX_TEXTO
