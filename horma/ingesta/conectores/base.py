"""Lo común a todos los conectores: pedir por Scrapy, anotar lo visto y cortar a tiempo."""
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import scrapy

from horma.ingesta import datos_oferta, limpiar
from horma.ingesta.middlewares import Parada
from horma.schemas.fuente import Fuente

log = logging.getLogger("horma.ingesta")


@dataclass
class Trabajo:
    """Lo que necesita una pasada: la fuente ya con sus claves y lo que se sabe de la anterior."""
    fuente: Fuente
    parametros: dict
    cabeceras: dict[str, str]
    limite: float  # `inf` en las pasadas programadas (RF-14.8)
    al_leer: Callable  # recibe cada oferta, o None si ya se conocía y no se ha pedido su detalle
    al_pagina: Callable[[dict], None]
    estado: dict = field(default_factory=dict)
    conocidas: set = field(default_factory=set)
    hasta: float = float("inf")  # instante (`time.monotonic`) en que la pasada se corta sola


def sin_ruta(texto: str, url: str | None) -> str:
    """El texto sin la ruta de un feed dado en privado: la URL no pide clave (D-203)."""
    if not url or (ruta := urlsplit(url).path) in ("", "/"):
        return texto
    return texto.replace(ruta, "/…")


def sin_espacio(etiqueta: str) -> str:
    """«{http://…}city» → «city»."""
    return etiqueta.rsplit("}", 1)[-1]


class Conector(scrapy.Spider):
    por_tablones = False  # D-175: un «no» salta solo ese tablón
    url_autorizada: str | None = None  # el feed que dio el anunciante: manda sobre su robots.txt (D-203)
    acceso_en_ventana = False  # sus fichas llevan una ventana de acceso encima de la oferta

    async def start(self):
        try:
            await self._leer()
        except Parada:
            pass
        except Exception as e:  # noqa: BLE001 - la ejecución queda en error con el motivo
            self.parte.parar(sin_ruta(f"{type(e).__name__}: {e}", self.url_autorizada))
        return
        yield  # Scrapy espera un generador

    async def _leer(self) -> None:
        raise NotImplementedError

    async def pedir(self, url: str, *, metodo: str = "GET", cabeceras: dict | None = None,
                    cuerpo: str | None = None, espera: float | None = None):
        return await self.crawler.engine.download_async(scrapy.Request(
            url, method=metodo, headers=self.trabajo.cabeceras if cabeceras is None else cabeceras,
            body=cuerpo, dont_filter=True, meta={"download_timeout": espera} if espera else {}))

    def exigir_200(self, respuesta) -> None:
        if respuesta.status != 200:
            partes = urlsplit(respuesta.url)
            donde = sin_ruta(f"{partes.netloc}{partes.path}", self.url_autorizada)
            raise self.parte.parar(f"{donde} → {respuesta.status}")

    def visto(self, identificador) -> None:
        """La fuente sigue ofreciendo esta oferta (RF-14.19), entre o no por el filtro."""
        self.parte.vistos[str(identificador)] = None

    def sin_tiempo(self) -> bool:
        if time.monotonic() < self.trabajo.hasta:
            return False
        self.parte.cortada = True
        return True

    def emitir(self, elemento: dict, mapeo: dict[str, str], campos: dict | None = None) -> str | None:
        """Una oferta leída, ya sin datos personales (RT-19). `campos` es lo que da la fuente tal cual,
        cuando el conector ya lo ha traducido en `elemento` (de ahí salen contrato, jornada y modalidad)."""
        f = self.trabajo.fuente
        o = limpiar.oferta_limpia(elemento, mapeo, extracto=f.extracto)
        clave = f.nombre if f.conector == "api_json" else f.conector
        o.datos.update(datos_oferta.traducir(clave, elemento if campos is None else campos))
        self.visto(o.id_externo)
        return self.trabajo.al_leer(o)

    def json_de(self, respuesta):
        return json.loads(respuesta.body)
