"""Spec 014 · T06 (RT-17): Retry-After, tres reintentos y parada por 403, captcha o inicio de sesión."""
import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web, ahora, correr, fuente, ofertas


def _pasada(respuesta_api):
    web = Web({"empleo.test/api": respuesta_api}, reloj=ahora)
    api = ApiFalsa()
    res = correr(api, fuente(), web)
    horas = [h for r, h in zip(web.peticiones, web.horas, strict=True) if r.url.path != "/robots.txt"]
    return web, api, res, [b - a for a, b in zip(horas, horas[1:], strict=False)]


def test_429_con_retry_after_espera_lo_que_dice():
    _, _, res, esperas = _pasada([httpx.Response(429, headers={"Retry-After": "30"}),
                                  httpx.Response(200, json=ofertas("a"))])
    assert res["estado"] == "hecha" and res["nuevas"] == 1 and 30 <= esperas[0] < 32


@pytest.mark.parametrize("codigo", [429, 503])
def test_sin_retry_after_tres_esperas_crecientes_y_error(codigo):
    web, api, res, esperas = _pasada(httpx.Response(codigo))
    assert len(web.pedidas()) == 4 and esperas == sorted(esperas) and len(set(esperas)) == 3
    assert res["estado"] == "error" and str(codigo) in res["motivo_error"] and api.paradas == []


def test_un_retry_after_enorme_no_deja_la_ejecucion_colgada():
    web, _, res, _ = _pasada(httpx.Response(429, headers={"Retry-After": "86400"}))
    assert len(web.pedidas()) == 1 and res["estado"] == "error"


@pytest.mark.parametrize("respuesta", [
    httpx.Response(403),
    "<html><div class='g-recaptcha'></div></html>",
    "<html><form><input type='password' name='clave'></form></html>",
    "<html><h1>Mantenimiento</h1></html>",
    httpx.Response(200, json={"otra_cosa": []}),
])
def test_403_captcha_sesion_o_esquema_raro_paran_la_fuente(respuesta):
    web, api, res, _ = _pasada(respuesta)
    assert len(web.pedidas()) == 1 and res["estado"] == "error" and len(api.paradas) == 1


def test_un_403_en_el_detalle_no_pide_los_siguientes():
    web = Web({"empleo.test/api": ofertas("a", "b", "c"), "empleo.test/d/a": httpx.Response(403)})
    api = ApiFalsa()
    correr(api, fuente(detalle={"url": "https://empleo.test/d/{id}"}), web)
    assert web.pedidas() == ["/api", "/d/a"] and len(api.paradas) == 1 and api.publicadas == []
