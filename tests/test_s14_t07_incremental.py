"""Spec 014 · T07 (RT-18): sin repetir detalle, peticiones condicionales y carga que retoma."""
import httpx
from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas

DETALLE = {"detalle": {"url": "https://empleo.test/d/{id}"}}


def test_la_segunda_ejecucion_no_repite_peticiones_de_detalle():
    web = Web({"empleo.test/api": ofertas("a", "b"), "empleo.test/d/a": {"description": "x"},
               "empleo.test/d/b": {"description": "y"}})
    api = ApiFalsa()
    correr(api, fuente(**DETALLE), web)
    web.peticiones.clear()
    res = correr(api, fuente(**DETALLE), web)
    assert web.pedidas() == ["/api"] and (res["nuevas"], res["repetidas"]) == (0, 2)
    assert len(api.publicadas) == 2


def test_un_304_no_vuelve_a_leer():
    def lista(request):
        if request.headers.get("If-None-Match") == '"v1"' and request.headers.get("If-Modified-Since"):
            return httpx.Response(304)
        return httpx.Response(200, json=ofertas("a"),
                              headers={"ETag": '"v1"', "Last-Modified": "Mon, 30 Nov 2026 08:00:00 GMT"})
    api = ApiFalsa()
    web = Web({"empleo.test/api": lista})
    correr(api, fuente(), web)
    res = correr(api, fuente(), web)
    assert res["estado"] == "hecha" and res["recibidas"] == 0 and len(api.publicadas) == 1
    assert api.estado["etag"] == '"v1"'


def test_una_carga_cortada_sigue_en_la_pagina_siguiente():
    paginas = {"1": ofertas("a", "b", links={"next": "https://empleo.test/api?page=2"}),
               "2": ofertas("c", "d", links={"next": "https://empleo.test/api?page=3"}),
               "3": ofertas("e", links={"next": None})}
    web = Web({"empleo.test/api": lambda r: httpx.Response(200, json=paginas[r.url.params.get("page", "1")])})
    f = fuente(mapeo={"lista": "jobs", "id": "id", "titulo": "title", "siguiente": "links.next",
                      "descripcion": "description", "ubicacion": "location", "url": "url"})
    api = ApiFalsa()
    assert correr(api, f, web, limite=2)["recibidas"] == 2
    web.peticiones.clear()
    correr(api, f, web, limite=3)
    assert [r.url.params.get("page", "1") for r in web.peticiones if r.url.path == "/api"] == ["2", "3"]
    assert [o.id_externo for o in api.publicadas] == ["a", "b", "c", "d", "e"]
    assert "cursor" not in api.estado  # terminada: la próxima empieza por el principio


def test_cortada_a_mitad_de_pagina_no_se_salta_ni_repite_ofertas():
    def lista(request):
        desde = int(request.url.params["offset"])
        return httpx.Response(200, json=ofertas(*["a", "b", "c", "d", "e"][desde:desde + 2], totalCount=5))
    web = Web({"empleo.test/api": lista})
    f = fuente(parametros={"offset": 0, "limit": 2},
               mapeo={"lista": "jobs", "id": "id", "titulo": "title", "desplazamiento": "offset",
                      "total": "totalCount", "descripcion": "description", "ubicacion": "location",
                      "url": "url"})
    api = ApiFalsa()
    correr(api, f, web, limite=3)
    correr(api, f, web, limite=3)
    assert [o.id_externo for o in api.publicadas] == ["a", "b", "c", "d", "e"]


def test_el_siguiente_de_otro_host_no_se_sigue():
    web = Web({"empleo.test/api": ofertas("a", links={"next": "https://otro.test/api?page=2"})})
    f = fuente(mapeo={"lista": "jobs", "id": "id", "titulo": "title", "siguiente": "links.next",
                      "descripcion": "description", "ubicacion": "location", "url": "url"},
               cabeceras={"X-Clave": "secreta"})
    correr(ApiFalsa(), f, web)
    assert {r.url.host for r in web.peticiones} == {"empleo.test"}
