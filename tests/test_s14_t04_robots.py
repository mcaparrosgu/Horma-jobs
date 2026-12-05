"""Spec 014 · T04 (RT-15, D-104): robots.txt antes de nada; un veto deja la fuente «no apta»."""
import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas

VETOS = {
    "veta a ClaudeBot": "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /",
    "veta a todos": "User-agent: *\nDisallow: /",
    "ai-input=no": "User-agent: *\nContent-Signal: search=yes, ai-input=no\nAllow: /",
}


def _pasada(robots, **cambios):
    web = Web({"empleo.test/robots.txt": robots, "empleo.test/api": ofertas("a")})
    api = ApiFalsa()
    return web, api, correr(api, fuente(**cambios), web)


@pytest.mark.parametrize("caso", VETOS)
def test_un_veto_no_pide_nada_y_deja_la_fuente_no_apta(caso):
    web, api, res = _pasada(VETOS[caso])
    assert web.pedidas() == [] and res["estado"] == "error"
    assert len(api.paradas) == 1 and "robots.txt" in api.paradas[0]


@pytest.mark.parametrize("robots", [
    "User-agent: *\nContent-Signal: ai-train=no, search=yes\nAllow: /",  # ai-train no afecta
    "User-agent: *\nDisallow: /admin",
    httpx.Response(404),
])
def test_sin_veto_se_lee(robots):
    web, api, res = _pasada(robots)
    assert web.pedidas() == ["/api"] and res["nuevas"] == 1 and api.paradas == []


@pytest.mark.parametrize("codigo", [500, 503])
def test_un_5xx_en_robots_veta_esta_pasada_sin_marcar_la_fuente(codigo):
    web, api, res = _pasada(httpx.Response(codigo))
    assert web.pedidas() == [] and res["estado"] == "error" and api.paradas == []
    assert "robots.txt" in res["motivo_error"]


@pytest.mark.parametrize("robots_ajeno", [VETOS["veta a todos"], VETOS["ai-input=no"]])
def test_el_veto_de_otro_dominio_tras_una_redireccion_no_deja_la_fuente_no_apta(robots_ajeno):
    """5-dic: una avería de Workday redirige a community.workday.com, que veta a todos. No es un «no»
    de la fuente: falla esta pasada, no se pide la página vetada y la fuente sigue apta."""
    aviso = httpx.Response(302, headers={"Location": "https://community.caido.test/aviso"})
    web = Web({"empleo.test/robots.txt": "User-agent: *\nAllow: /", "empleo.test/api": aviso,
               "community.caido.test/robots.txt": robots_ajeno})
    api = ApiFalsa()
    res = correr(api, fuente(), web)
    assert web.pedidas() == ["/api"] and res["estado"] == "error" and api.paradas == []
    assert "community.caido.test" in res["motivo_error"]


def test_el_veto_tras_una_redireccion_dentro_del_mismo_dominio_si_cuenta():
    salto = httpx.Response(302, headers={"Location": "https://www.empleo.test/api"})
    web = Web({"empleo.test/robots.txt": "User-agent: *\nAllow: /", "empleo.test/api": salto,
               "www.empleo.test/robots.txt": VETOS["veta a todos"]})
    api = ApiFalsa()
    res = correr(api, fuente(), web)
    assert res["estado"] == "error" and len(api.paradas) == 1


def test_con_licencia_abierta_el_veto_no_frena():
    web, api, res = _pasada("User-agent: *\nDisallow: /", licencia_abierta=True)
    assert web.pedidas() == ["/api"] and res["nuevas"] == 1 and api.paradas == []
