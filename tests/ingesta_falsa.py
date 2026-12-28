"""Ingesta sin red: web inventada, API de Horma falsa y reloj falso (RF-14.7)."""
import asyncio

import httpx
from scrapy.core import downloader

UA = "HormaBot/0.1 (robot@hormajobs.com)"


class RelojFalso(asyncio.SelectorEventLoop):
    """Bucle de asyncio cuyo tiempo salta al siguiente temporizador: las esperas no duran nada."""

    actual = None

    def __init__(self):
        super().__init__()
        self.ahora = 1000.0
        selector, mirar = self._selector, self._selector.select

        def select(timeout=None):
            eventos = mirar(0)
            if not eventos and timeout:
                self.ahora += timeout
            return eventos

        selector.select = select
        RelojFalso.actual = self
        # La pausa por dominio de Scrapy mide con `time.monotonic`: tiene que ver este mismo reloj.
        self._monotonic, downloader.monotonic = downloader.monotonic, self.time

    def close(self):
        downloader.monotonic = self._monotonic
        super().close()

    def time(self):
        return self.ahora


def ahora() -> float:
    return RelojFalso.actual.time()


class Web:
    """Web inventada. `rutas`: "host/ruta" → dict (JSON), texto (HTML), httpx.Response, función o
    lista de httpx.Response que se van gastando. Lo que falte es un 404."""

    def __init__(self, rutas: dict, reloj=None):
        self.rutas, self.peticiones, self.horas, self.reloj = dict(rutas), [], [], reloj

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.peticiones.append(request)
        self.horas.append(self.reloj() if self.reloj else 0.0)
        valor = self.rutas.get(request.url.host + request.url.path)
        if callable(valor):
            valor = valor(request)
        elif isinstance(valor, list):
            valor = valor.pop(0) if len(valor) > 1 else valor[0]
        if valor is None:
            return httpx.Response(404)
        if isinstance(valor, httpx.Response):
            return valor
        if isinstance(valor, str):
            tipo = "text/plain" if request.url.path == "/robots.txt" else "text/html"
            return httpx.Response(200, text=valor, headers={"Content-Type": tipo})
        return httpx.Response(200, json=valor)

    def http(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self))

    def pedidas(self) -> list[str]:
        """Rutas pedidas, sin los robots.txt."""
        return [r.url.path for r in self.peticiones if r.url.path != "/robots.txt"]


class ApiFalsa:
    def __init__(self, ofertas: dict | None = None, estado: dict | None = None, fallos=()):
        self.conocidas_, self.estado = dict(ofertas or {}), dict(estado or {})
        self.publicadas, self.extras, self.cierres, self.paradas = [], [], [], []
        # Entrega en lotes: cada intento (ids), los lotes que salieron bien y qué intentos fallan (0, 1, 2…).
        self.intentos, self.lotes_enviados, self.fallos = [], [], set(fallos)

    def conocidas(self, fuente):
        return {"ofertas": dict(self.conocidas_), "estado_incremental": dict(self.estado),
                "datos": dict(getattr(self, "datos", {}))}

    def guardar_estado(self, fuente, estado):
        self.estado = dict(estado)

    def publicar(self, oferta, fuente, extra=None):
        from horma.tools.normalizar import huella

        nueva = oferta.id_externo not in self.conocidas_
        self.conocidas_[oferta.id_externo] = huella(oferta.texto)
        self.publicadas.append(oferta)
        self.extras.append(extra)
        return {"nueva": nueva}

    def publicar_lote(self, fuente, items):
        from horma.ingesta.api import ErrorApi

        self.intentos.append([o.id_externo for o, _ in items])
        if len(self.intentos) - 1 in self.fallos:
            raise ErrorApi("POST /ofertas/lote → 500")
        self.lotes_enviados.append([o for o, _ in items])
        return [self.publicar(o, fuente, extra) for o, extra in items]

    def parar(self, fuente, motivo):
        self.paradas.append(motivo)

    def cerrar(self, ejecucion_id, **numeros):
        self.cierres.append(numeros)


def fuente(**cambios) -> dict:
    return {"nombre": "inventada", "web": "https://empleo.test", "url": "https://empleo.test/api",
            "mapeo": {"lista": "jobs", "id": "id", "titulo": "title", "descripcion": "description",
                      "ubicacion": "location", "url": "url"},
            "activa": True, **cambios}


def ofertas(*ids, **extra) -> dict:
    return {"jobs": [{"id": i, "title": f"Puesto {i}", "description": f"Descripción {i}",
                      "location": "Madrid",
                      "url": f"https://empleo.test/{i}"} for i in ids],
            **extra}


def correr(api, f: dict, web: Web, limite=20, bucle=RelojFalso) -> dict:
    from horma.ingesta.pasada import ejecutar

    encargo = {"ejecucion": {"id": 1, "limite": limite}, "fuente": f}
    return ejecutar(api, encargo, web.http(), bucle=bucle)
