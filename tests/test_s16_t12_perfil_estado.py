# ruff: noqa: F811
"""Spec 016, T12 (RF-16.29, RF-16.7b): el estado que pinta «Tu entrevista» y el ajuste «Incluir preguntas
difíciles»."""
import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import (  # noqa: F401
    _perfil_hecho,
    _propietario,
    admin,
    app,
    archivos,
    entrar,
)
from test_s16_t11_preparar import NORMALES, _dar_por_terminada, _entrevista

from horma.tools import preguntas_entrevista as pe
from horma.web.db import sesion_de

pytestmark = pytest.mark.bd
INCOMODA = next(p["n"] for p in pe.candidatas(set(), True) if "incómoda" in p["tipos"])


def _estado(c):
    return c.get("/api/entrevista").json()


def _empezada(app, motor_app, numeros=None, sub="ana"):
    c, h, u = entrar(app, sub)
    _perfil_hecho(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app, numeros)
    return c, h, u


def test_los_cuatro_estados(app, motor_app):
    c, h, u = entrar(app, "ana")
    _perfil_hecho(motor_app, u)
    assert _estado(c)["estado"] == "sin_empezar" and _estado(c)["preguntas"] == []
    c.post("/api/entrevista", headers=h)
    assert _estado(c)["estado"] == "preparando"
    _entrevista(motor_app)
    e = _estado(c)
    assert e["estado"] == "en_curso" and e["sin_responder"] == len(e["preguntas"]) >= 10
    _dar_por_terminada(motor_app)
    assert _estado(c)["estado"] == "hecha"


def test_el_titulo_cuenta_las_pendientes_y_saltar_la_deja_pendiente(app, motor_app):
    c, h, _ = _empezada(app, motor_app)
    primera = _estado(c)["preguntas"][0]
    total = _estado(c)["sin_responder"]
    # «Saltar por ahora» no guarda nada: sigue pendiente.
    assert _estado(c)["sin_responder"] == total
    datos = {"origen": "entrevista", "clave": primera["clave"], "catalogo": primera["n"],
             "pregunta": primera["texto"], "respuesta": "Con cuidado."}
    assert c.post("/api/entrevista/respuestas", json=datos, headers=h).status_code == 201
    e = _estado(c)
    assert e["sin_responder"] == total - 1 and e["preguntas"][0]["respondida"] is True
    # «Prefiero no contarlo» también deja de estar pendiente.
    otra = e["preguntas"][1]
    declinada = {"origen": "entrevista", "clave": otra["clave"], "catalogo": otra["n"],
                 "pregunta": otra["texto"], "prefiere_no": True}
    assert c.post("/api/entrevista/respuestas", json=declinada, headers=h).status_code == 201
    assert _estado(c)["sin_responder"] == total - 2


def test_se_deja_a_medias_y_al_volver_sigue_en_la_misma(app, motor_app):
    c, h, _ = _empezada(app, motor_app)
    antes = [p["clave"] for p in _estado(c)["preguntas"]]
    assert [p["clave"] for p in _estado(c)["preguntas"]] == antes
    assert c.post("/api/entrevista", headers=h).status_code == 409   # no se prepara otra encima


def test_el_ajuste_sale_apagado_y_al_apagarlo_las_incomodas_sin_responder_dejan_de_salir(app, motor_app):
    c, h, u = entrar(app, "ana")
    assert _estado(c)["dificiles"] is False
    assert c.put("/api/entrevista/ajustes", json={"dificiles": True}, headers=h).status_code == 204
    assert _estado(c)["dificiles"] is True
    _perfil_hecho(motor_app, u)
    c.post("/api/entrevista", headers=h)
    _entrevista(motor_app, [INCOMODA, *NORMALES[:13]])
    assert INCOMODA in {p["n"] for p in _estado(c)["preguntas"]}
    assert c.put("/api/entrevista/ajustes", json={"dificiles": False}, headers=h).status_code == 204
    e = _estado(c)
    assert INCOMODA not in {p["n"] for p in e["preguntas"]}
    # una ya contestada sí se queda (es suya)
    c.put("/api/entrevista/ajustes", json={"dificiles": True}, headers=h)
    q = next(p for p in _estado(c)["preguntas"] if p["n"] == INCOMODA)
    c.post("/api/entrevista/respuestas", headers=h, json={
        "origen": "entrevista", "clave": q["clave"], "catalogo": INCOMODA, "pregunta": q["texto"],
        "respuesta": "Aprendí a pedir ayuda."})
    c.put("/api/entrevista/ajustes", json={"dificiles": False}, headers=h)
    assert INCOMODA in {p["n"] for p in _estado(c)["preguntas"]}


def test_el_ajuste_pide_sesion_y_booleano(app):
    from fastapi.testclient import TestClient
    assert TestClient(app).put("/api/entrevista/ajustes", json={"dificiles": True}).status_code in (401, 403)
    c, h, _ = entrar(app, "ana")
    assert c.put("/api/entrevista/ajustes", json={"dificiles": "tal"}, headers=h).status_code == 422


def test_el_seguimiento_se_ofrece_solo_con_novedades(app, motor_app):
    c, h, u = _empezada(app, motor_app)
    _dar_por_terminada(motor_app)
    assert _estado(c)["seguimiento"] is None   # nada nuevo desde la inicial
    with sesion_de(motor_app, u) as s:
        s.execute(text("update entrevistas set preguntas = jsonb_set(preguntas, '{preguntado}', "
                       "'{\"huecos\": [], \"experiencias\": [], \"sin_cifras\": []}')"))
    assert _estado(c)["seguimiento"] == pe.SEGUIMIENTO[1]   # el CV tiene experiencias que no constan


# --- Textos y pantallas (estáticos; el navegador se mira en el pase de capturas) ---------------------------
def _leer(ruta):
    from pathlib import Path
    return Path("horma/web/static", ruta).read_text(encoding="utf-8")


def test_los_textos_de_la_entrevista_y_la_fila_de_rf_10_2():
    t = _leer("textos.js")
    assert ("Preguntas de recruiter que respondes por escrito o dictando. "
            "Horma usa lo que cuentas en tus CV y cartas.") in t
    assert "Horma quita los datos delicados que detecta" in t
    assert "Incluir preguntas difíciles" in t and "Prefiero no contarlo" in t and "Saltar por ahora" in t
    bloque = t[t.index("entrevista: {\n    titulo"):t.index("leidoAntes")]
    for palabra in ("match", "ATS", "trazabilidad"):
        assert palabra not in bloque


def test_perfil_carga_el_bloque_y_configuracion_el_ajuste():
    pagina = _leer("entrevista.html")   # spec 021, RF-21.16
    assert 'id="entrevista"' in pagina and "entrevista.js" in pagina and "dictado.js" in pagina
    assert "/api/entrevista/ajustes" in _leer("configuracion.js")
    assert 'id="dificiles"' in _leer("configuracion.html")
    js = _leer("entrevista.js")
    assert "innerHTML" not in js   # solo textContent
