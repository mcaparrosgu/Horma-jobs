"""Spec 020, T18 (RF-20.25, RF-20.26): «Esta sesión» al principio de Cuenta, con el tema y «Salir», y la
cabecera de la usuaria solo con la marca y las pestañas. La de admin no cambia."""
import re
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
USUARIA = ("candidatura", "candidaturas", "configuracion", "ofertas", "perfil")
ADMIN = ("ingesta", "costes", "catalogo", "envios")


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_la_cabecera_de_la_usuaria_solo_lleva_marca_y_pestanas():
    comun = _leer("comun.js")
    cuerpo = comun.split("async function arrancar(")[1].split("\n}\n")[0].split("\r\n}\r\n")[0]
    for fuera in ('"persona"', "salir", "tema", "derecha", "avatar"):
        assert fuera not in cuerpo, fuera
    assert "pintarPersona" not in comun
    for p in USUARIA:
        html = _leer(f"{p}.html")
        assert 'id="derecha"' not in html
        assert ('id="tema"' in html) == (p == "configuracion")   # el tema vive solo en Cuenta
    css = _leer("estilo.css")
    assert ".persona" not in css and ".avatar" not in css   # lo sustituido se borra


def test_cuenta_empieza_por_esta_sesion_con_tema_y_salir_secundarios():
    html = _leer("configuracion.html")
    assert html.index("Esta sesión") < html.index("Tus consentimientos")
    sesion = html.split('aria-labelledby="t-sesion"')[1].split("</section>")[0]
    assert re.search(r'<button id="tema" class="secundario" type="button">', sesion)
    assert re.search(r'<button id="salir" class="secundario" type="button">', sesion)
    js = _leer("configuracion.js")
    assert '$("salir").addEventListener("click"' in js and "/auth/logout" in js and "X-CSRF-Token" in js


def test_la_cabecera_de_admin_sigue_con_tema_y_salir():
    for p in ADMIN:
        html = _leer(f"{p}.html")
        assert 'id="tema"' in html and 'id="salir"' in html, p
    assert "arrancarAdmin" in _leer("comun.js") and '$("salir")' in _leer("comun.js")
