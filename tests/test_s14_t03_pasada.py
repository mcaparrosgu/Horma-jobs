"""Spec 014 · T03 (RF-14.1, 14.2): una ejecución con Scrapy, solo de fuentes activas, con el UA de D-105."""
from ingesta_falsa import UA, ApiFalsa, Web, correr, fuente, ofertas


def test_cada_peticion_lleva_el_user_agent_exacto():
    web = Web({"empleo.test/api": ofertas("a"), "empleo.test/d/a": {"description": "x"}})
    f = fuente(detalle={"url": "https://empleo.test/d/{id}"}, cabeceras={"User-Agent": "Mozilla/5.0"})
    res = correr(ApiFalsa(), f, web)
    assert res["estado"] == "hecha" and res["nuevas"] == 1
    assert [r.url.path for r in web.peticiones] == ["/robots.txt", "/api", "/d/a"]
    assert {r.headers["User-Agent"] for r in web.peticiones} == {UA}


def test_una_fuente_inactiva_no_se_pide():
    web = Web({"empleo.test/api": ofertas("a")})
    api = ApiFalsa()
    res = correr(api, fuente(activa=False), web)
    assert web.peticiones == [] and res["estado"] == "error" and "no está activa" in res["motivo_error"]
    assert api.cierres[0]["motivo"] == res["motivo_error"]
