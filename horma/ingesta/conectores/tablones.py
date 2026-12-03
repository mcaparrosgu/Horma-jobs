"""Plataformas con un tablón por empresa: Teamtailor, Personio, Lever y Ashby. La lista es dato
(`config/tablones/`).

Un «no» salta solo ese tablón (D-175). Una pasada que no llega al final retoma donde quedó; es completa cuando
termina la lista, y la vigencia se aplica a los tablones leídos en cada una."""
import json
import logging
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

from scrapy.exceptions import IgnoreRequest

from horma.ingesta.conectores.base import Conector, sin_espacio
from horma.ingesta.middlewares import Parada, TablonVetado
from horma.tools import lugar

log = logging.getLogger("horma.ingesta")
RUTA = Path(__file__).resolve().parents[3] / "config" / "tablones"
MAPEO = {"id": "id", "titulo": "titulo", "empresa": "empresa", "ubicacion": "ubicacion", "pais": "pais",
         "fecha": "fecha", "url": "url", "remoto": "remoto", "descripcion": "descripcion"}
GUARDAR_CADA = 25
PAGINAS = 30


def _datos(plataforma: str) -> dict:
    ruta = RUTA / f"{plataforma}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def lista_de(plataforma: str) -> list[str]:
    return _datos(plataforma).get("tablones", [])


def empresas_de(plataforma: str) -> dict[str, str]:
    """Nombre de cada empresa, en las plataformas cuya API no lo dice."""
    return _datos(plataforma).get("empresas", {})


_APUNTA_A_ESPANA = re.compile(r"(?:^|[.\-])(?:spain|espana|iberia)(?:[.\-]|$)|\.es$|\.cat$|\.eus$|\-es\.")


def espana_primero(hosts: list[str]) -> list[str]:
    """Con un límite pequeño, antes los tablones cuyo nombre apunta a España (D-184); el orden es estable."""
    return sorted(hosts, key=lambda h: not _APUNTA_A_ESPANA.search(h.casefold()))


class SinLeer(Exception):
    """El tablón no se ha podido leer entero: ni se da por visto ni cuentan sus ausencias."""


class PorTablones(Conector):
    por_tablones = True

    async def ofertas_de(self, host: str) -> list[dict]:
        raise NotImplementedError

    async def xml_de(self, url: str, raiz: str) -> ET.Element | None:
        """El XML de un tablón; None si ya no existe (sus ofertas contarán como ausentes)."""
        r = await self.pedir(url)
        if r.status in (404, 410):
            return None
        if r.status != 200:
            raise SinLeer(f"HTTP {r.status}")
        try:
            arbol = ET.fromstring(r.body)
        except ET.ParseError:
            raise SinLeer("XML no válido") from None
        if sin_espacio(arbol.tag) != raiz:  # si la plataforma cambia de formato, no se retira nada
            raise SinLeer("formato inesperado")
        return arbol

    async def _leer(self) -> None:
        t = self.trabajo
        hosts = espana_primero(lista_de(self.name))
        estado = {"tablon": 0, "saltados": {}, "descubiertas": 0, **t.estado}
        saltados = dict(estado["saltados"])
        i, previas, consumidas = estado["tablon"], estado["descubiertas"], 0

        def guardar(indice: int, descubiertas: int) -> None:
            t.al_pagina({"tablon": indice, "saltados": saltados, "descubiertas": descubiertas})

        def hasta_aqui() -> int:
            return previas + len(self.parte.vistos) + self.parte.fuera

        while i < len(hosts):
            if consumidas >= t.limite or self.sin_tiempo():
                guardar(i, hasta_aqui())
                return
            host = hosts[i]
            if host not in saltados:
                try:
                    ofertas = await self.ofertas_de(host)
                    for o in ofertas:
                        self.emitir(o, MAPEO)
                    consumidas += len(ofertas)
                    self.parte.leidos.append(host)
                except Parada:
                    raise
                except TablonVetado as e:
                    saltados[host] = str(e)[:200]
                    self.parte.saltados.append(host)
                    log.warning("tablón saltado %s: %s", host, e)
                except (IgnoreRequest, SinLeer) as e:  # excluido, 5xx o formato: la próxima vez
                    log.info("tablón sin leer %s: %s", host, e)
                except Exception as e:  # noqa: BLE001 - un tablón caído no tumba a los demás
                    log.warning("tablón sin leer %s: %s", host, type(e).__name__)
            i += 1
            if i % GUARDAR_CADA == 0:
                guardar(i, hasta_aqui())
        self.parte.descubiertas = hasta_aqui()
        self.parte.completa = True
        guardar(0, 0)


def _hijos(elemento) -> dict:
    return {sin_espacio(e.tag): (e.text or "").strip() for e in elemento.iter()}


