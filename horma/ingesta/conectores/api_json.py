"""Conector genérico de API en JSON: la fuente dice, con su `mapeo`, dónde está cada cosa.

Paginación (opcional, en el `mapeo`): `siguiente` = ruta de la URL siguiente, o `desplazamiento` = nombre del
parámetro y `total` = ruta del total. Las peticiones van de una en una."""
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import urljoin, urlsplit

import scrapy
from w3lib.url import add_or_replace_parameters

from horma.ingesta import limpiar
from horma.ingesta.middlewares import Parada, bloqueo
from horma.schemas.fuente import Fuente
from horma.tools import normalizar

log = logging.getLogger("horma.ingesta")


@dataclass
class Trabajo:
    """Lo que necesita una pasada: la fuente ya con sus claves y lo que se sabe de la anterior."""
    fuente: Fuente
    parametros: dict
    cabeceras: dict[str, str]
    limite: int
    al_leer: Callable  # recibe cada oferta, o None si ya se conocía y no se ha pedido su detalle
    al_pagina: Callable[[dict], None]
    estado: dict = field(default_factory=dict)
    conocidas: set = field(default_factory=set)


def _texto(valor) -> str:
    return str(valor).lower() if isinstance(valor, bool) else str(valor)


class ApiJson(scrapy.Spider):
    name = "api_json"

    async def start(self):
        try:
            await self._leer()
        except Parada:
            pass
        except Exception as e:  # noqa: BLE001 - la ejecución queda en error con el motivo
            self.parte.parar(f"{type(e).__name__}: {e}")
        return
        yield  # Scrapy espera un generador

    async def _pedir(self, url: str, parametros: dict, cabeceras: dict):
        metodo, cuerpo = self.trabajo.fuente.metodo, None
        if metodo == "GET":
            url = add_or_replace_parameters(url, {k: _texto(v) for k, v in parametros.items()})
        else:
            cuerpo = json.dumps(parametros)
            cabeceras = {**cabeceras, "Content-Type": "application/json"}
        return await self.crawler.engine.download_async(scrapy.Request(
            url, method=metodo, headers=cabeceras, body=cuerpo, dont_filter=True))

    def _siguiente(self, datos, url: str, desde: int | None, cuantos: int) -> dict | None:
        f = self.trabajo.fuente
        if ruta := f.mapeo.get("siguiente"):
            otra = normalizar.obtener(datos, ruta)
            if not otra or not isinstance(otra, str) or (otra := urljoin(url, otra)) == url:
                return None
            # Otro host recibiría las cabeceras con la clave: no se sigue.
            if urlsplit(otra)[:2] != urlsplit(f.url)[:2]:
                log.warning("la página siguiente está en otro host y no se sigue")
                return None
            return {"url": otra, "desde": None}
        if nombre := f.mapeo.get("desplazamiento"):
            nuevo = (desde if desde is not None else int(self.trabajo.parametros.get(nombre, 0))) + cuantos
            total = normalizar.obtener(datos, f.mapeo["total"]) if "total" in f.mapeo else None
            if not cuantos or (total is not None and nuevo >= int(total)):
                return None
            return {"url": None, "desde": nuevo}
        return None

    async def _leer(self) -> None:
        t, f = self.trabajo, self.trabajo.fuente
        cursor = t.estado.get("cursor") or {}
        url, desde, saltar = cursor.get("url") or f.url, cursor.get("desde"), cursor.get("saltar", 0)
        validadores = cursor.get("validadores", {})
        primera, consumidas = not cursor, 0
        while True:
            parametros = dict(t.parametros) if url == f.url else {}
            if desde is not None:
                parametros[f.mapeo["desplazamiento"]] = desde
            cabeceras = dict(t.cabeceras)
            if primera:
                if etag := t.estado.get("etag"):
                    cabeceras["If-None-Match"] = etag
                if modificado := t.estado.get("modificado"):
                    cabeceras["If-Modified-Since"] = modificado
            r = await self._pedir(url, parametros, cabeceras)
            if r.status == 304 and primera:
                return
            partes = urlsplit(r.url)
            donde = partes.netloc + partes.path
            if r.status >= 300:
                raise self.parte.parar(f"{donde} → {r.status}")
            if primera:
                validadores = {clave: valor.decode("latin-1")
                               for clave, cabecera in (("etag", "ETag"), ("modificado", "Last-Modified"))
                               if (valor := r.headers.get(cabecera))}
                primera = False
            try:
                datos = json.loads(r.body)
            except ValueError:
                motivo = bloqueo(r.body.decode("utf-8", errors="replace")) or "respuesta irreconocible"
                raise self.parte.parar(f"{donde}: {motivo}", no_apta=True) from None
            lista = normalizar.obtener(datos, f.mapeo.get("lista"))
            if not isinstance(lista, list):
                raise self.parte.parar(f"{donde}: no está la lista de ofertas (esquema irreconocible)",
                                       no_apta=True)
            elementos = [x for x in lista if isinstance(x, dict)]
            tanda = elementos[saltar:saltar + t.limite - consumidas]
            for elemento in tanda:
                await self._oferta(elemento)
            consumidas += len(tanda)
            hasta = saltar + len(tanda)
            if hasta < len(elementos):
                cursor = {"url": None if url == f.url else url, "desde": desde, "saltar": hasta}
            else:
                siguiente = self._siguiente(datos, url, desde, len(lista))
                cursor = {**siguiente, "saltar": 0} if siguiente else None
            t.al_pagina({"cursor": {**cursor, "validadores": validadores}} if cursor else validadores)
            if cursor is None or consumidas >= t.limite:
                return
            url, desde, saltar = cursor["url"] or f.url, cursor["desde"], cursor["saltar"]

    async def _oferta(self, elemento: dict) -> None:
        t, f = self.trabajo, self.trabajo.fuente
        identificador = normalizar.obtener(elemento, f.mapeo["id"]) if "id" in f.mapeo else None
        if f.detalle and identificador:
            if str(identificador) in t.conocidas:  # ya guardada: su detalle no se vuelve a pedir
                t.al_leer(None)
                return
            elemento = await self._detalle(elemento, identificador)
        o = limpiar.oferta_limpia(elemento, f.mapeo)
        if not o.caduca or o.caduca > datetime.now(UTC):  # las caducadas no se entregan
            t.al_leer(o)

    async def _detalle(self, elemento: dict, identificador) -> dict:
        """Completa la oferta con su llamada de detalle; si falla, se queda con lo que ya tiene."""
        f = self.trabajo.fuente
        try:
            r = await self.crawler.engine.download_async(scrapy.Request(
                f.detalle.url.replace("{id}", str(identificador)), headers=self.trabajo.cabeceras,
                dont_filter=True))
            if r.status != 200:
                raise ValueError(f"HTTP {r.status}")
            extra = normalizar.obtener(json.loads(r.body), f.detalle.raiz)
        except Parada:
            raise
        except Exception as e:  # noqa: BLE001
            log.warning("detalle de %s no leído: %s", identificador, e)
            return elemento
        return {**elemento, **extra} if isinstance(extra, dict) else elemento
