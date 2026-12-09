"""011, parte 2, bloque B (T16 y T17): lo que se puede comprobar de las pantallas sin navegador."""
import pytest
from test_f6_rediseno import PROHIBIDAS, leer


def test_las_dos_pantallas_cargan_la_ventana_comun_antes_que_su_guion():
    for pantalla in ("ofertas", "configuracion"):
        html = leer(f"{pantalla}.html")
        assert html.index("textos.js") < html.index("envio.js") < html.index(f"{pantalla}.js")


def test_el_interruptor_va_fuera_del_formulario_de_guardar_y_buscar():
    html = leer("ofertas.html")
    assert html.index('id="guardar-busca"') < html.index("</form>", html.index('id="formulario-busca"')) \
        < html.index('id="envio-activo"') < html.index("</details>")


def test_la_ventana_no_deja_activar_sin_correo():
    assert "activar.disabled = !estado.correo" in leer("envio.js")


@pytest.mark.parametrize("texto, prohibido", [
    ("Horma puede aplicar por ti", True), ("Automatizar el envío", True), ("¿Lo aplico también?", False)])
def test_las_palabras_prohibidas_del_envio(texto, prohibido):
    assert bool(PROHIBIDAS.search(texto)) is prohibido
