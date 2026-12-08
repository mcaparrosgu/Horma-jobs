"""Spec 014 · RF-14.24 y D-157: SAE y Castilla-La Mancha, leyendo la página pintada. Páginas inventadas."""
# ruff: noqa: E501 - el HTML inventado va en líneas largas
import asyncio
from contextlib import asynccontextmanager

import pytest
from ingesta_falsa import ApiFalsa, Web, correr, fuente

from horma.ingesta import navegador
from horma.ingesta.conectores import pintadas
from horma.schemas.fuente import Fuente

SAE = "https://sae.test/lista?origin=portal"
CLM = "https://clm.test/public/ofertas-publica"


def sae_lista(ids, siguiente):
    tarjetas = "".join(f"""<app-card-offer><p class="nombreOferta">Puesto {i}</p>
      <div id="badges"><span>Indefinido</span></div><div id="localizacion"><p><span>Utrera</span> , (Sevilla)</p></div>
      <div id="vacantes"><p>{i} vacante</p></div><div id="rowSalario"><p>1000 €</p></div>
      <p> Publicada el 01/12/2026 </p><p id="moreInfo">Ver detalle</p></app-card-offer>""" for i in ids)
    apagado = "" if siguiente else "disabled"
    return f'{tarjetas}<nav class="custom-pagination"><button aria-label="Siguiente" {apagado}>›</button></nav>'


def sae_ficha(i):
    return f"""<h1></h1><h1> Puesto {i} </h1>
      <div class="textUbicaciones"><p>Utrera</p><p>,</p><p> (Sevilla)</p></div>
      <app-basic-info-and-job-description><p>Fecha de publicación</p><p>01/12/2026</p>
        <p>Fecha fin de inscripción</p><p>15/01/2099</p></app-basic-info-and-job-description>
      <app-functions-tasks><span>Funciones de {i}. Escribe a ana@empresa.test o al 600 123 456.</span></app-functions-tasks>
      <app-working-conditions><p>Jornada completa</p></app-working-conditions>
      <app-requirements><p>Carné B</p></app-requirements>
      <app-additional-information><p>Dígito de desempate: 1234</p></app-additional-information>
      <app-card-offer><p class="nombreOferta">Oferta relacionada</p></app-card-offer>"""


def clm_lista(ids, siguiente):
    filas = "".join(f"""<tr class="table-element-row"><td data-label="Denominación del puesto"><span>Puesto {i}</span></td>
      <td data-label="Ubicación"><span>Toledo (Toledo)</span></td>
      <td data-label="Tipo de jornada"><mat-icon>schedule</mat-icon> Completa</td>
      <td><button>Ver oferta</button></td></tr>""" for i in ids)
    apagado = "" if siguiente else 'aria-disabled="true"'
    return (f"<table><tbody>{filas}</tbody></table><mat-paginator>"
            f'<button class="mat-mdc-paginator-navigation-next" {apagado}></button></mat-paginator>')


def clm_ficha(i):
    return f"""<h1 class="title">Puesto {i}</h1><app-common-detalle-oferta><div><div fxflex="70">
      <span class="publication-prefix">Publicada</span><span class="publication-text">hace 4 días</span>
      <div class="views-count"><mat-icon>visibility</mat-icon><span>Nº visualizaciones: 9</span></div>
      <div class="fila"><mat-icon>location_on</mat-icon><span>Ubicación</span><span>Toledo (Toledo)</span></div>
      <h2>Funciones</h2><p>Tareas de {i}.</p></div><div fxflex="30">Oficina: Juan Pérez</div></div>
      </app-common-detalle-oferta>"""


anotadas = []


