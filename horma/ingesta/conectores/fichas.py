"""Webs sin fichero de ofertas: un listado (sitemap o páginas) y una ficha por oferta.

Solo se pide la ficha de lo nuevo o cambiado (RT-18). Lo que el filtro descartó se recuerda para no pedirlo
otra
vez."""
import gzip
import io
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from urllib.parse import urljoin, urlsplit

from parsel import Selector
from w3lib.url import add_or_replace_parameter

from horma.ingesta.conectores.base import Conector
from horma.tools import lugar

log = logging.getLogger("horma.ingesta")
MAPEO = {"id": "id", "titulo": "titulo", "empresa": "empresa", "ubicacion": "ubicacion", "pais": "pais",
         "fecha": "fecha", "url": "url", "caduca": "caduca", "descripcion": "descripcion", "remoto": "remoto"}
PAGINAS = 200
GUARDAR_CADA = 25
DIAS_SIN_REINTENTO = 7  # una ficha que llegó sin datos no se vuelve a pedir hasta pasados estos días
# Motivos del filtro que no cambian mientras la ficha no cambie.
NO_REPETIR = ("fuera_espana", "antigua", "cerrada")


@dataclass(frozen=True)
class Entrada:
    url: str
    id: str = ""
    datos: dict = field(default_factory=dict)  # lo que ya dice el listado
    marca: str = ""  # cambia cuando cambia la oferta (`lastmod`)

    @property
    def clave(self) -> str:
        return self.id or urlsplit(self.url).path.strip("/")


def texto_de(selector) -> str:
    return " ".join(" ".join(selector.xpath(".//text()").getall()).split())


def job_posting(pagina: str) -> dict | None:
    for bloque in re.findall(r"(?s)<script[^>]+application/ld\+json[^>]*>(.*?)</script>", pagina):
        try:
            datos = json.loads(bloque.strip(), strict=False)
        except json.JSONDecodeError:
            continue
        pila = datos if isinstance(datos, list) else [datos]
        while pila:
            d = pila.pop()
            if isinstance(d, dict):
                if d.get("@type") == "JobPosting":
                    return d
                pila += d.get("@graph", [])
    return None


def de_job_posting(d: dict) -> dict:
    sitios = d.get("jobLocation") or [{}]
    sitio = sitios[0] if isinstance(sitios, list) else sitios
    direccion = (sitio.get("address") if isinstance(sitio, dict) else None) or {}
    pais = direccion.get("addressCountry") or ""
    empresa = d.get("hiringOrganization") or ""
    return {"titulo": d.get("title"), "descripcion": d.get("description"),
            "empresa": empresa.get("name") if isinstance(empresa, dict) else str(empresa),
            "ubicacion": direccion.get("addressLocality"),
            "pais": pais.get("name") if isinstance(pais, dict) else str(pais),
            "fecha": d.get("datePosted"), "caduca": d.get("validThrough")}


