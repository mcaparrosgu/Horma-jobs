"""Spec 019, T02 (RF-19.20, RF-19.21): condiciones de uso en `/condiciones`, sin sesión; la parte del pago,
solo con el cobro encendido para quien la lee."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma import config
from horma.web import legal
from horma.web.main import crear_app

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
SIN_COBRO = "Hoy Horma no cobra: el pase llega con un código."
AVISO_IA = ("Horma redacta con IA (Claude) a partir de tus datos. La ley europea hace que ese "
            "texto pueda llevar una marca invisible. Revísalo y hazlo tuyo: lo firmas tú.")
SIN_QUITAR_MARCA = "No uses Horma ni otras herramientas para quitar esa marca."


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()
    yield poner
    config.ajustes.cache_clear()


def texto_de(cliente) -> str:
    r = cliente.get("/condiciones")
    assert r.status_code == 200
    return " ".join(r.text.split())


@pytest.mark.bd
def test_con_el_cobro_apagado_de_fabrica_no_hay_precios(app, ajuste):
    ajuste(HORMA_RESPONSABLE_NOMBRE="Responsable de Prueba")
    c = TestClient(app)
    t = texto_de(c)
    assert SIN_COBRO in t
    assert "€" not in t and "Stripe" not in t
    d = c.get("/api/legal").json()
    assert d["responsable"]["nombre"] == "Responsable de Prueba"
    assert d["condiciones"]["version"] == legal.CONDICIONES["version"]
    assert 'data-responsable="nombre"' in t and 'data-condiciones="version"' in t


@pytest.mark.bd
def test_dice_el_aviso_de_la_ia_y_los_valores_de_los_planes(app):
    t = texto_de(TestClient(app))
    assert AVISO_IA in t and SIN_QUITAR_MARCA in t
    assert t.index(AVISO_IA) < t.index(SIN_QUITAR_MARCA)
    assert "Pagas por los CV y las cartas que preparamos. Ver las ofertas es gratis siempre." in t
    assert "30 días con 20 candidaturas" in t and "5 candidaturas que no caducan" in t
    assert "10 ofertas" in t and "{" not in t


@pytest.mark.bd
def test_con_el_cobro_real_sale_la_parte_del_pago_y_otra_version(app, ajuste):
    ajuste(HORMA_COBRO_MODO="real")
    c = TestClient(app)
    t = texto_de(c)
    assert SIN_COBRO not in t
    cierre = "Si Horma cierra, te devolvemos las candidaturas de paquete sin usar."
    for frase in ("IVA incluido", "Stripe", "12,99 €", "3,99 €", "11,05 €", "2,40 €", "14 días",
                  "Desistir del contrato aquí", cierre):
        assert frase in t
    version = c.get("/api/legal").json()["condiciones"]["version"]
    assert version != legal.CONDICIONES["version"]


@pytest.mark.bd
def test_en_prueba_la_parte_del_pago_es_solo_para_administradores(app, ajuste):
    ajuste(HORMA_COBRO_MODO="prueba", HORMA_ADMINS="ana")
    assert SIN_COBRO in texto_de(TestClient(app))
    assert SIN_COBRO in texto_de(entrar(app, "bea")[0])
    admin = entrar(app, "ana")[0]
    assert SIN_COBRO not in texto_de(admin)
    assert admin.get("/api/legal").json()["condiciones"]["version"] != legal.CONDICIONES["version"]


def test_se_enlazan_desde_la_portada_la_cuenta_y_el_aviso_legal():
    for pagina in ("index.html", "configuracion.html", "aviso-legal.html"):
        assert 'href="/condiciones"' in (ESTATICOS / pagina).read_text(encoding="utf-8"), pagina