class Sitio:
    """Un navegador inventado: `paginas` de ids; recuerda qué se ha pulsado."""

    def __init__(self, lista, ficha, url_ficha, paginas, bloqueada_en=None, captcha_en=None, cuelga_en=None):
        self.lista, self.ficha, self.url_ficha, self.paginas = lista, ficha, url_ficha, paginas
        self.n, self.url, self.bloqueo = 0, "", None
        self.abiertas, self.idas, self.bloqueada_en, self.captcha_en = [], [], bloqueada_en, captcha_en
        self.cuelga_en = cuelga_en

    def _lista(self):
        return self.lista(self.paginas[self.n], self.n + 1 < len(self.paginas))

    async def ir(self, url, espera):
        self.idas.append(url)
        self.n = int(url.split("currentPage=")[1].split("&")[0]) - 1 if "currentPage=" in url else 0
        return self._lista()

    async def pulsar(self, selector, n, espera):
        if "Siguiente" in selector or "navigation-next" in selector:
            self.n += 1
            return self._lista()
        i = self.paginas[self.n][n]
        self.abiertas.append(i)
        if i == self.cuelga_en:
            await asyncio.Event().wait()  # la pestaña se cuelga y no contesta nunca
        self.url = self.url_ficha.format(i)
        if i == self.bloqueada_en:
            self.bloqueo = "403"
        return '<div class="g-recaptcha"></div>' if i == self.captcha_en else self.ficha(i)

    async def volver(self, espera):
        return self._lista()

    async def releer(self, espera):
        return self._lista()


CASOS = {
    "sae": (SAE, "sae.test/lista", sae_lista, sae_ficha, "https://sae.test/detalle-oferta?ofertaId=01-{}&origin=x"),
    "clm": (CLM, "clm.test/public/ofertas-publica", clm_lista, clm_ficha,
            "https://clm.test/public/oferta-publica/detalle;id={}"),
}
ID = {"sae": "01-{}", "clm": "{}"}


@pytest.fixture
def pausas():
    """Las pausas con que se abre el navegador: la espera la lleva la sesión (D-246; test_s14_pausa_navegador)."""
    anotadas.clear()
    return anotadas


def pasada(monkeypatch, caso, sitio, api=None, limite=100, robots=None):
    url, ruta, *_ = CASOS[caso]

    @asynccontextmanager
    async def abrir(excluidos=(), pausa_s=0):
        anotadas.append(pausa_s)
        yield sitio

    monkeypatch.setattr(navegador, "abrir", abrir)
    api = api or ApiFalsa()
    f = fuente(url=url, web=url, conector=caso, via="navegador", pausa_s=10, mapeo={})
    rutas = {ruta: "<app-root></app-root>"}
    if robots:
        rutas[url.split("/")[2] + "/robots.txt"] = robots
    correr(api, f, Web(rutas), limite=limite)
    return api, api.cierres[-1]


def sitio(caso, paginas, **kw):
    _, _, lista, ficha, url_ficha = CASOS[caso]
    return Sitio(lista, ficha, url_ficha, paginas, **kw)


@pytest.mark.parametrize("caso", CASOS)
def test_pasa_de_pagina_y_abre_cada_ficha_con_su_id(monkeypatch, pausas, caso):
    s = sitio(caso, [[1, 2], [3]])
    api, fin = pasada(monkeypatch, caso, s)
    assert [o.id_externo for o in api.publicadas] == [ID[caso].format(i) for i in (1, 2, 3)]
    assert fin["completa"] and fin["motivo"] is None and s.abiertas == [1, 2, 3]
    assert pausas == [10]  # la pausa de la fuente llega a la sesión, que la cuenta desde la última petición


@pytest.mark.parametrize("caso", CASOS)
def test_la_segunda_pasada_no_abre_lo_conocido(monkeypatch, pausas, caso):
    api, _ = pasada(monkeypatch, caso, sitio(caso, [[1, 2]]))
    s = sitio(caso, [[4, 1], [2]])
    api, fin = pasada(monkeypatch, caso, s, api)
    assert s.abiertas == [4] and fin["completa"]
    assert set(fin["vistos"]) == {ID[caso].format(i) for i in (1, 2, 4)}


def test_sae_lee_texto_fechas_y_limpia_lo_personal(monkeypatch, pausas):
    api, _ = pasada(monkeypatch, "sae", sitio("sae", [[7]]))
    o = api.publicadas[0]
    assert o.datos["titulo"] == "Puesto 7" and o.datos["ubicacion"] == "Utrera (Sevilla)"
    assert o.caduca.year == 2099 and "Funciones de 7" in o.texto and "Carné B" in o.texto
    for fuera in ("ana@empresa.test", "600 123 456", "desempate", "relacionada"):
        assert fuera not in o.texto
    assert o.url == "https://sae.test/detalle-oferta?ofertaId=01-7"