class Fichas(Conector):
    async def listar(self) -> tuple[list[Entrada], bool]:
        """Las ofertas del listado y si se ha visto entero."""
        raise NotImplementedError

    def ficha(self, pagina: str) -> dict | None:
        d = job_posting(pagina)
        return de_job_posting(d) if d else None

    async def pagina(self, url: str) -> str:
        r = await self.pedir(url)
        self.exigir_200(r)
        return r.text

    async def paginar(self, url_pagina, leer) -> tuple[list[Entrada], bool]:
        """Recorre el listado hasta una página sin novedades. `url_pagina(n, cuántas_van)`."""
        vistas: dict[str, Entrada] = {}
        for n in range(PAGINAS):
            r = await self.pedir(url_pagina(n, len(vistas)))
            if r.status == 404 and n:
                return list(vistas.values()), True
            self.exigir_200(r)
            antes = len(vistas)
            vistas.update({e.url: e for e in leer(r.text)})
            if len(vistas) == antes:
                return list(vistas.values()), True
            if len(vistas) >= self.trabajo.limite or self.sin_tiempo():
                break
        return list(vistas.values()), False

    async def _leer(self) -> None:
        t = self.trabajo
        entradas, entero = await self.listar()
        marcas = dict(t.estado.get("marcas") or {})
        descartadas = dict(t.estado.get("descartadas") or {})
        no_leidas = dict(t.estado.get("no_leidas") or {})  # ficha sin datos: se reintenta pasados 7 días
        hoy = datetime.now(UTC).date()
        for e in entradas:
            self.visto(e.clave)

        def guardar() -> None:
            claves = {e.clave for e in entradas}
            t.al_pagina({"marcas": {k: v for k, v in marcas.items() if k in claves or not entero},
                         "descartadas": {k: v for k, v in descartadas.items() if k in claves or not entero},
                         "no_leidas": {k: v for k, v in no_leidas.items() if k in claves or not entero}})

        pedidas = con_datos = 0
        sin_datos: list[str] = []
        for e in entradas:
            if descartadas.get(e.clave) == e.marca:
                continue
            desde = no_leidas.get(e.clave)
            if desde and (hoy - date.fromisoformat(desde)).days < DIAS_SIN_REINTENTO:
                continue
            if e.clave in t.conocidas and marcas.get(e.clave, "") == e.marca:
                t.al_leer(None)
                continue
            if pedidas >= t.limite or self.sin_tiempo():
                entero = False
                break
            r = await self.pedir(e.url)
            pedidas += 1
            if r.status == 410:  # RF-14.19: se cierra sin esperar a dos ausencias
                self.parte.retiradas.append(e.clave)
            if r.status in (404, 410):
                self.parte.vistos.pop(e.clave, None)
                continue
            if r.status != 200 or not (datos := self.ficha(r.text)):
                log.warning("ficha no leída %s: HTTP %s", e.clave, r.status)
                if r.status == 200:  # llega sin datos: si no, cada pasada pide las mismas
                    no_leidas[e.clave] = hoy.isoformat()
                    sin_datos.append(e.clave)
                continue
            con_datos += 1
            if datos.get("retirada"):  # la página sigue, pero dice que la oferta está cerrada
                self.parte.retiradas.append(e.clave)
                self.parte.vistos.pop(e.clave, None)
                descartadas[e.clave] = e.marca
                continue
            oferta = self.completar(e, datos)
            motivo = self.emitir(oferta, MAPEO, oferta.pop("campos", None))
            if motivo in NO_REPETIR:
                descartadas[e.clave] = e.marca
            marcas[e.clave] = e.marca
            if pedidas % GUARDAR_CADA == 0:
                guardar()
        if sin_datos and not con_datos:  # la web cambió de formato: no es completa y se reintenta mañana
            for clave in sin_datos:
                no_leidas.pop(clave, None)
            guardar()
            raise self.parte.parar(f"Ninguna ficha dio datos ({len(sin_datos)}): la web cambió de formato")
        guardar()
        self.parte.completa = entero

    def completar(self, e: Entrada, datos: dict) -> dict:
        p = self.trabajo.parametros
        juntos = {**e.datos, **{k: v for k, v in datos.items() if v}}
        return {**juntos, "id": e.clave, "url": e.url, "empresa": p.get("empresa") or juntos.get("empresa"),
                "pais": juntos.get("pais") or p.get("pais")}


class Sitemap(Fichas):
    """Workday y Lidl: el sitemap dice las ofertas y cada ficha lleva su `JobPosting`."""
    name = "sitemap"

    async def listar(self):
        xml = await self.pagina(self.trabajo.fuente.url)
        patron = str(self.trabajo.parametros.get("patron", ""))
        entradas = []
        for bloque in re.findall(r"(?s)<url>(.*?)</url>", xml):
            loc = re.search(r"<loc>([^<]+)</loc>", bloque)
            if loc and patron in loc[1]:
                marca = re.search(r"<lastmod>([^<]+)</lastmod>", bloque)
                entradas.append(Entrada(loc[1].strip(), marca=marca[1].strip() if marca else ""))
        return sorted(entradas, key=lambda e: not _lugar_de_la_url(e.url).espana), True


