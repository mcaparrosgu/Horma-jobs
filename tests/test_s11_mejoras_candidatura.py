"""S11, mejoras de la pantalla de candidatura: «Dato dudoso» en una tarjeta, «Cómo lo leerán» con su ayuda «?»
y la vista previa también después de aprobar (RF-13.26c)."""
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _js() -> str:
    return (ESTATICOS / "candidatura.js").read_text(encoding="utf-8")


def test_dato_dudoso_es_una_sola_tarjeta_con_la_explicacion_una_vez():
    js = _js()
    assert 'grupoDudoso(de("dudoso"))' in js and 'de("dudoso").map(avisoItem)' not in js
    cuerpo = js.split("function grupoDudoso(items)")[1].split("\n}\n")[0]
    assert "items[0].mensaje" in cuerpo and cuerpo.count("tarjeta alerta") == 1
    assert "DOCUMENTOS[a.documento]" in cuerpo   # cada frase, con CV o Carta


def test_como_lo_leeran_lleva_sus_explicaciones_en_la_ayuda():
    js = _js()
    cuerpo = js.split("function lineaLector(")[1].split("\n}\n")[0]
    assert "ayuda(titulo, queEs" in cuerpo
    assert 'nodo("p", queEs, "suave")' not in cuerpo   # ya no están a la vista


def test_la_vista_previa_sale_antes_y_despues_de_aprobar():
    js = _js()
    assert "function vistasPrevias()" in js
    assert js.count("vistasPrevias()") == 3   # la definición, aprobar y descargas
    descargas = js.split("function descargas()")[1].split("\n}\n")[0]
    assert "fila.append(...previas.enlaces)" in descargas
