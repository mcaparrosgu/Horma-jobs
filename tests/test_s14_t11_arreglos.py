"""Spec 014 · T11: lo que salió en el lote A (ritmo en el registro, página siguiente relativa y avisos)."""
import asyncio
import logging
import subprocess
import sys

import httpx
from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas
from scrapy import Request
from scrapy.http import Response

from horma.ingesta.middlewares import Reacciones


def test_el_registro_mide_cuando_salen_las_peticiones_no_cuando_llegan(caplog):
    """Dos salidas separadas 1 s; la primera respuesta tarda 0,6 s y la segunda 0,1 s."""
    async def dos():
        reacciones, bucle = Reacciones(None), asyncio.get_running_loop()
        for llegada, latencia in ((100.6, 0.6), (101.1, 0.1)):
            bucle.time = lambda t=llegada: t
            peticion = Request("https://empleo.test/api", meta={"download_latency": latencia})
            reacciones._anotar(peticion, Response(peticion.url))
        del bucle.time

    with caplog.at_level(logging.INFO, "horma.ingesta"):
        asyncio.run(dos())
    assert caplog.messages[-1].endswith("+1.0 s")


def test_una_pagina_siguiente_relativa_se_sigue():
    paginas = {"1": ofertas("a", links={"next": "/api?page=2"}), "2": ofertas("b", links={"next": None})}
    web = Web({"empleo.test/api": lambda r: httpx.Response(200, json=paginas[r.url.params.get("page", "1")])})
    f = fuente(mapeo={"lista": "jobs", "id": "id", "titulo": "title", "siguiente": "links.next"})
    assert correr(ApiFalsa(), f, web)["recibidas"] == 2


def test_lanzar_la_pasada_no_saca_avisos_de_python():
    r = subprocess.run([sys.executable, "-m", "horma.ingesta"], input="", capture_output=True,
                       text=True, timeout=60)
    assert "RuntimeWarning" not in r.stderr and "No module named" not in r.stderr