def _lugar_de_la_url(url: str):
    """Workday pone el lugar en la URL: `/job/Madrid---Sanofi/Título_R1`."""
    if not (m := re.search(r"/job/([^/]+)/", url)):
        return lugar.Lugar()
    return lugar.reconocer(re.sub(r"-{2,}", ", ", m[1]).replace("-", " "))


_RUTA_DE_EMPLEO = re.compile(
    r"(?i)/(?:jobs?|ofertas?|empleos?|vacantes?|vacancy|positions?|careers?|trabajos?)(?:[-_][^/]*)?/.")
MAX_SITEMAPS = 20
MAX_SITEMAP = 20_000_000  # bytes descomprimidos


class WebEmpleo(Sitemap):
    """Cualquier web con sitemap y `JobPosting` en sus fichas, sin selectores propios (D-195). No sale del
    dominio de la fuente: lo que diga un sitemap ajeno no lleva al ingestor a otra parte."""
    name = "web_empleo"

    async def listar(self):
        inicio = self.trabajo.fuente.url
        dominio = urlsplit(inicio).hostname
        patron = self.trabajo.parametros.get("patron")
        vale = (lambda u: patron in u) if patron else _RUTA_DE_EMPLEO.search
        cola, vistos, entradas = [inicio], {inicio}, {}
        for url in cola:  # la cola crece con los índices; como mucho, MAX_SITEMAPS
            r = await self.pedir(url)
            self.exigir_200(r)
            cuerpo = r.body
            if cuerpo.startswith(b"\x1f\x8b"):  # un `.xml.gz`, servido como fichero
                cuerpo = gzip.GzipFile(fileobj=io.BytesIO(cuerpo)).read(MAX_SITEMAP + 1)
            if len(cuerpo) > MAX_SITEMAP:
                raise self.parte.parar(f"Sitemap de más de {MAX_SITEMAP // 1_000_000} MB")
            xml = cuerpo.decode("utf-8", errors="replace")
            es_indice = "<sitemapindex" in xml
            for bloque in re.findall(r"(?s)<(?:sitemap|url)>(.*?)</(?:sitemap|url)>", xml):
                loc = re.search(r"<loc>\s*([^<\s]+)", bloque)
                if not loc or urlsplit(loc[1]).hostname != dominio:
                    continue
                if es_indice:
                    if loc[1] not in vistos:
                        vistos.add(loc[1])
                        cola.append(loc[1])
                elif vale(loc[1]):
                    marca = re.search(r"<lastmod>([^<]+)</lastmod>", bloque)
                    entradas[loc[1]] = Entrada(loc[1], marca=marca[1].strip() if marca else "")
            if len(cola) > MAX_SITEMAPS:
                del cola[MAX_SITEMAPS:]
        return list(entradas.values()), len(vistos) <= MAX_SITEMAPS

    def ficha(self, pagina: str) -> dict | None:
        """Sin título o sin texto no es una oferta que se pueda enseñar."""
        datos = super().ficha(pagina)
        return datos if datos and datos["titulo"] and datos["descripcion"] else None