def test_clm_lee_la_ficha_sin_iconos_ni_la_columna_de_la_oficina(monkeypatch, pausas):
    api, _ = pasada(monkeypatch, "clm", sitio("clm", [[7]]))
    o = api.publicadas[0]
    assert o.datos["titulo"] == "Puesto 7" and o.datos["ubicacion"] == "Toledo (Toledo)"
    assert "Tareas de 7" in o.texto and o.datos["fecha"]
    for fuera in ("Juan Pérez", "visibility", "location_on", "visualizaciones"):
        assert fuera not in o.texto


@pytest.mark.parametrize("que", ["bloqueada_en", "captcha_en"])
def test_un_403_o_un_captcha_para_y_guarda_lo_leido(monkeypatch, pausas, que):
    s = sitio("clm", [[1, 2, 3]], **{que: 2})
    api, fin = pasada(monkeypatch, "clm", s)
    assert api.paradas and s.abiertas == [1, 2] and not fin["completa"]
    assert [o.id_externo for o in api.publicadas] == ["1"] and api.estado["filas"]


def test_sae_cortada_retoma_por_la_pagina_donde_iba(monkeypatch, pausas):
    paginas = [[1, 2], [3, 4], [5]]
    api, fin = pasada(monkeypatch, "sae", sitio("sae", paginas), limite=3)
    assert not fin["completa"] and api.estado["pagina"] == 2
    s = sitio("sae", paginas)
    api, fin = pasada(monkeypatch, "sae", s, api)
    assert "currentPage=2" in s.idas[0] and s.abiertas == [4, 5]
    assert fin["completa"] and set(fin["vistos"]) == {f"01-{i}" for i in range(1, 6)}
    assert "pagina" not in api.estado


def test_sae_corta_tras_unas_pocas_fichas_y_la_siguiente_pasada_retoma(monkeypatch, pausas):
    """T50: la pestaña del SAE se cuelga hacia las 20 fichas; se corta antes y el programador la retoma."""
    monkeypatch.setattr(pintadas.Sae, "FICHAS_POR_PASADA", 3)
    paginas = [[1, 2], [3, 4], [5, 6]]
    s = sitio("sae", paginas)
    api, fin = pasada(monkeypatch, "sae", s)
    assert s.abiertas == [1, 2, 3] and not fin["completa"] and fin["motivo"] is None
    s = sitio("sae", paginas)
    api, fin = pasada(monkeypatch, "sae", s, api)
    assert s.abiertas == [4, 5, 6] and fin["completa"]


def test_clm_espera_y_relee_si_el_listado_tarda_en_cambiar_al_pasar_de_pagina(monkeypatch, pausas):
    """T50: el 7-dic, «la página 14 no avanza» paró la pasada; era el listado sin repintar."""
    s = sitio("clm", [[1, 2], [3]])
    pulsar, esperas = s.pulsar, []

    async def lenta(selector, n, espera):
        if "navigation-next" in selector and not esperas:
            return s._lista()  # la web aún no ha repintado: sigue la página anterior
        return await pulsar(selector, n, espera)

    async def releer(espera):
        esperas.append(espera)
        s.n += 1
        return s._lista()
    s.pulsar, s.releer = lenta, releer
    api, fin = pasada(monkeypatch, "clm", s)
    assert esperas and fin["completa"] and fin["motivo"] is None and s.abiertas == [1, 2, 3]


def test_sin_filas_es_un_error(monkeypatch, pausas):
    _, fin = pasada(monkeypatch, "clm", sitio("clm", [[]]))
    assert fin["motivo"] and not fin["completa"]


def test_si_el_robots_veta_las_fichas_no_se_abren(monkeypatch, pausas):
    s = sitio("clm", [[1]])
    api, _ = pasada(monkeypatch, "clm", s, robots="User-agent: *\nDisallow: /public/oferta-publica/")
    assert api.paradas and "robots" in api.paradas[0] and not api.publicadas


def test_las_dos_fuentes_estan_en_la_semilla_inactivas_con_su_cita():
    from horma.tools.semilla import fuentes_semilla

    semilla = {f.nombre: f for f in fuentes_semilla()}
    for nombre in ("sae", "castilla-la-mancha"):
        f = semilla[nombre]
        assert (f.via, f.pausa_s, f.activa, f.empleo_publico) == ("navegador", 10, False, False)
        assert f.atribucion


