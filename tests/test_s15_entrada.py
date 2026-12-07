# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T02 (RF-15.1): entrada cerrada de fábrica. La lógica, sin base; el recorrido del login, con base."""
import pytest
from sqlalchemy import text

from horma import config
from horma.web.auth.entrada import puede_entrar
from horma.web.main import crear_app

RESPONSABLE = {"HORMA_RESPONSABLE_NOMBRE": "Responsable Inventada", "HORMA_RESPONSABLE_NIF": "00000000T",
               "HORMA_RESPONSABLE_DOMICILIO": "Calle Falsa 1, Sevilla", "HORMA_RESPONSABLE_CORREO": "r@ejemplo.test"}


def _ajustes(monkeypatch, **env):
    for k in ("HORMA_ENTRADA", "HORMA_CUENTAS_PRUEBA", "HORMA_ADMINS", *RESPONSABLE):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    config.ajustes.cache_clear()
    return config.ajustes()


@pytest.fixture(autouse=True)
def _limpiar_cache():
    yield
    config.ajustes.cache_clear()


def test_de_fabrica_la_entrada_esta_cerrada(monkeypatch):
    a = _ajustes(monkeypatch)
    assert a.entrada_abierta() is False


def test_abierta_sin_datos_de_la_responsable_sigue_cerrada(monkeypatch):
    assert _ajustes(monkeypatch, HORMA_ENTRADA="abierta").entrada_abierta() is False
    parcial = dict(RESPONSABLE, HORMA_RESPONSABLE_NIF="  ")
    assert _ajustes(monkeypatch, HORMA_ENTRADA="abierta", **parcial).entrada_abierta() is False


def test_abierta_con_los_datos_entra_cualquiera(monkeypatch):
    _ajustes(monkeypatch, HORMA_ENTRADA="abierta", **RESPONSABLE)
    assert puede_entrar("cualquiera", None) is True


def test_cerrada_solo_entran_administradoras_y_correos_de_prueba_verificados(monkeypatch):
    _ajustes(monkeypatch, HORMA_ADMINS="adm1, adm2", HORMA_CUENTAS_PRUEBA="Prueba@Ejemplo.test, otra@ejemplo.test")
    assert puede_entrar("adm2", None) is True
    assert puede_entrar("x", "prueba@ejemplo.test") is True  # sin distinguir mayúsculas
    assert puede_entrar("x", None) is False  # correo no verificado o ausente
    assert puede_entrar("x", "ajena@ejemplo.test") is False
    assert puede_entrar("", "prueba@ejemplo.test") is True and puede_entrar("", None) is False


# --- Recorrido del login (base real) ---
class IdentidadFalsa:
    async def redirigir(self, request, redirect_uri):
        raise NotImplementedError

    async def sub_desde_callback(self, request) -> str:
        if request.query_params.get("correo"):
            request.state.correo_google = request.query_params["correo"]
        return request.query_params["code"]


@pytest.fixture
def cliente(motor_app, bd_limpia):
    from fastapi.testclient import TestClient

    with TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), follow_redirects=False) as c:
        yield c


def _usuarias(motor):
    with motor.begin() as c:
        return c.execute(text("select count(*) from usuarias")).scalar_one()


@pytest.mark.bd
def test_con_la_entrada_cerrada_una_cuenta_ajena_ve_el_aviso_y_no_se_crea(cliente, motor_migrador, monkeypatch):
    _ajustes(monkeypatch, HORMA_ADMINS="adm", HORMA_CUENTAS_PRUEBA="prueba@ejemplo.test")
    r = cliente.get("/auth/google/callback?code=ajena&correo=ajena@ejemplo.test")
    assert r.status_code == 403 and "Horma aún no está abierta" in r.text
    assert _usuarias(motor_migrador) == 0
    assert cliente.get("/api/yo").status_code == 401


@pytest.mark.bd
def test_una_administradora_y_una_de_prueba_entran(cliente, motor_migrador, monkeypatch):
    _ajustes(monkeypatch, HORMA_ADMINS="adm", HORMA_CUENTAS_PRUEBA="prueba@ejemplo.test")
    assert cliente.get("/auth/google/callback?code=adm").status_code == 302
    assert cliente.get("/auth/google/callback?code=otra&correo=prueba@ejemplo.test").status_code == 302
    assert _usuarias(motor_migrador) == 2


@pytest.mark.bd
def test_abierta_con_los_datos_entra_cualquiera_y_sin_ellos_sigue_cerrada(cliente, motor_migrador, monkeypatch):
    _ajustes(monkeypatch, HORMA_ENTRADA="abierta")
    assert cliente.get("/auth/google/callback?code=ajena").status_code == 403
    _ajustes(monkeypatch, HORMA_ENTRADA="abierta", **RESPONSABLE)
    assert cliente.get("/auth/google/callback?code=ajena").status_code == 302
    assert _usuarias(motor_migrador) == 1
