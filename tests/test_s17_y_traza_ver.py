"""Spec 017, bloque Y, T30 (RF-17.56 y 17.57), con Postgres (en la CI): las rutas de Costes y su apartado."""
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ADMIN, IdentidadFalsa, entrar

from horma import config
from horma.web.main import crear_app

pytestmark = pytest.mark.bd

STATIC = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
OTRO_ADMIN = "otro-admin"
ENTRADA = '{"cv":"[NOMBRE_1] es camarera <script>alert(1)</script>"}'


@pytest.fixture
def ajustes_prueba(monkeypatch):
    monkeypatch.setenv("HORMA_ADMINS", f"{ADMIN},{OTRO_ADMIN}")
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


@pytest.fixture
def cliente(motor_app, bd_limpia, ajustes_prueba):
    with TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), follow_redirects=False) as c:
        yield c


def _usuaria(motor, sub):
    with motor.begin() as c:
        return c.execute(text("select obtener_o_crear_usuaria(:s)"), {"s": sub}).scalar_one()


def _candidatura_con_traza(motor, usuaria, llamadas, titulo="Camarera", empresa="Bar Luna"):
    """`llamadas`: [(agente, salida)]. Las pone en orden, con números distintos para ver la suma."""
    with motor.begin() as c:
        oferta = c.execute(text(
            "insert into ofertas (texto_crudo, estado, titulo, empresa, requisitos, sector, familia, "
            "nivel) "
            "values ('t', 'procesada', :t, :e, cast('[]' as jsonb), 'hosteleria_turismo', "
            "'hosteleria_restauracion', 'junior') returning id"), {"t": titulo, "e": empresa}).scalar_one()
        cid = c.execute(text("insert into candidaturas (usuaria_id, oferta_id) values (:u, :o) returning id"),
                        {"u": usuaria, "o": oferta}).scalar_one()
        for i, (agente, salida) in enumerate(llamadas, 1):
            lid = c.execute(text(
                "insert into llm_llamadas (agente, modelo, tokens_entrada, tokens_salida, "
                "tokens_pensamiento, coste, latencia_ms, resultado) values (:a, 'mayor', 100 * :i, 50, :p, "
                "0.01 * :i, 1000 * :i, "
                "'ok') returning id"), {"a": agente, "i": i, "p": 20 if i == 1 else None}).scalar_one()
            c.execute(text("insert into trazas (usuaria_id, candidatura_id, llamada_id, entrada, salida) "
                           "values (:u, :c, :l, :e, :s)"),
                      {"u": usuaria, "c": cid, "l": lid, "e": ENTRADA, "s": salida})
    return cid


def test_sin_ser_administrador_403_y_sin_sesion_401(cliente):
    assert cliente.get("/api/costes/trazas").status_code == 401
    entrar(cliente, "google-normal")
    assert cliente.get("/api/costes/trazas").status_code == 403
    assert cliente.get("/api/costes/trazas/1").status_code == 403


def test_la_lista_trae_sus_candidaturas_con_puesto_y_empresa(cliente, motor_migrador):
    entrar(cliente)
    yo = _usuaria(motor_migrador, ADMIN)
    cid = _candidatura_con_traza(motor_migrador, yo, [("redactor-cv", "{}"), ("juez-candidatura", "{}")])
    [fila] = cliente.get("/api/costes/trazas").json()["candidaturas"]
    assert (fila["id"], fila["titulo"], fila["empresa"], fila["llamadas"]) == (cid, "Camarera", "Bar Luna", 2)


def test_404_con_la_candidatura_de_otro_aunque_quien_mire_sea_administrador(cliente, motor_migrador):
    otro = _usuaria(motor_migrador, OTRO_ADMIN)
    ajena = _candidatura_con_traza(motor_migrador, otro, [("redactor-cv", "{}")])
    entrar(cliente)
    assert cliente.get(f"/api/costes/trazas/{ajena}").status_code == 404
    assert cliente.get("/api/costes/trazas").json()["candidaturas"] == []   # ni siquiera sale en la lista


def test_404_con_una_candidatura_sin_traza_o_que_no_existe(cliente, motor_migrador):
    entrar(cliente)
    yo = _usuaria(motor_migrador, ADMIN)
    with motor_migrador.begin() as c:
        oferta = c.execute(text("insert into ofertas (texto_crudo, estado) values ('t', 'procesada') "
                                "returning id")).scalar_one()
        sin = c.execute(text("insert into candidaturas (usuaria_id, oferta_id) values (:u, :o) returning id"),
                        {"u": yo, "o": oferta}).scalar_one()
    assert cliente.get(f"/api/costes/trazas/{sin}").status_code == 404
    assert cliente.get("/api/costes/trazas/99999").status_code == 404


def test_las_filas_salen_en_orden_con_su_suma_y_los_textos(cliente, motor_migrador):
    entrar(cliente)
    yo = _usuaria(motor_migrador, ADMIN)
    cid = _candidatura_con_traza(motor_migrador, yo, [("redactor-cv", '{"a":1}'), ("redactor-carta", None),
                                                      ("juez-candidatura", "{}")])
    t0 = time.monotonic()
    r = cliente.get(f"/api/costes/trazas/{cid}")
    assert r.status_code == 200 and time.monotonic() - t0 < 2
    d = r.json()
    assert [ll["agente"] for ll in d["llamadas"]] == ["redactor-cv", "redactor-carta", "juez-candidatura"]
    primera = d["llamadas"][0]
    assert (primera["modelo"], primera["tokens_entrada"], primera["tokens_salida"],
            primera["tokens_pensamiento"], primera["latencia_ms"], primera["resultado"]) == (
        "mayor", 100, 50, 20, 1000, "ok")
    assert primera["entrada"] == ENTRADA and json.loads(primera["salida"]) == {"a": 1}
    assert d["llamadas"][1]["salida"] is None
    assert d["total"]["latencia_ms"] == 1000 + 2000 + 3000
    assert d["total"]["coste"] == pytest.approx(0.01 + 0.02 + 0.03)
    assert d["total"]["llamadas"] == 3


def test_un_texto_con_script_se_pinta_como_texto_y_las_filas_se_abren():
    js = (STATIC / "costes.js").read_text(encoding="utf-8")
    trozo = js[js.index("// --- La traza"):]
    assert "textContent" in trozo and "innerHTML" not in trozo and "insertAdjacentHTML" not in trozo
    html = (STATIC / "costes.html").read_text(encoding="utf-8")
    assert "Tus candidaturas, paso a paso" in html and 'id="traza-candidatura"' in html
    assert "Aún no hay nada. Se guarda al preparar una candidatura tuya y se borra a los 30 días." in html
