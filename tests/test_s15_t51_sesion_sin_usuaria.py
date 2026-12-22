"""Cambio pequeño de la 015 (T51): una sesión cuya usuaria ya no existe responde 401 y vuelve a la entrada,
en vez de quedarse en bucle en «Ha cambiado la política de privacidad»."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import IdentidadFalsa, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


@pytest.fixture
def sin_usuaria(app, motor_migrador):
    """Un navegador con la sesión abierta de una cuenta que ya no está en la base."""
    c, h, u = entrar(app, "ana")
    with motor_migrador.begin() as m:
        m.execute(text("select borrar_usuaria(:u)"), {"u": u})
    return c, h


@pytest.mark.parametrize("ruta", ["/api/yo", "/api/cuenta/baja"])
def test_la_api_responde_401_y_borra_la_sesion(sin_usuaria, ruta):
    c, _h = sin_usuaria
    r = c.get(ruta)
    assert r.status_code == 401
    assert 'horma_sesion=null' in r.headers["set-cookie"]


@pytest.mark.parametrize("ruta", ["/ofertas", "/politica-nueva", "/recuperar", "/perfil/tu-perfil"])
def test_las_pantallas_vuelven_a_la_entrada(sin_usuaria, ruta):
    c, _h = sin_usuaria
    r = c.get(ruta)
    assert (r.status_code, r.headers["location"]) == (302, "/")


def test_la_entrada_ensena_la_portada(sin_usuaria):
    c, _h = sin_usuaria
    r = c.get("/")
    assert r.status_code == 200
    assert "Continuar con Google" in r.text
