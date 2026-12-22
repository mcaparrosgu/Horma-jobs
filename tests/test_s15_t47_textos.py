"""Spec 015 · T47 (RF-15.2, 15.20, 15.46): ningún texto promete quitar, no guardar o no enviar todos los
datos delicados; dicen «los que detectamos»."""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "horma" / "web"


def _leer(nombre: str) -> str:
    return " ".join((WEB / "static" / nombre).read_text(encoding="utf-8").split())


def test_no_queda_ninguna_promesa_absoluta():
    for ruta in (WEB / "static").glob("*.*"):
        if ruta.suffix not in (".html", ".js"):
            continue
        texto = " ".join(ruta.read_text(encoding="utf-8").split()).lower()
        assert not re.search(r"no guarda(mos)? (los )?datos delicados", texto), ruta.name
        assert not re.search(r"sin guardar datos delicados", texto), ruta.name
        assert not re.search(r"sale en tus cv y cartas; la ia no lo ve", texto) or "nombre completo" in texto


def test_los_textos_son_los_de_la_spec():
    assert "Tu nombre completo (sale en tus CV y cartas; la IA no lo ve)" in _leer("perfil.html")
    assert "las líneas con datos delicados que detectamos" in _leer("perfil.html")
    assert "Puede escaparse alguna: mejor no los incluyas." in _leer("perfil.html")
    assert "quita los datos delicados que detecta." in _leer("index.html")
    politica = _leer("privacidad.html")
    for frase in ("quitamos tu nombre completo, tu contacto y tu dirección", "<h2>Tus voluntariados</h2>",
                  "Si detectamos un dato delicado, no se le envía.", "sin tu nombre completo ni tu contacto",
                  "Las detecta un programa y puede escaparse alguna: mejor no las incluyas."):
        assert frase in politica, frase
    assert "sin tu nombre completo ni tu contacto y sin los datos delicados que detectamos" in _leer(
        "proveedores.html")
    textos = _leer("textos.js")
    assert "Horma quita los datos delicados que detecta, pero puede escaparse alguno." in textos
    assert "Hemos quitado esto porque parece un dato delicado. Si hace falta, escríbelo sin él." in textos
    assert "Si alguna línea hace falta, escríbela en tu perfil sin el dato delicado." in textos
