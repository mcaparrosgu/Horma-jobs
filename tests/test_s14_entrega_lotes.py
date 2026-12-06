"""Spec 014 · entrega de ofertas en lotes de ~100 (D-247, D-248): ninguna petición pasa de 4,5 MB y, si un
lote falla, se repite solo ese. Sin red ni gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import json

import pytest
from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures
    activar,
    ajustes_prueba,
    app,
    bearer,
    cliente,
    crear_clave,
)

from horma.ingesta import pasada
from horma.ingesta.api import ClienteApi, ErrorApi
from horma.web.db import sesion_sistema


@pytest.fixture(autouse=True)
def _sin_esperas(monkeypatch):
    monkeypatch.setattr(pasada, "dormir", lambda segundos: None)


def _pasada(api, n):
    web = Web({"empleo.test/api": ofertas(*range(n))})
    return correr(api, fuente(), web, limite=n + 10)


def test_una_pasada_de_1000_ofertas_llega_en_lotes_de_100():
    api = ApiFalsa()
    res = _pasada(api, 1000)
    assert [len(lote) for lote in api.intentos] == [pasada.OFERTAS_POR_LOTE] * 10
    assert (res["nuevas"], res["errores"], len(api.publicadas)) == (1000, 0, 1000)


def test_si_un_lote_falla_se_repite_solo_ese():
    api = ApiFalsa(fallos={1})  # la segunda petición falla una vez
    res = _pasada(api, 1000)
    assert len(api.intentos) == 11 and api.intentos[1] == api.intentos[2]
    assert len({id_ for lote in api.intentos for id_ in lote}) == 1000
    assert (res["nuevas"], res["errores"], len(api.publicadas)) == (1000, 0, 1000)


def test_un_lote_que_no_sale_tras_los_reintentos_cuenta_sus_ofertas_como_errores_y_sigue():
    api = ApiFalsa(fallos={1, 2, 3})  # el segundo lote agota sus intentos
    res = _pasada(api, 300)
    assert res["errores"] == 100 and res["nuevas"] == 200
    assert len(api.intentos) == 3 + pasada.REINTENTOS_LOTE


def test_las_ofertas_que_quedan_al_acabar_se_entregan():
    api = ApiFalsa()
    _pasada(api, 130)
    assert [len(lote) for lote in api.intentos] == [100, 30]


def test_ninguna_peticion_pasa_de_4_5_mb_aunque_los_textos_sean_enormes():
    api = ApiFalsa()
    grandes = {"jobs": [{"id": i, "title": f"Puesto {i}", "description": "é\n" * 10000, "location": "Madrid",
                         "url": f"https://empleo.test/{i}"} for i in range(300)]}
    web = Web({"empleo.test/api": grandes})
    correr(api, fuente(), web, limite=400)
    pesos = [sum(len(json.dumps(o.texto, ensure_ascii=False).encode()) for o in lote)
             for lote in api.lotes_enviados]
    assert max(pesos) < 4_500_000 and len(pesos) > 3 and sum(map(len, api.lotes_enviados)) == 300


# --- el servidor ----------------------------------------------------------------------------------
def _oferta(i, fuente="arbeitnow"):
    return {"texto": f"Dependiente {i}\nEmpresa: Acme\n\nAtención en tienda.", "fuente": fuente,
            "id_externo": str(i), "url": f"https://a.es/{i}"}


@pytest.mark.bd
def test_el_servidor_recibe_un_lote_y_es_idempotente(cliente, motor_app):
    activar(motor_app)
    cabeceras = bearer(crear_clave(cliente))
    lote = {"ofertas": [_oferta(i) for i in range(3)]}
    r = cliente.post("/ofertas/lote", headers=cabeceras, json=lote)
    assert r.status_code == 200
    assert [x["nueva"] for x in r.json()["resultados"]] == [True] * 3
    otra = cliente.post("/ofertas/lote", headers=cabeceras, json=lote).json()["resultados"]
    assert [x["nueva"] for x in otra] == [False] * 3
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from ofertas")).scalar_one() == 3


@pytest.mark.bd
def test_una_oferta_mala_del_lote_no_tumba_a_las_demas(cliente, motor_app):
    activar(motor_app)
    cabeceras = bearer(crear_clave(cliente))
    lote = {"ofertas": [_oferta(1), _oferta(2, fuente="no-existe"), _oferta(3)]}
    resultados = cliente.post("/ofertas/lote", headers=cabeceras, json=lote).json()["resultados"]
    assert [bool(x.get("nueva")) for x in resultados] == [True, False, True]
    assert resultados[1]["error"] and resultados[1]["estado_http"] == 409


@pytest.mark.bd
def test_el_servidor_rechaza_lotes_de_mas_de_100_y_claves_que_no_son_de_ingesta(cliente, motor_app):
    activar(motor_app)
    ingesta = bearer(crear_clave(cliente))
    assert cliente.post("/ofertas/lote", headers=ingesta,
                        json={"ofertas": [_oferta(i) for i in range(101)]}).status_code == 422
    de_empresa = bearer(crear_clave(cliente, "ofertas"))
    uno = {"ofertas": [_oferta(1)]}
    assert cliente.post("/ofertas/lote", headers=de_empresa, json=uno).status_code == 403
    assert cliente.post("/ofertas/lote", json={"ofertas": [_oferta(1)]}).status_code in (401, 403)


@pytest.mark.bd
def test_el_cliente_entrega_el_lote_y_lo_reparte_en_sus_resultados(cliente, motor_app):
    from horma.tools.normalizar import OfertaNormalizada

    activar(motor_app)
    api = ClienteApi("", crear_clave(cliente), http=cliente)
    items = [(OfertaNormalizada(texto=f"Puesto {i}\n\nTexto.", id_externo=str(i), url=None), {})
             for i in range(3)]
    assert [r["nueva"] for r in api.publicar_lote("arbeitnow", items)] == [True] * 3
    with pytest.raises(ErrorApi):
        api.publicar_lote("arbeitnow", [])  # un lote vacío no es válido


@pytest.mark.bd
def test_el_servidor_admite_lotes_de_mas_de_64_kb_y_rechaza_los_de_mas_de_4_5_mb(cliente, motor_app):
    activar(motor_app)
    cabeceras = bearer(crear_clave(cliente))
    grande = [{**_oferta(i), "texto": "Dependiente\n" + "Atención en tienda. " * 900} for i in range(100)]
    r = cliente.post("/ofertas/lote", headers=cabeceras, json={"ofertas": grande})  # ~1,8 MB
    assert r.status_code == 200 and len(r.json()["resultados"]) == 100
    demasiado = cliente.post("/ofertas/lote", headers={**cabeceras, "Content-Length": "4500001"},
                             content=b"{}")
    assert demasiado.status_code == 413