def test_sae_carga_cada_pagina_de_cero(monkeypatch, pausas):
    """En real, la pestaña de SAE se colgaba al abrir una ficha tras diez idas y vueltas."""
    s = sitio("sae", [[1], [2], [3]])
    api, fin = pasada(monkeypatch, "sae", s)
    assert [u.split("currentPage=")[1][0] for u in s.idas[1:]] == ["2", "3"] and fin["completa"]


# --- más tiempo por pasada, solo para las de navegador -------------------------------------------
def test_la_pasada_de_navegador_dura_120_minutos_y_las_demas_20(monkeypatch):
    from horma.ingesta import pasada, scrapy_base

    horizontes = {}

    def correr(conector, pausa, transporte, bucle, *, trabajo, **kw):
        horizontes[trabajo.fuente.via] = trabajo.hasta - pasada.time.monotonic()

    monkeypatch.setattr(scrapy_base, "correr", correr)
    for via, conector in (("navegador", "sae"), ("api", "api_json")):
        pasada.leer(Fuente.model_validate(fuente(url="https://a.es/x", conector=conector, via=via)), limite=1, al_leer=print)
    assert round(horizontes["navegador"] / 60) == 120 and round(horizontes["api"] / 60) == 20


def test_el_subproceso_de_navegador_aguanta_125_minutos(monkeypatch):
    import subprocess

    from horma import ingesta

    plazos = []

    def run(*a, timeout, **kw):
        plazos.append(timeout / 60)
        raise subprocess.TimeoutExpired("x", timeout)

    monkeypatch.setattr(subprocess, "run", run)
    for via in ("navegador", "api"):
        ingesta.en_subproceso(ApiFalsa(), {"ejecucion": {"id": 1}, "fuente": {"via": via}})
    assert plazos == [125, 25]


@pytest.mark.bd
@pytest.mark.usefixtures("bd_limpia")
def test_la_api_da_por_muerta_una_de_navegador_a_los_130_minutos(motor_app):
    from sqlalchemy import text
    from test_f1_t10_t15_api_ingesta import activar

    from horma.web.db import sesion_sistema
    from horma.web.repositories import ingesta as repo

    activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set via='navegador' where nombre='arbeitnow'"))
        for corte, minutos in (("=", 100), ("=", 140), ("<>", 100)):
            s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado, iniciada_en) "
                           "select id, 'en_curso', now() - make_interval(mins => :m) from fuentes "
                           f"where nombre {corte} 'arbeitnow' limit 1"), {"m": minutos})
    with sesion_sistema(motor_app) as s:
        assert repo.cerrar_atascadas(s) == 2
        vivas = s.execute(text("select f.nombre, extract(epoch from now() - e.iniciada_en)/60 from ejecuciones_ingesta e "
                               "join fuentes f on f.id = e.fuente_id where e.estado = 'en_curso'")).all()
    assert [(n, round(m / 10)) for n, m in vivas] == [("arbeitnow", 10)]


# --- una pestaña colgada no deja la pasada colgada ---------------------------------------------
@pytest.mark.parametrize("caso", CASOS)
def test_una_ficha_colgada_corta_la_pasada_y_guarda_lo_leido(monkeypatch, pausas, caso):
    """En real, el 6-dic una pasada de SAE se quedó 2 h sin contestar y se perdió todo lo leído."""
    monkeypatch.setattr(pintadas, "PASO_S", 0.2)
    s = sitio(caso, [[1, 2, 3]], cuelga_en=2)
    api, fin = pasada(monkeypatch, caso, s)
    assert [o.id_externo for o in api.publicadas] == [ID[caso].format(1)]
    assert fin["motivo"] is None and not fin["completa"] and fin["embudo"]["cortada"] and api.estado["filas"]


def test_si_la_primera_ficha_se_cuelga_es_un_error_y_no_se_reintenta_sin_fin(monkeypatch, pausas):
    monkeypatch.setattr(pintadas, "PASO_S", 0.2)
    api, fin = pasada(monkeypatch, "sae", sitio("sae", [[1, 2]], cuelga_en=1))
    assert fin["motivo"] and "colg" in fin["motivo"] and not fin["completa"]
