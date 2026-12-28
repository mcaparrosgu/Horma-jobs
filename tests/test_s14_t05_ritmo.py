"""Spec 014 · T05 (RT-16): una petición a la vez por dominio, con la pausa de la fuente o el Crawl-delay."""
import asyncio

from ingesta_falsa import ApiFalsa, RelojFalso, Web, ahora, correr, fuente, ofertas

from horma.ingesta import scrapy_base

DETALLE = {"detalle": {"url": "https://empleo.test/d/{id}"}}


def _web(**robots):
    detalle = {"description": "x"}
    return Web({"empleo.test/api": ofertas("a", "b", "c"), "empleo.test/d/a": detalle,
                "empleo.test/d/b": detalle, "empleo.test/d/c": detalle, **robots}, reloj=ahora)


def _separaciones(web):
    return [b - a for a, b in zip(web.horas, web.horas[1:], strict=False)]


def test_nunca_dos_peticiones_al_dominio_a_menos_de_la_pausa():
    web = _web()
    correr(ApiFalsa(), fuente(pausa_s=3, **DETALLE), web)
    assert len(web.peticiones) == 5 and min(_separaciones(web)) >= 2.999


def test_un_crawl_delay_mayor_manda_sobre_la_pausa():
    web = _web(**{"empleo.test/robots.txt": "User-agent: *\nCrawl-delay: 10"})
    correr(ApiFalsa(), fuente(**DETALLE), web)
    assert min(_separaciones(web)[1:]) >= 9.999


def test_dos_dominios_si_van_a_la_vez():
    web = Web({"uno.test/x": {}, "dos.test/x": {}}, reloj=ahora)
    urls = ["https://uno.test/x", "https://uno.test/x?2", "https://dos.test/x", "https://dos.test/x?2"]
    asyncio.run(scrapy_base.pedir_a_la_vez(urls, pausa_s=5, transporte=web.http()), loop_factory=RelojFalso)
    horas = {}
    for r, h in zip(web.peticiones, web.horas, strict=True):
        if r.url.path == "/x":
            horas.setdefault(r.url.host, []).append(h)
    assert horas["uno.test"][1] - horas["uno.test"][0] >= 4.999
    assert horas["dos.test"][0] < horas["uno.test"][1]  # el segundo dominio no espera al primero


def test_autothrottle_activado_y_una_a_la_vez_por_dominio():
    a = scrapy_base.ajustes_scrapy(pausa_s=1.0)
    assert a["AUTOTHROTTLE_ENABLED"] is True and a["CONCURRENT_REQUESTS_PER_DOMAIN"] == 1
    assert a["DOWNLOAD_DELAY"] == 1.0 and a["DOWNLOAD_DELAY_JITTER"] == 0
    assert a["USER_AGENT"] == "HormaBot/0.1 (robot@hormajobs.com)" and a["CONCURRENT_REQUESTS"] > 1
