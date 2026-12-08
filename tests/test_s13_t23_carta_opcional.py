"""013, T23 (8-dic): carta opcional. Si ella no la quiere, el flujo prepara solo el CV: sin llamada al
redactor de la carta, sin carta en el resultado y con un aviso. Se guarda en la candidatura (0053)."""
import importlib
import inspect

import pytest
from test_f3_t08_t09_flujos import APROBADO, _correr, _cv, _estado

from horma.flows.registry import IMPLEMENTACIONES
from horma.schemas.candidatura import TEXTO_SIN_CARTA, TEXTO_SIN_CARTA_PEDIDA

pytestmark = pytest.mark.usefixtures("limites_reales")


@pytest.fixture(params=IMPLEMENTACIONES)
def impl(request, monkeypatch):
    import test_f3_t08_t09_flujos as base
    monkeypatch.setattr(base, "_IMPL", request.param)


def test_sin_carta_pedida_no_hay_redactor_de_carta_ni_carta(impl):
    e, prov = _correr([_cv(), APROBADO], _estado(sin_carta_pedida=True))
    assert e["carta_contenido"] == "" and e["sin_carta"] is True
    assert len(prov.llamadas) == 2   # redactor del CV y juez
    assert e["errores_carta"] == []
    mensajes = [a["mensaje"] for a in e["avisos"]]
    assert TEXTO_SIN_CARTA_PEDIDA in mensajes and TEXTO_SIN_CARTA not in mensajes


def test_la_migracion_0053_anade_la_columna():
    m = importlib.import_module("horma.web.migrations.versions.0053_s13_sin_carta")
    assert m.revision == "0053" and m.down_revision == "0052"


def test_la_peticion_acepta_sin_carta_y_el_valor_de_fabrica_es_con_carta():
    from horma.web.routers.candidaturas import Nueva
    assert Nueva(oferta_id=1).sin_carta is False and Nueva(oferta_id=1, sin_carta=True).sin_carta is True


# --- con base de datos ---------------------------------------------------------------------------
@pytest.mark.bd
@pytest.mark.parametrize("pide, esperado", [(True, True), (False, False)])
def test_sin_carta_se_guarda_en_la_candidatura_y_llega_al_estado_del_worker(motor_app, bd_limpia, pide,
                                                                           esperado):
    from sqlalchemy import text
    from test_f3_t14_t17_api import IdentidadFalsa, _cv_base, _oferta, _perfil, entrar

    from horma.web.db import sesion_de
    from horma.web.main import crear_app
    from horma.web.queue.worker import _Candidatura

    app = crear_app(engine=motor_app, identidad=IdentidadFalsa())
    c, h, u = entrar(app)
    _perfil(motor_app, u)
    _cv_base(motor_app, u)
    oferta = _oferta(motor_app)
    cuerpo = {"oferta_id": oferta, **({"sin_carta": True} if pide else {})}
    r = c.post("/api/candidaturas", headers=h, json=cuerpo)
    assert r.status_code == 202, r.text
    cid = r.json()["id"]
    with sesion_de(motor_app, u) as s:
        guardado = s.execute(text("select sin_carta from candidaturas where id = :i"),
                             {"i": cid}).scalar_one()
    assert guardado is esperado
    assert "sin_carta_pedida" in inspect.getsource(_Candidatura.cargar)   # el worker la pasa al flujo
