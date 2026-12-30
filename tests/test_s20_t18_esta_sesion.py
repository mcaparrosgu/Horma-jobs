"""Spec 020, T18 (RF-20.25), con los cambios de la 021: «Esta sesión» al principio de Cuenta,
con «Salir»; el tema, en el menú (RF-21.14). La cabecera de admin no cambia."""
import re
from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
USUARIA = ("candidatura", "candidaturas", "configuracion", "entrevista", "envio-automatico", "alertas-empleo",
           "ofertas",
           "perfil")
ADMIN = ("ingesta", "costes", "catalogo", "envios")


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_la_cabecera_de_la_usuaria_no_lleva_persona_ni_salir():
    # La marca, el menú y el tema (spec 021, RF-21.11 y 21.14); «Salir» sigue en Cuenta.
    comun = _leer("comun.js")
    cuerpo = comun.split("async function arrancar(")[1].split("\n}\n")[0]
    for fuera in ('"persona"', "salir", "derecha", "avatar"):
        assert fuera not in cuerpo, fuera
    assert "pintarPersona" not in comun
    for p in USUARIA:
        html = _leer(f"{p}.html")
        assert 'id="derecha"' not in html and 'id="tema"' not in html
    css = _leer("estilo.css")
    assert ".persona" not in css and ".avatar" not in css   # lo sustituido se borra


def test_cuenta_empieza_por_esta_sesion_con_salir_secundario():
    html = _leer("configuracion.html")
    assert html.index('id="cuenta-quien"') < html.index('id="consentimientos"')
    sesion = html.split('aria-labelledby="cuenta-quien"')[1].split("</section>")[0]
    assert re.search(r'<button id="salir" class="secundario" type="button">', sesion)
    js = _leer("configuracion.js")
    assert '$("salir").addEventListener("click"' in js and "/auth/logout" in js and "X-CSRF-Token" in js


def test_la_cabecera_de_admin_sigue_con_tema_y_salir():
    for p in ADMIN:
        html = _leer(f"{p}.html")
        assert 'id="tema"' in html and 'id="salir"' in html, p
    assert "arrancarAdmin" in _leer("comun.js") and '$("salir")' in _leer("comun.js")
