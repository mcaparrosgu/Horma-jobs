"""Conector genérico de API en JSON: la fuente dice, con su `mapeo`, dónde está cada cosa.

Paginación (opcional, en el `mapeo`): `siguiente` = ruta de la URL siguiente, o `desplazamiento` = nombre del
parámetro y `total` = ruta del total, o `cursor` = ruta del cursor siguiente, que va en `?cursor=`, o
`pagina` = nombre del parámetro con el número de página, que sigue hasta una vacía. Las peticiones van de una
en una."""
import json
import logging
from urllib.parse import urljoin, urlsplit

from w3lib.url import add_or_replace_parameters

from horma.ingesta.conectores.base import Conector
from horma.ingesta.middlewares import Parada, bloqueo
from horma.tools import normalizar

log = logging.getLogger("horma.ingesta")
# Parámetros que dicen cuántas da un feed sin paginación.
_TOPES = ("count", "limit", "maxResults", "results_per_page")


def _texto(valor) -> str:
    return str(valor).lower() if isinstance(valor, bool) else str(valor)


class ApiJson(Conector):
    name = "api_json"

    async def _pedir(self, url: str, parametros: dict, cabeceras: dict):
        metodo, cuerpo = self.trabajo.fuente.metodo, None
        if metodo == "GET":
            url = add_or_replace_parameters(url, {k: _texto(v) for k, v in parametros.items()})
        else:
            cuerpo = json.dumps(parametros)
            cabeceras = {**cabeceras, "Content-Type": "application/json"}
        return await self.pedir(url, metodo=metodo, cabeceras=cabeceras, cuerpo=cuerpo)

    def _truncado(self, datos, desde: int | None, cuantos: int) -> bool:
        """La paginación se ha parado sin evidencia de haberlo dado todo (RF-14.9)."""
        f = self.trabajo.fuente
        if "desplazamiento" in f.mapeo:
            total = normalizar.obtener(datos, f.mapeo["total"]) if "total" in f.mapeo else None
            return total is not None and (desde or 0) + cuantos < int(total)
        if "siguiente" in f.mapeo or "cursor" in f.mapeo or "pagina" in f.mapeo:
            return False
        if f.mapeo.get("tope_api") == "entero":  # D-304: su API no pagina y ese tope es todo lo que sirve
            return False
        topes = [int(v) for k, v in self.trabajo.parametros.items() if k in _TOPES]
        return bool(topes) and cuantos >= min(topes)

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
        if ruta := f.mapeo.get("cursor"):
            if not (valor := normalizar.obtener(datos, ruta)):
                return None
            return {"url": add_or_replace_parameters(
                f.url, {**{k: _texto(v) for k, v in self.trabajo.parametros.items()}, "cursor": str(valor)}),
                "desde": None}
        if nombre := f.mapeo.get("pagina"):  # hasta una vacía: las páginas pueden venir cortas
            return {"url": None, "desde": (desde or 1) + 1} if cuantos else None
        if nombre := f.mapeo.get("desplazamiento"):
            nuevo = (desde if desde is not None else int(self.trabajo.parametros.get(nombre, 0))) + cuantos
            total = normalizar.obtener(datos, f.mapeo["total"]) if "total" in f.mapeo else None
            if not cuantos or (total is not None and nuevo >= int(total)):
                return None
            return {"url": None, "desde": nuevo}
        return None

    def _json(self, cuerpo: bytes):
        if "jsonp" not in self.trabajo.fuente.mapeo:
            return json.loads(cuerpo)
        try:
            texto = cuerpo.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = cuerpo.decode("latin-1")
        return json.loads(texto[texto.find("["):texto.rfind("]") + 1], strict=False)

    async def _leer(self) -> None:
        t, f = self.trabajo, self.trabajo.fuente
        cursor = t.estado.get("cursor") or {}
        url, desde, saltar = cursor.get("url") or f.url, cursor.get("desde"), cursor.get("saltar", 0)
        validadores = cursor.get("validadores", {})
        primera, consumidas = not cursor, 0
        entera = not cursor  # una carga retomada no ha visto el principio en esta pasada
        while True:
            parametros = dict(t.parametros) if url == f.url else {}
            if desde is not None:
                parametros[f.mapeo.get("pagina") or f.mapeo["desplazamiento"]] = desde
            cabeceras = dict(t.cabeceras)
            if primera:
                if etag := t.estado.get("etag"):
                    cabeceras["If-None-Match"] = etag
                if modificado := t.estado.get("modificado"):
                    cabeceras["If-Modified-Since"] = modificado
            r = await self._pedir(url, parametros, cabeceras)
            if r.status == 304 and primera:
                self.parte.sin_cambios = self.parte.completa = True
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
                datos = self._json(r.body)
            except ValueError:
                motivo = bloqueo(r.body.decode("utf-8", errors="replace")) or "respuesta irreconocible"
                raise self.parte.parar(f"{donde}: {motivo}", no_apta=True) from None
            lista = normalizar.obtener(datos, f.mapeo.get("lista"))
            if not isinstance(lista, list):
                raise self.parte.parar(f"{donde}: no está la lista de ofertas (esquema irreconocible)",
                                       no_apta=True)
            elementos = [x for x in lista if isinstance(x, dict)]
            tanda = elementos[saltar:int(min(len(elementos), saltar + t.limite - consumidas))]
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
            if cursor is None:
                self.parte.completa = entera and not self._truncado(datos, desde, len(lista))
                return
            if consumidas >= t.limite or self.sin_tiempo():
                return
            url, desde, saltar = cursor["url"] or f.url, cursor["desde"], cursor["saltar"]

    async def _oferta(self, elemento: dict) -> None:
        t, f = self.trabajo, self.trabajo.fuente
        identificador = normalizar.obtener(elemento, f.mapeo["id"]) if "id" in f.mapeo else None
        if f.detalle and identificador:
            if str(identificador) in t.conocidas:  # ya guardada: su detalle no se vuelve a pedir
                self.visto(identificador)
                t.al_leer(None)
                return
            elemento = await self._detalle(elemento, identificador)
        self.emitir(elemento, f.mapeo)

    async def _detalle(self, elemento: dict, identificador) -> dict:
        """Completa la oferta con su llamada de detalle; si falla, se queda con lo que ya tiene."""
        f = self.trabajo.fuente
        try:
            r = await self.pedir(f.detalle.url.replace("{id}", str(identificador)))
            if r.status != 200:
                raise ValueError(f"HTTP {r.status}")
            extra = normalizar.obtener(json.loads(r.body), f.detalle.raiz)
        except Parada:
            raise
        except Exception as e:  # noqa: BLE001
            log.warning("detalle de %s no leído: %s", identificador, e)
            return elemento
        return {**elemento, **extra} if isinstance(extra, dict) else elemento
