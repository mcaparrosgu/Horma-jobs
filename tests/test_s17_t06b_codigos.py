"""017, T06b (RF-17.1b, 17.24b y 17.24c): pases y códigos de pase. Base real."""
# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ADMIN
from test_f3_t14_t17_api import app, archivos, entrar  # noqa: F401

from horma import config

pytestmark = pytest.mark.bd

NO_VALE = "Este código no vale. Revisa que esté bien escrito."


@pytest.fixture(autouse=True)
def _admin(monkeypatch):
    monkeypatch.setenv("HORMA_ADMINS", ADMIN)
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _crear(app, **datos):
    c, h, _ = entrar(app, ADMIN)
    r = c.post("/api/costes/codigos", headers=h, json=datos)
    assert r.status_code == 201, r.text
    return r.json()["codigo"]


def _canjear(app, sub, codigo):
    c, h, _ = entrar(app, sub)
    return c.post("/api/pase/codigo", headers=h, json={"codigo": codigo})


def test_un_codigo_valido_activa_un_pase_de_30_dias(app, motor_migrador, sin_pase_de_prueba):
    codigo = _crear(app)
    r = _canjear(app, "google-A", f"  {codigo.lower()} ")
    assert r.status_code == 200
    assert r.json()["mensaje"].startswith("Ya tienes tu pase: 20 candidaturas hasta el ")
    assert _sql(motor_migrador, "select origen, hasta - desde = interval '30 days' from pases") == [("codigo", True)]


def test_con_otro_en_vigor_empieza_al_acabar_ese(app, motor_migrador):
    assert _canjear(app, "google-A", _crear(app)).status_code == 200
    primero, segundo = _sql(motor_migrador, "select desde, hasta from pases p where usuaria_id = "
                                            "(select id from usuarias where google_sub = 'google-A') order by desde")
    assert segundo[0] == primero[1]


@pytest.mark.parametrize("estropear", [
    None, "update codigos_pase set caduca_en = now() - interval '1 second'",
    "update codigos_pase set activo = false", "update codigos_pase set usos = usos_max"])
def test_el_que_no_vale_no_activa_nada_y_da_el_mismo_mensaje(app, motor_migrador, sin_pase_de_prueba, estropear):
    codigo = _crear(app) if estropear else "NOEXISTE"
    if estropear:
        _sql(motor_migrador, estropear)
    r = _canjear(app, "google-A", codigo)
    assert (r.status_code, r.json()["detail"]) == (422, NO_VALE)
    assert _sql(motor_migrador, "select count(*) from pases") == [(0,)]


def test_la_misma_no_lo_canjea_dos_veces_y_uno_de_tres_usos_no_vale_para_la_cuarta(app, sin_pase_de_prueba):
    codigo = _crear(app, usos_max=3)
    assert _canjear(app, "u1", codigo).status_code == 200
    assert _canjear(app, "u1", codigo).status_code == 422
    assert [_canjear(app, s, codigo).status_code for s in ("u2", "u3", "u4")] == [200, 200, 422]


def test_el_canje_tiene_limite_de_ritmo_y_pide_csrf(app):
    c, h, _ = entrar(app)
    assert c.post("/api/pase/codigo", json={"codigo": "X"}).status_code == 403
    estados = [c.post("/api/pase/codigo", headers=h, json={"codigo": "X"}).status_code for _ in range(6)]
    assert estados[-1] == 429 and estados[0] == 422


def test_solo_una_administradora_con_csrf_los_crea_desactiva_y_la_lista_no_dice_quien(app, motor_migrador):
    otra, ho, _ = entrar(app, "google-B")
    assert otra.post("/api/costes/codigos", headers=ho, json={}).status_code == 403
    assert otra.get("/api/costes/codigos").status_code == 403
    codigo = _crear(app, usos_max=5, caduca_en="2099-01-07")
    admin, h, _ = entrar(app, ADMIN)
    assert admin.post("/api/costes/codigos", json={}).status_code == 403
    assert admin.post(f"/api/costes/codigos/{codigo}/desactivar").status_code == 403
    assert otra.post(f"/api/costes/codigos/{codigo}/desactivar", headers=ho).status_code == 403
    assert admin.post("/api/costes/codigos", headers=h, json={"usos_max": 0}).status_code == 422
    _canjear(app, "google-B", codigo)
    (fila,) = admin.get("/api/costes/codigos").json()["codigos"]
    assert set(fila) == {"codigo", "usos", "usos_max", "caduca_en", "activo", "creado_en"}
    assert (fila["usos"], fila["caduca_en"]) == (1, "2099-01-07")
    assert admin.post(f"/api/costes/codigos/{codigo}/desactivar", headers=h).status_code == 204
    assert admin.post("/api/costes/codigos/NOEXISTE/desactivar", headers=h).status_code == 404
    assert admin.get("/api/costes/codigos").json()["codigos"][0]["activo"] is False