class Talentclue(Fichas):
    name = "talentclue"

    async def listar(self):
        pagina = await self.pagina(self.trabajo.fuente.url)
        urls = dict.fromkeys(re.findall(r'href="(https://careers\.talentclue\.com/es/node/\d+/\d+/modal)"',
                                        pagina))
        return [Entrada(u) for u in urls], True

    def ficha(self, pagina: str) -> dict | None:
        """Con JSON-LD, el de siempre; el 8-dic la web lo dejó vacío y los datos están en el HTML (T50)."""
        if datos := super().ficha(pagina):
            return datos
        arbol = Selector(text=pagina)
        resumen = {}
        for fila in arbol.css(".job-summary__text"):
            if (clave := texto_de(fila.css("strong"))).endswith(":"):
                resumen.setdefault(clave[:-1].strip(), texto_de(fila).removeprefix(clave).strip())
        bloques = [b for b in arbol.css(".job-description .job-description__content").getall()
                   if texto_de(Selector(text=b))]
        if not (titulo := resumen.get("Posición") or texto_de(arbol.css("h1"))) or not bloques:
            return None
        lugar = re.match(r"(.*?)\s*\(([^)]*)\)\s*$", resumen.get("Ubicación", ""))
        return {"titulo": titulo, "descripcion": chr(10).join(bloques),
                "empresa": texto_de(arbol.css("h2.job-description__title")[:1]) or None,
                "ubicacion": lugar[1] if lugar else resumen.get("Ubicación"),
                "pais": lugar[2] if lugar else None}


class Ananda(Fichas):
    name = "ananda"

    async def listar(self):
        base = self.trabajo.fuente.url

        def leer(pagina):
            return [Entrada(u) for u in re.findall(
                r'href="(https://oficina-virtual\.ananda\.es/oferta/\d+)"', pagina)]
        return await self.paginar(lambda n, _: add_or_replace_parameter(base, "pag", str(n + 1)), leer)


class Bizneo(Fichas):
    """Imán y Grupo Crit."""
    name = "bizneo"

    async def listar(self):
        base = self.trabajo.fuente.url

        def leer(pagina):
            return [Entrada(urljoin(base, a.attrib["href"]), datos={
                "titulo": texto_de(a.css(".title")), "ubicacion": texto_de(a.css(".details span")[:1])})
                for a in Selector(text=pagina).css("a.job-card[href]")]
        return await self.paginar(lambda n, _: add_or_replace_parameter(base, "page", str(n + 1)), leer)

    def ficha(self, pagina: str) -> dict | None:
        arbol = Selector(text=pagina)
        fecha = re.search(r"Publicada\s*<i>([^<]+)</i>", pagina)
        cuerpo = "\n".join(arbol.css("div.general-content").getall())
        return {"titulo": texto_de(arbol.css("h1")), "descripcion": cuerpo,
                "fecha": fecha[1].strip() if fecha else ""} if cuerpo else None


class Eurofirms(Fichas):
    name = "eurofirms"

    async def listar(self):
        base = self.trabajo.fuente.url

        def leer(pagina):
            salida = []
            for a in Selector(text=pagina).css("a[href]"):
                if art := a.css("article[data-offerid]"):
                    salida.append(Entrada(urljoin(base, a.attrib["href"]), id=art[0].attrib["data-offerid"],
                                          datos={"titulo": texto_de(art.css("h3")),
                                                 "ubicacion": texto_de(art.css("h4"))}))
            return salida
        return await self.paginar(lambda n, _: add_or_replace_parameter(base, "page", str(n + 1)), leer)

    def ficha(self, pagina: str) -> dict | None:
        # El JSON-LD trae la descripción cortada: se lee la sección entera.
        secciones = [s.get() for s in Selector(text=pagina).css("section.psf-offer-detail-section")
                     if "Descripci" in texto_de(s.css("h2"))]
        fecha = re.search(r"(?s)Fecha de publicaci.{0,300}?(\d{2}/\d{2}/\d{4})", pagina)
        return {"descripcion": "\n".join(secciones), "fecha": fecha[1]
                if fecha else ""} if secciones else None


