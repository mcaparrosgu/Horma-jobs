"""017, T09 (RF-17.2, 17.24 y 17.25): «Topes por usuaria» y «Uso por usuaria» en Admin › Costes. Base real."""
# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import json
from pathlib import Path

import pytest
from test_f3_t14_t17_api import app, archivos, entrar  # noqa: F401
from test_s17_t06b_codigos import ADMIN, _admin, _sql  # noqa: F401

pytestmark = pytest.mark.bd

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _planes(c):
    r = c.get("/api/costes")
    assert r.status_code == 200
    return {p["clave"]: p for p in r.json()["topes"]["planes"]}


def test_solo_una_administradora_con_csrf_cambia_un_valor_y_un_negativo_da_422(app):
    otra, ho, _ = entrar(app, "google-B")
    assert otra.put("/api/costes/planes/pase", headers=ho, json={"tope_dia_usd": 1}).status_code == 403
    assert otra.put("/api/costes/ajustes", headers=ho, json={"pase_dias": 1}).status_code == 403
    assert otra.post("/api/costes/planes/pase/fabrica", headers=ho).status_code == 403
    admin, h, _ = entrar(app, ADMIN)
    assert admin.put("/api/costes/planes/pase", json={"tope_dia_usd": 1}).status_code == 403
    assert admin.post("/api/costes/ajustes/fabrica").status_code == 403
    assert admin.put("/api/costes/planes/pase", headers=h, json={"tope_dia_usd": -1}).status_code == 422
    assert admin.put("/api/costes/ajustes", headers=h, json={"paquete_usd": -0.5}).status_code == 422
    assert admin.put("/api/costes/planes/otro", headers=h, json={"tope_dia_usd": 1}).status_code == 404
    assert admin.put("/api/costes/planes/pase", headers=h, json={"tope_dia_usd": 1.5}).status_code == 204
    assert _planes(admin)["pase"]["valores"]["tope_dia_usd"] == 1.5


def test_volver_al_de_fabrica_deja_el_de_la_columna(app, motor_migrador):
    admin, h, _ = entrar(app, ADMIN)
    admin.put("/api/costes/planes/pase", headers=h, json={"candidaturas_periodo": 3, "tope_periodo_usd": 1})
    admin.put("/api/costes/ajustes", headers=h, json={"pase_dias": 7, "gratuito_puntuar": 3})
    assert admin.post("/api/costes/planes/pase/fabrica", headers=h).status_code == 204
    assert admin.post("/api/costes/ajustes/fabrica", headers=h).status_code == 204
    p = _planes(admin)["pase"]
    assert p["valores"] == p["fabrica"] and p["valores"]["candidaturas_periodo"] == 20
    assert admin.get("/api/costes").json()["topes"]["ajustes"] == {
        "pase_dias": 30, "paquete_candidaturas": 5, "paquete_usd": 1.2, "gratuito_puntuar": 10}


def test_avisa_si_el_coste_medido_no_cabe_y_no_lleva_identificadores(app, motor_migrador):
    admin, h, _ = entrar(app, ADMIN)
    assert admin.get("/api/costes").json()["topes"]["avisos"] == []  # sin coste medido
    _, _, u = entrar(app, "google-B")
    _sql(motor_migrador, "insert into tareas (usuaria_id, tipo, entidad_id, estado, coste_acumulado, tope_coste, tope_reintentos) "
         "values (:u, 'candidatura', 987654, 'hecha', 0.32, 1, 1)", u=u)
    d = admin.get("/api/costes").json()
    assert d["topes"]["avisos"] == [
        "Con el coste de ahora, 20 candidaturas y lo que Horma puntúa sola cuestan 9,40 USD por pase: más que el tope del pase (8 USD).",
        "Con el coste de ahora, 5 candidaturas cuestan 1,60 USD: más de lo que sube el tope cada paquete (1,2 USD)."]
    assert d["uso"]["coste_candidatura"] == 0.32 and d["uso"]["activas_mes"] == 1
    plano = json.dumps({"topes": d["topes"], "uso": d["uso"]})
    assert "usuaria_id" not in plano and "987654" not in plano and "google" not in plano


def test_la_pantalla_tiene_los_tres_bloques():
    html = (ESTATICOS / "costes.html").read_text(encoding="utf-8")
    for titulo in ("Topes por usuaria", "Códigos de pase", "Uso por usuaria"):
        assert titulo in html
    assert "Volver al de fábrica" in (ESTATICOS / "costes.js").read_text(encoding="utf-8")
