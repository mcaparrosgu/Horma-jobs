"""Spec 021, T04 (RF-21.21 a 21.24 y 21.60): Cuenta en dos bloques y la página «Envío automático»."""
import asyncio
import logging
import re
from base64 import b64decode
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import IdentidadFalsa, archivos, entrar  # noqa: F401

from horma.web.auth.identidad import IdentidadGoogle
from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def test_cuenta_dice_quien_eres_tu_horma_y_privacidad():
    html = _leer("configuracion.html")
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == [
        "Tu cuenta", "Tu Horma", "Tus compras", "Correo con tus ofertas nuevas",
        "Privacidad y datos"]
    quien, resto = html.split(">Tu Horma</h2>")
    horma, datos = resto.split(">Privacidad y datos</h2>")
    assert 'id="salir"' in quien
    assert 'href="/envio-automatico"' in horma and 'id="codigo"' in horma and 'id="correo-ofertas"' in horma
    for trozo in ('id="consentimientos"', "/api/cuenta/descarga", 'id="borrar"', 'href="/privacidad"',
                  'href="/proveedores"', 'href="/condiciones"', 'href="/aviso-legal"'):
        assert trozo in datos, trozo
    assert "<details" not in datos   # sin plegar (RF-21.60)
    assert 'id="lista-compras"' in html   # «Tus compras» (RF-19.14)
    assert "ajustes-envio" not in html and "ajustes-entrevista" not in html
    js = _leer("configuracion.js")
    for trozo in ("formularioCodigo(", "/api/cuenta/baja", "/retirar", "/auth/logout"):
        assert trozo in js, trozo


def test_el_codigo_usa_la_misma_pieza_en_el_uso_y_en_cuenta():
    uso = _leer("uso.js")
    assert "function formularioCodigo(" in uso and uso.count('"/api/pase/codigo"') == 1
    html = _leer("configuracion.html")
    assert html.index("textos.js") < html.index("uso.js") < html.index("configuracion.js")


def test_el_enlace_antiguo_lleva_a_la_pagina_nueva():
    assert 'location.hash === "#ajustes-envio"' in _leer("configuracion.js")
    assert 'location.replace("/envio-automatico")' in _leer("configuracion.js")
    assert 'ver.href = "/envio-automatico"' in _leer("pendientes.js")


def test_tres_secciones():
    html = _leer("envio-automatico.html")
    assert '<h1 class="titulo-pantalla">Envío automático</h1>' in html
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == ["Cuándo", "Qué puestos", "Respuestas y permisos"]
    assert html.index("textos.js") < html.index("envio.js") < html.index("envio-automatico.js")


# Lista cerrada: todo lo que se podía cambiar en Cuenta, en uno de los dos sitios (o en Entrevista, RF-21.24).
EN_ENVIO = ["cambiarEnvio(", "compatibilidad_minima", "tope_diario", "ajuste({ hora", "ajuste({ dias",
            "ajuste({ reutilizar", '"/api/envio/puestos", "PUT"', '/api/envio/puestos?puesto=',
            '"/api/envio/permiso", "PUT"', '"/api/envio/guardar-datos", "PUT", { activo, version',
            "TEXTOS.envio.copiar", "e.pausado", '"/api/envio/parar", "POST"', '"/entrevista"']


def test_nada_de_lo_que_se_cambiaba_en_cuenta_se_pierde():
    envio = _leer("envio-automatico.js")
    for trozo in EN_ENVIO:
        assert trozo in envio, trozo
    entrevista = _leer("entrevista.js") + _leer("entrevista.html")
    assert 'id="dificiles"' in entrevista and '"/api/entrevista/ajustes"' in entrevista
    assert "dificiles" not in _leer("configuracion.js")


def test_un_solo_interruptor_del_envio_en_toda_la_web():
    quien = [f.name for f in ESTATICOS.glob("*.js") if "cambiarEnvio(" in f.read_text(encoding="utf-8")]
    assert sorted(quien) == ["envio-automatico.js", "envio.js"]   # envio.js la define
    for f in ESTATICOS.glob("*.html"):
        assert 'id="envio-activo"' not in f.read_text(encoding="utf-8"), f.name
    assert "TEXTOS.envio.interruptor" not in _leer("ofertas.js")


