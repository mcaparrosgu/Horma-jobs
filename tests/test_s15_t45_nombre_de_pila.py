"""Spec 015 · T45 (RF-15.43): el nombre de pila se tapa en el saludo y la firma, y solo ahí."""
import pytest

from horma.llm.marcadores import tapar

LUCIA = {"nombre": "Lucía Fernández Gómez"}


@pytest.mark.parametrize("texto", [
    "Un saludo, Lucía", "Atentamente,\n\nLucía", "Fdo.: Lucía", "Gracias por su tiempo, Lucía", "Soy Lucía",
    "me llamo lucía", "Lucia F. Gomez", "Quedo disponible.\nUn cordial saludo,\nLucía", "Cartas\n**Lucía**"])
def test_se_tapa(texto):
    tapado, mapa = tapar(texto, LUCIA)
    assert "luc" not in tapado.lower(), tapado
    repuesto = tapado
    for marcador, forma in mapa.items():
        repuesto = repuesto.replace(marcador, forma)
    assert repuesto == texto   # las citas casan (RT-08)


def test_un_nombre_que_tambien_es_palabra():
    assert "Mar" not in tapar("Un saludo,\nMar", {"nombre": "Mar Caparrós"})[0]


@pytest.mark.parametrize("nombre,texto", [
    ("Mar Caparrós", "Trabajé en el Hotel Mar"), ("Mar Caparrós", "Turismo en el Mar Menor"),
    ("Rosa Ruiz", "Catálogo en color Rosa"), ("Pilar Sanz", "Prácticas en el Colegio El Pilar"),
    ("Clara Sanz", "soy clara y directa"), ("Lucía Fernández", "Lucía vive en Madrid"),
    ("Mar Caparrós", "Atentamente, marketing y ventas")])
def test_no_se_tapa(nombre, texto):
    assert tapar(texto, {"nombre": nombre})[0] == texto
