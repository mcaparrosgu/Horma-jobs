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


def test_himalayas_pagina_por_su_cursor_hasta_agotarlo():
    """Su API no pasa de offset 10000 (4-dic): se sigue `nextCursor`."""
    def lista(request):
        n = int(request.url.params.get("cursor", 0))
        return httpx.Response(200, json={"jobs": [{"guid": f"g{n}", "title": "Dev"}],
                                         "nextCursor": str(n + 1) if n < 2 else None})
    web = Web({"himalayas.app/jobs/api": lista})
    assert [o.id_externo for o in leer_fuente(_semilla("himalayas"), web.http(), limite=9)] == [
        "g0", "g1", "g2"]
    assert len(web.pedidas()) == 3