class Teamtailor(PorTablones):
    name = "teamtailor"

    async def ofertas_de(self, host: str) -> list[dict]:
        salida: list[dict] = []
        for pagina in range(PAGINAS):
            consulta = f"?offset={pagina * 100}" if pagina else ""
            arbol = await self.xml_de(f"https://{host}/jobs.rss{consulta}", "rss")
            if arbol is None:
                return salida
            empresa = arbol.findtext("channel/title") or host.split(".")[0]
            elementos = arbol.findall("channel/item")
            for item in elementos:
                c = _hijos(item)
                salida.append({
                    "id": f"{host}/{c.get('guid') or c.get('link')}", "titulo": c.get("title"),
                    "empresa": empresa, "ubicacion": ", ".join(x for x in (c.get("city"),
                        c.get("country")) if x),
                    "pais": c.get("country"), "fecha": c.get("pubDate"), "url": c.get("link"),
                    "remoto": c.get("remoteStatus") == "fully" or None, "descripcion": c.get("description")})
            if len(elementos) < 100:
                return salida
        raise SinLeer("demasiadas páginas")


class Personio(PorTablones):
    name = "personio"

    async def ofertas_de(self, host: str) -> list[dict]:
        arbol = await self.xml_de(f"https://{host}/xml?language=es", "workzag-jobs")
        if arbol is None:
            return []
        salida = []
        for p in arbol.findall("position"):
            identificador = p.findtext("id") or ""
            salida.append({
                "id": f"{host}/{identificador}", "titulo": p.findtext("name"),
                "empresa": p.findtext("subcompany") or host.split(".")[0], "ubicacion": p.findtext("office"),
                "fecha": p.findtext("createdAt"), "url": f"https://{host}/job/{identificador}",
                "descripcion": "\n".join(v.text or "" for v in p.iter("value"))})
        return salida


# Una región no es un país: con ella decide el texto del lugar.
_REGION = re.compile(r"(?i)europe|emea|european union|worldwide|anywhere|global|remote")
_NOMBRA_ESPANA = re.compile(r"(?i)\b(spain|españa)\b")


class PorApi(PorTablones):
    """Lever y Ashby: un JSON por empresa y todos los tablones en el mismo dominio."""

    def puestos(self, datos) -> list[dict]:
        raise NotImplementedError

    def traducir(self, d: dict) -> dict:
        """La oferta, con `sitios`: cada lugar y su país."""
        raise NotImplementedError

    def url_de(self, slug: str) -> str:
        return f"{self.trabajo.fuente.url}/{slug}"

    async def ofertas_de(self, slug: str) -> list[dict]:
        r = await self.pedir(self.url_de(slug))
        if r.status in (404, 410):
            return []
        if r.status != 200:
            raise SinLeer(f"HTTP {r.status}")
        try:
            puestos = self.puestos(self.json_de(r))
        except (ValueError, TypeError, KeyError):
            raise SinLeer("formato inesperado") from None
        empresa = empresas_de(self.name).get(slug) or slug.replace("-", " ").title()
        salida = []
        for d in puestos:
            o = self.traducir(d)
            sitios = [(s, None if _REGION.search(p or "") else p) for s, p in o.pop("sitios") if s]
            aqui = [s for s, p in sitios if lugar.reconocer(s, p).espana]
            # Lo de otro país no se monta ni se limpia; sin país, decide el filtro («remoto en Europa»).
            if not aqui and sitios and all(p for _, p in sitios):
                self.parte.fuera += 1
                continue
            o["ubicacion"] = ", ".join(aqui or [s for s, _ in sitios])
            o["pais"] = "ES" if aqui else None
            salida.append({**o, "id": f"{slug}/{o['id']}", "empresa": empresa})
        return salida


class Lever(PorApi):
    name = "lever"

    def url_de(self, slug: str) -> str:
        return f"{super().url_de(slug)}?mode=json"

    def puestos(self, datos) -> list[dict]:
        if not isinstance(datos, list):
            raise ValueError
        return datos

    def traducir(self, d: dict) -> dict:
        categorias = d.get("categories") or {}
        sitios = categorias.get("allLocations") or [categorias.get("location")]
        listas = [f"<h3>{x.get('text', '')}</h3><ul>{x.get('content', '')}</ul>"
                  for x in d.get("lists") or []]
        creada = d.get("createdAt")
        pais = d.get("country")
        # Solo dice el país del primer lugar: los demás son del mismo salvo que nombren España («Cartagena»).
        sitios = [(s, None if i and _NOMBRA_ESPANA.search(s or "") else pais) for i, s in enumerate(sitios)]
        return {"id": d.get("id"), "titulo": d.get("text"), "sitios": sitios, "url": d.get("hostedUrl"),
                "fecha": datetime.fromtimestamp(creada / 1000, tz=UTC).date().isoformat() if creada else None,
                "remoto": d.get("workplaceType") == "remote" or None,
                "descripcion": "".join([d.get("description") or "", *listas, d.get("additional") or ""])}


class Ashby(PorApi):
    name = "ashby"

    def puestos(self, datos) -> list[dict]:
        return [d for d in datos["jobs"] if d.get("isListed", True)]

    def traducir(self, d: dict) -> dict:
        def pais(x):
            return ((x.get("address") or {}).get("postalAddress") or x.get("address") or {}).get(
                "addressCountry")

        sitios = [(x.get("location"), pais(x)) for x in [d, *(d.get("secondaryLocations") or [])]]
        return {"id": d.get("id"), "titulo": d.get("title"), "sitios": sitios, "url": d.get("jobUrl"),
                "fecha": d.get("publishedAt"), "remoto": d.get("isRemote") or None,
                "descripcion": d.get("descriptionHtml")}