class SuccessFactors(Fichas):
    """Meliá, Mapfre, Grifols…: si el listado dice el lugar, solo se piden las fichas de España."""
    name = "successfactors"

    async def listar(self):
        base = self.trabajo.fuente.url

        def leer(pagina):
            salida = []
            for fila in Selector(text=pagina).css("tr.data-row, li.job-tile"):
                if a := fila.css('a[href*="/job/"]'):
                    salida.append(Entrada(urljoin(base, a[0].attrib["href"]), datos={
                        "titulo": texto_de(a[:1]), "ubicacion": texto_de(fila.css(".jobLocation")[:1])}))
            return salida
        entradas, entero = await self.paginar(
            lambda _, van: f"{base.rstrip('/')}/search/?q=&startrow={van}", leer)
        # Hay listados sin lugar (Hospiten, Cofares): entonces lo dice la ficha.
        espana = [e for e in entradas if not e.datos["ubicacion"] or lugar.reconocer(
            e.datos["ubicacion"], str(self.trabajo.parametros.get("pais", "")) or None).espana]
        self.parte.fuera += len(entradas) - len(espana)
        return espana, entero

    def ficha(self, pagina: str) -> dict | None:
        arbol = Selector(text=pagina)

        def dato(nombre):
            n = arbol.css(f'[itemprop="{nombre}"]')[:1]
            return (n[0].attrib.get("content") or texto_de(n)) if n else ""
        cuerpo = arbol.css(".jobdescription").get()
        return {"titulo": dato("title") or texto_de(arbol.css("h1")), "descripcion": cuerpo,
                "fecha": dato("datePosted"), "caduca": dato("validThrough"), "pais": dato("addressCountry"),
                "ubicacion": dato("addressLocality") or dato("streetAddress")} if cuerpo else None

    def completar(self, e: Entrada, datos: dict) -> dict:
        if e.datos["ubicacion"]:  # el lugar del listado manda
            datos = {**datos, "ubicacion": "", "pais": ""}
        return super().completar(e, datos)


class MichaelPage(Fichas):
    """El nombre del consultor está en la página, no en el `JobPosting`: no se lee (RT-19)."""
    name = "michaelpage"

    async def listar(self):
        base = self.trabajo.fuente.url

        def leer(pagina):
            return [Entrada(urljoin(base, h)) for h in re.findall(r'href="(/job-detail/[^"?#]+)"', pagina)]
        return await self.paginar(lambda n, _: add_or_replace_parameter(base, "page", str(n)), leer)


class Manfred(Sitemap):
    """Su `JobPosting` va sin lugar y con una descripción muy corta: se leen los datos de la página. La
    sección del equipo no, porque nombra a personas (RT-19)."""
    name = "manfred"

    def ficha(self, pagina: str) -> dict | None:
        bloque = re.search(r'(?s)<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pagina)
        try:
            o = json.loads(bloque[1], strict=False)["props"]["pageProps"]["offer"]
            publicada = json.loads(o.get("jsonld") or "{}", strict=False).get("datePosted")
        except (TypeError, KeyError, json.JSONDecodeError):
            return None
        if o.get("active") is False:
            return {"retirada": True}

        def de(seccion: str, campo: str):
            return (o.get(seccion) or {}).get(campo) or ""

        habilidades = de("skillsSectionData", "skills") or {}
        partes = [
            de("heroSectionData", "jobDescription"), de("requirementsSectionData", "requirementsIntro"),
            *(x.get("item", "") for x in de("requirementsSectionData", "responsabilities") or []),
            de("howSectionData", "howIntro"), de("whenSectionData", "whenIntro"),
            de("skillsSectionData", "intro"),
            ", ".join(x.get("skill", "") for nivel in ("must", "nice") for x in habilidades.get(nivel) or [])]
        sitios = o.get("locationsSummary") or {}
        ciudades = [*(sitios.get("trimmedCities") or []), *(sitios.get("extraCities") or [])]
        remoto = o.get("remote") == 100
        return {"titulo": o.get("title"), "empresa": o.get("company"), "fecha": publicada,
                "ubicacion": ", ".join(ciudades) or ("Remoto" if remoto else ""), "remoto": remoto or None,
                "campos": {"remote": o.get("remote")},
                "descripcion": "".join(f"<p>{x}</p>" for x in partes if x)}
