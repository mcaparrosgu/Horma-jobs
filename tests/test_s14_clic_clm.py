"""Spec 014 · lote C.2 (9-dic): un clic en «Ver oferta» que no llega a ser pulsable no tumba la pasada.
El 8-dic la ejecución 416 de Castilla-La Mancha acabó en error con 266 recibidas por un `click` con
timeout."""
import asyncio

import pytest
from test_s14_pintadas_sae_clm import ID, Sitio, pasada, pausas, sitio  # noqa: F401 - `pausas` es un fixture

from horma.ingesta import navegador
from horma.ingesta.navegador import ClicSinExito, Sesion


class TimeoutError(Exception):  # noqa: A001 - se llama como el de Playwright, que no es el de Python
    pass


class Boton:
    def __init__(self, fallos):
        self.fallos, self.pulsaciones, self.desplazado = fallos, [], 0

    def nth(self, n):
        return self

    async def click(self, timeout=None):
        self.pulsaciones.append(timeout)
        if len(self.pulsaciones) <= self.fallos:
            raise TimeoutError("Locator.click: Timeout 30000ms exceeded.")

    async def scroll_into_view_if_needed(self, timeout=None):
        self.desplazado += 1


class Pagina:
    url = "https://clm.test/lista"

    def __init__(self, boton):
        self.boton = boton

    def on(self, *_):
        pass

    def locator(self, selector):
        return self.boton

    async def wait_for_timeout(self, ms):
        pass

    async def wait_for_load_state(self, *_, **__):
        pass

    async def wait_for_selector(self, *_, **__):
        pass

    async def content(self):
        return "<html></html>"


def sesion(fallos):
    boton = Boton(fallos)
    return Sesion(Pagina(boton), pausa_s=0), boton


def test_un_clic_que_falla_una_vez_se_reintenta_tras_desplazar_el_boton():
    s, boton = sesion(fallos=1)
    assert asyncio.run(s.pulsar("button", 6, "tr")) == "<html></html>"
    assert boton.desplazado == 1 and boton.pulsaciones == [None, navegador.REINTENTO_CLIC_MS]


def test_un_clic_que_falla_dos_veces_lanza_clic_sin_exito():
    s, boton = sesion(fallos=2)
    with pytest.raises(ClicSinExito):
        asyncio.run(s.pulsar("button", 6, "tr"))
    assert len(boton.pulsaciones) == 2


def test_otro_error_del_clic_no_se_reintenta():
    class Roto(Boton):
        async def click(self, timeout=None):
            raise ValueError("otra cosa")

    s = Sesion(Pagina(Roto(0)), pausa_s=0)
    with pytest.raises(ValueError):
        asyncio.run(s.pulsar("button", 0, "tr"))


class SitioConClicRoto(Sitio):
    def __init__(self, *a, rompe_en, **kw):
        super().__init__(*a, **kw)
        self.rompe_en = rompe_en

    async def pulsar(self, selector, n, espera):
        if "navigation-next" not in selector and self.paginas[self.n][n] == self.rompe_en:
            raise ClicSinExito("click sin éxito")
        return await super().pulsar(selector, n, espera)


def test_la_pasada_de_clm_con_un_clic_roto_se_corta_y_guarda_lo_leido(monkeypatch, pausas):  # noqa: F811
    _, _, lista, ficha, url_ficha = __import__("test_s14_pintadas_sae_clm").CASOS["clm"]
    s = SitioConClicRoto(lista, ficha, url_ficha, [[1, 2, 3]], rompe_en=3)
    api, fin = pasada(monkeypatch, "clm", s)
    assert [o.id_externo for o in api.publicadas] == [ID["clm"].format(1), ID["clm"].format(2)]
    assert fin["motivo"] is None and not fin["completa"] and fin["embudo"]["cortada"]


def test_si_el_primer_clic_falla_es_un_error(monkeypatch, pausas):  # noqa: F811
    _, _, lista, ficha, url_ficha = __import__("test_s14_pintadas_sae_clm").CASOS["clm"]
    s = SitioConClicRoto(lista, ficha, url_ficha, [[1, 2]], rompe_en=1)
    _, fin = pasada(monkeypatch, "clm", s)
    assert fin["motivo"] and not fin["completa"]
