"""Spec 011, T54: «Tu dirección de Horma» y «Trae tus alertas» (RF-11.36i y 11.36j, D-215 y D-309). Con
correos inventados en una carpeta."""
# ruff: noqa: F811 - fixtures importadas
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste, eml  # noqa: F401
from test_s11_envio_g_procesar import escenario  # noqa: F401
from test_s11_t50_reconocer import ses
from test_s11_t51_alertas_guardar import alerta, llega

from horma.tools.alertas.reconocer import reconocer
from horma.web import correo_usuaria
from horma.web.db import sesion_de

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
REMITENTES = {"indeed": "donotreply@jobalert.indeed.com", "linkedin": "jobalerts-noreply@linkedin.com",
              "infojobs": "ofertas@push.infojobs.net"}


def _leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


@pytest.fixture
def salidos(monkeypatch):
    """Los correos que Horma manda al usuario."""
    lista = []
    monkeypatch.setattr(correo_usuaria, "enviar", lambda destino, asunto, cuerpo, *a, **k: lista.append(
        (destino, asunto, cuerpo)) or True)
    return lista


@pytest.mark.bd
def test_crear_la_direccion_no_activa_el_envio_y_activarlo_usa_la_misma(app, motor_app):
    c, h, u = entrar(app, "ana")
    with sesion_de(motor_app, u) as s:
        s.execute(text("""update usuarias set contacto =
            '{"nombre": "Lucía Ramos", "correo": "lucia@ejemplo.test"}'::jsonb where id = :u"""), {"u": u})
    direccion = c.post("/api/envio/direccion", headers=h).json()["direccion"]
    estado = c.get("/api/envio").json()
    assert (estado["activo"], estado["consentido"], estado["direccion"]) == (False, False, direccion)
    with sesion_de(motor_app, u) as s:
        assert not s.execute(text("select 1 from consentimientos where tipo = 'envio'")).first()
    assert _activar(c, h).status_code == 204
    assert c.get("/api/envio").json()["direccion"] == direccion


@pytest.mark.bd
def test_el_estado_de_cada_portal_antes_de_la_primera_alerta(app):
    c, _h, _u = entrar(app, "ana")
    datos = c.get("/api/alertas").json()
    assert datos["direccion"] is None and datos["correo"] is None
    assert datos["portales"] == {p: {"ultima": None, "nueva": False} for p in REMITENTES}


@pytest.mark.bd
def test_la_primera_alerta_de_un_portal_avisa_una_sola_vez(app, escenario, salidos):
    motor, u, _, direccion, buzon = escenario
    llega(motor, buzon, "una", alerta(direccion))
    ((destino, asunto, cuerpo),) = salidos
    assert destino == "lucia@ejemplo.test" and asunto == "Ya llega tu alerta de Indeed"
    assert "De mis alertas" in cuerpo and direccion not in cuerpo
    c = TestClient(app)
    c.get("/auth/google/callback?code=ana")
    portales = c.get("/api/alertas").json()["portales"]
    assert portales["indeed"]["nueva"] and portales["indeed"]["ultima"]
    assert portales["linkedin"] == {"ultima": None, "nueva": False}
    llega(motor, buzon, "otra", alerta(direccion))
    assert len(salidos) == 1
    assert c.get("/api/alertas").json()["portales"]["indeed"]["ultima"] >= portales["indeed"]["ultima"]
    csrf = {"X-CSRF-Token": c.get("/api/yo").json()["csrf"]}
    assert c.put("/api/perfil/avisos/visto", headers=csrf,
                 json={"clave": "alerta-vista:indeed", "huella": "si"}).status_code == 200
    assert c.get("/api/alertas").json()["portales"]["indeed"]["nueva"] is False


@pytest.mark.bd
def test_una_alerta_sin_ofertas_no_cuenta_como_llegada(escenario, salidos):
    motor, u, _, direccion, buzon = escenario
    extra = f"Authentication-Results: {ses('indeed.com')}\r\n"
    llega(motor, buzon, "vacia", eml(de="alerta@indeed.com", para=direccion, asunto="Aviso",
                                     cuerpo="Sin ofertas hoy.", extra=extra))
    assert not salidos
    with sesion_de(motor, u) as s:
        assert not s.execute(text("select 1 from avisos_vistos where clave like 'alerta%'")).first()


@pytest.mark.bd
def test_la_pagina_pide_sesion(app):
    c, _h, _u = entrar(app, "ana")
    assert c.get("/alertas-de-empleo").status_code == 200
    r = TestClient(app, follow_redirects=False).get("/alertas-de-empleo")
    assert r.status_code == 302 and r.headers["location"] == "/"


def test_cuenta_enlaza_la_pagina_en_tu_horma():
    horma = _leer("configuracion.html").split(">Tu Horma</h2>")[1].split("</section>")[0]
    assert 'href="/alertas-de-empleo"' in horma


def test_la_guia_filtra_por_la_direccion_completa_que_envia_cada_portal():
    js = _leer("textos.js")
    for portal, remitente in REMITENTES.items():
        assert f'{portal}: "{remitente}"' in js, portal
        assert reconocer(remitente, ses(remitente.split("@")[1])) == portal
    assert "Redirigir a" in js                    # «Reenviar a» de Outlook cambia el remitente
    assert re.search(r"código de confirmación", js)


def test_cada_captura_de_la_guia_lleva_texto_alternativo():
    pagina = _leer("alertas-empleo.js")
    assert "img.alt = paso.alt" in pagina
    for imagen in re.finditer(r'\{[^{}]*imagen: "[^"]+"[^{}]*\}', _leer("textos.js")):
        assert re.search(r'alt: "[^"]{10,}"', imagen[0]), imagen[0]


def test_la_pagina_solo_tiene_un_boton_de_color_y_tres_pestanas():
    html, js = _leer("alertas-empleo.html"), _leer("alertas-empleo.js")
    assert '<h1 class="titulo-pantalla">Alertas de empleo</h1>' in html
    assert html.index("textos.js") < html.index("comun.js") < html.index("alertas-empleo.js")
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == ["Tu dirección de Horma", "Trae tus alertas"]
    assert 'role="tablist"' in html and '"tabpanel"' in js
    # «Copiar» es secundario; el único de color es «Crear mi dirección», que no sale a la vez.
    assert '"secundario"' in js
