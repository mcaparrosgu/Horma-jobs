"""Spec 014 · T09 (D-144): Himalayas, Jobicy y arbeitnow por el conector de Scrapy; Remotive sale."""
import httpx
from ingesta_falsa import Web

from horma.ingesta import leer_fuente
from horma.tools.semilla import fuentes_semilla


def _semilla(nombre):
    return next(f for f in fuentes_semilla() if f.nombre == nombre)


def test_remotive_ya_no_esta_en_la_semilla():
    assert "remotive" not in {f.nombre for f in fuentes_semilla()}


def test_arbeitnow_sigue_su_pagina_siguiente():
    def lista(request):
        n = request.url.params.get("page", "1")
        siguiente = "https://www.arbeitnow.com/api/job-board-api?page=2" if n == "1" else None
        return httpx.Response(200, json={"data": [{"slug": n, "title": "Dev"}], "links": {"next": siguiente}})
    web = Web({"www.arbeitnow.com/api/job-board-api": lista})
    assert [o.id_externo for o in leer_fuente(_semilla("arbeitnow"), web.http(), limite=5)] == ["1", "2"]


def test_himalayas_busca_solo_espana_y_pagina_hasta_una_vacia():
    """Su buscador público (sin clave): `country=ES` incluye lo abierto al mundo; pagina con `page`."""
    vistas = []

    def lista(request):
        vistas.append(dict(request.url.params))
        n = int(request.url.params.get("page", "1"))
        jobs = [{"guid": f"g{n}", "title": "Dev"}] if n < 4 else []  # las páginas pueden venir cortas
        return httpx.Response(200, json={"jobs": jobs, "totalCount": 999})
    web = Web({"himalayas.app/jobs/api/search": lista})
    assert [o.id_externo for o in leer_fuente(_semilla("himalayas"), web.http(), limite=9)] == [
        "g1", "g2", "g3"]
    assert [v.get("page") for v in vistas] == [None, "2", "3", "4"]
    assert all(v["country"] == "ES" and "limit" not in v for v in vistas)
