"""Spec 014 · D-246 (RF-14.3): en las fuentes con navegador, la pausa se cuenta desde la última petición
al servidor de la fuente, no desde que la página termina de pintarse; un gesto sin petición no espera."""

import asyncio

from horma.ingesta.navegador import Sesion

WEB = "https://sae.test"


class Peticion:
    def __init__(self, url, tipo="xhr"):
        self.url, self.resource_type = url, tipo


class Pagina:
    """Una pestaña inventada: guarda los avisos y deja al test lanzar peticiones y respuestas."""

    def __init__(self):
        self.url, self.avisos = f"{WEB}/lista", {}

    def on(self, evento, f):
        self.avisos[evento] = f


class Reloj:
    def __init__(self):
        self.t, self.dormidas = 100.0, []

    def __call__(self):
        return self.t

    async def dormir(self, s):
        self.dormidas.append(s)
        self.t += s


def sesion(pausa=10, tras_scrapy=False):
    reloj, pagina = Reloj(), Pagina()
    s = Sesion(pagina, pausa_s=pausa, tras_scrapy=tras_scrapy, reloj=reloj, dormir=reloj.dormir)
    return s, reloj, pagina


def gesto(s):
    """Un gesto de la sesión (abrir una URL, pulsar o volver) justo al empezar."""
    s._nuevo_gesto()


def test_la_pausa_se_cuenta_desde_la_ultima_peticion_y_no_desde_que_se_pinta():
    s, reloj, _ = sesion()
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/ficha")))  # petición a t=100
    reloj.t += 4  # la página tarda 4 s en pintarse
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/ficha")))
    assert reloj.dormidas == [6]  # 10 − 4, no 10


def test_la_peticion_termina_mas_tarde_y_la_pausa_cuenta_desde_ahi():
    s, reloj, pagina = sesion()
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/ficha")))
    reloj.t += 3
    pagina.avisos["requestfinished"](Peticion(f"{WEB}/api/ficha"))  # acaba a t=103
    reloj.t += 2
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/otra")))
    assert reloj.dormidas == [8]  # 10 − 2


def test_un_gesto_sin_peticion_no_espera():
    s, reloj, _ = sesion()
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/ficha")))
    gesto(s)  # «volver» o «siguiente» que se resuelven en el navegador: ninguna petición
    gesto(s)
    assert reloj.dormidas == []


def test_las_peticiones_de_un_mismo_gesto_esperan_una_sola_vez():
    s, reloj, _ = sesion()
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/a")))
    gesto(s)

    async def varias():
        await asyncio.gather(s.antes(Peticion(f"{WEB}/b", "document")), s.antes(Peticion(f"{WEB}/c")),
                             s.antes(Peticion(f"{WEB}/d", "fetch")))

    asyncio.run(varias())
    assert reloj.dormidas == [10]


def test_lo_que_no_es_del_servidor_de_la_fuente_no_cuenta_ni_espera():
    s, reloj, _ = sesion()
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/api/ficha")))
    reloj.t += 1
    gesto(s)
    asyncio.run(s.antes(Peticion("https://cdn.otro.test/app.js", "script")))  # otro dominio
    asyncio.run(s.antes(Peticion(f"{WEB}/estilos.css", "stylesheet")))  # un recurso, no una petición de datos
    assert reloj.dormidas == []


def test_la_primera_navegacion_espera_a_la_lectura_del_listado_por_scrapy():
    """Antes de abrir el navegador, Scrapy acaba de pedir el listado y el robots.txt a ese mismo servidor."""
    s, reloj, _ = sesion(tras_scrapy=True)
    gesto(s)
    asyncio.run(s.antes(Peticion(f"{WEB}/lista", "document")))
    assert reloj.dormidas == [10]