def test_la_ventana_de_activacion_igual_con_los_textos_del_servidor_sin_plegar():
    js = _leer("envio.js")
    assert "textos.append(...estado.textos.envio.map" in js
    assert re.search(r"cuerpo\.replaceChildren\(.*?textos, entran", js, re.S)
    assert "activo && !e.datos.consentido) return pedirActivacion(e.datos, true)" in js


def test_los_textos_de_permiso_y_de_datos_van_enteros_antes_de_su_control():
    js = _leer("envio-automatico.js")
    assert js.index("e.textos.permiso_trabajo[0]") < js.index("const filas")
    partes = js.split("function partesDeRespuestas")[1]
    assert partes.index("textoDatos") < partes.index("datos,")
    assert "e.textos.guardar_datos_envio[0]" in js and "details" not in js


@pytest.mark.bd
def test_la_pagina_de_envio_pide_sesion(app):
    c, _h, _u = entrar(app, "ana")
    assert c.get("/envio-automatico").status_code == 200
    r = TestClient(app, follow_redirects=False).get("/envio-automatico")
    assert r.status_code == 302 and r.headers["location"] == "/"


# --- «Con qué cuenta se ha entrado» (RF-21.21, D-409): el correo verificado, solo en la cookie ----------
CORREO = "persona.de.prueba@example.com"


class IdentidadConCorreo(IdentidadFalsa):
    async def sub_desde_callback(self, request) -> str:
        request.state.correo_google = CORREO   # fuera de la URL: el cliente de pruebas la registra
        return await super().sub_desde_callback(request)


@pytest.fixture
def con_correo(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadConCorreo())


@pytest.mark.bd
def test_el_correo_va_en_la_sesion_y_desaparece_con_ella(con_correo, caplog):
    caplog.set_level(logging.DEBUG)
    c, h, _u = entrar(con_correo, "ana")
    assert c.get("/api/yo").json()["correo"] == CORREO
    assert CORREO not in caplog.text   # ni en registros
    assert c.post("/auth/logout", headers=h).status_code == 204
    assert "horma_sesion" not in c.cookies


@pytest.mark.bd
def test_con_la_baja_pedida_el_correo_sale_de_todas_las_sesiones(con_correo):
    uno, h, _u = entrar(con_correo, "ana")
    otro, _h, _u2 = entrar(con_correo, "ana")
    assert uno.post("/api/cuenta/baja", headers=h, json={"confirmacion": "borrar"}).status_code == 204
    assert "horma_sesion" not in uno.cookies
    otro.get("/cuenta")
    assert CORREO not in _sesion(otro)
    nuevo = TestClient(con_correo, follow_redirects=False)   # entrar con la baja pedida no lo guarda
    assert nuevo.get("/auth/google/callback?code=ana").status_code == 302
    assert CORREO not in _sesion(nuevo)


def _sesion(cliente) -> str:
    return b64decode(cliente.cookies["horma_sesion"].split(".")[0]).decode("utf-8")


def test_sin_correo_verificado_no_se_guarda_nada():
    info = {"sub": "s", "email": CORREO}

    async def token(_request):
        return {"userinfo": info}

    identidad = IdentidadGoogle.__new__(IdentidadGoogle)
    identidad._oauth = SimpleNamespace(google=SimpleNamespace(authorize_access_token=token))
    for verificado, esperado in ((True, CORREO), (False, None), (None, None)):
        info.pop("email_verified", None)
        if verificado is not None:
            info["email_verified"] = verificado
        peticion = SimpleNamespace(state=SimpleNamespace())
        asyncio.run(identidad.sub_desde_callback(peticion))
        assert getattr(peticion.state, "correo_google", None) == esperado, verificado


def test_cuenta_dice_con_que_correo_se_ha_entrado():
    js = _leer("configuracion.js")
    assert "yo.correo" in js and "entras con Google" in js
    assert "Has entrado con tu cuenta de Google." in _leer("configuracion.html")


def test_ofertas_no_deja_la_linea_del_envio_sin_pregunta():
    assert '<div id="envio" class="bloque-envio" hidden>' in _leer("ofertas.html")
    linea = '$("envio").hidden = caja.hidden = !(r.datos.activo && r.datos.filtros_cambiados);'
    assert linea in _leer("ofertas.js")


def test_la_politica_dice_que_el_correo_va_en_la_cookie():
    texto = " ".join(_leer("privacidad.html").split())
    assert ("puedes cambiarlos. Tu correo de Google también va en la cookie de tu sesión, "
            "para enseñártelo en Cuenta; dura 7 días como mucho.</p>") in texto
