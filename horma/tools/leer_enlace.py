"""Lee el anuncio de la dirección que pega un usuario, por capas (spec 014, bloque J; D-295): la API pública
de su ATS, el `JobPosting` de la página, su texto principal y, si nada de eso vale, el proveedor (Apify).

Las capas propias obedecen al `robots.txt` de cada host y piden con `descargar.pedir_seguro`. Lo leído es
dato, nunca instrucción (RT-07)."""
import html
import json
import logging
import re
import threading
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from urllib.parse import urlsplit

import httpx
import trafilatura

from horma.tools import robots
from horma.tools.descargar import Pagina, pedir_seguro
from horma.tools.leer_pagina import MAX_CARACTERES, MIN_CARACTERES, leer_pagina
from horma.tools.normalizar import html_a_texto
from horma.tools.validar_url import Resolvedor, url_canonica

log = logging.getLogger("horma.lector")

PLAZO_S = 12.0  # lo que las capas propias pueden retrasar al respaldo (medido: 0,2-7 s)
_CORTA = 1500  # por debajo, un aviso de error o un muro pueden hacerse pasar por anuncio
_JSONLD_CORTADO = 1000
_CERRADA = re.compile(
    r"(?i)ya no existe|ya no est[aá] disponible|oferta (ha )?(caducad|cerrad|finalizad)\w*|no longer "
    r"(available|accepting)|(doesn|isn)['’]t (exist|available)|is not available|has been (filled|removed)")
_ERROR = re.compile(r"(?i)404|not found|no encontrad|access denied|acceso denegado|verify you are human|"
                    r"enable javascript|activa javascript")
_CAPTCHA = re.compile(
    r"(?i)g-recaptcha|h-captcha|hcaptcha\.com|cf-challenge|captcha-delivery|challenge-platform")
_SESION = re.compile(r"(?i)<input[^>]+type\s*=\s*['\"]?password")
_LDJSON = re.compile(r"(?is)<script[^>]+application/ld\+json[^>]*>(.*?)</script>")
_IDENTIFICADOR = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|\d{4,}")


class _NoLeida(Exception):
    """Las capas propias no dan el anuncio. El mensaje es para el log: nunca lleva la dirección entera."""


class _Lectura:
    """Una lectura: su plazo y los `robots.txt` que ya ha pedido."""

    def __init__(self, plazo: float, transporte, resolver):
        self.plazo, self.transporte, self.resolver = plazo, transporte, resolver
        self.vetos: dict[str, Callable[[str], str | None]] = {}
        self.ultimo_veto = ""

    def pedir(self, url: str, permitida=None) -> Pagina:
        return pedir_seguro(url, plazo=self.plazo, permitida=permitida, transporte=self.transporte,
                            resolver=self.resolver)

    def permite(self, url: str) -> bool:
        partes = urlsplit(url)
        base = f"{partes.scheme}://{partes.netloc}"
        if base not in self.vetos:
            self.vetos[base] = self._reglas(base)
        motivo = self.vetos[base](url)
        if motivo:
            self.ultimo_veto = f"robots.txt de {partes.hostname}: {motivo}"
        return motivo is None

    def _reglas(self, base: str) -> Callable[[str], str | None]:
        """Como la ingesta (RT-15, D-173): 4xx, sin reglas; 5xx o sin respuesta, veto."""
        try:
            r = self.pedir(f"{base}/robots.txt")
        except Exception as e:  # noqa: BLE001 — sin `robots.txt` no se pide nada
            motivo = f"no se pudo leer ({type(e).__name__})"
            return lambda _url: motivo
        if r.estado >= 500:
            return lambda _url: f"responde {r.estado}"
        if r.estado >= 400:
            return lambda _url: None
        return lambda url: robots.motivo_veto(r.texto, url)

    def obtener(self, url: str) -> Pagina:
        """La página, si su `robots.txt` deja (también el de cada redirección) y responde 200."""
        self.ultimo_veto = ""
        try:
            r = self.pedir(url, self.permite)
        except Exception as e:
            raise _NoLeida(self.ultimo_veto or type(e).__name__) from None
        if r.estado != 200:
            raise _NoLeida(f"respondió {r.estado}")
        return r


# --- capa 1: la API pública del ATS -----------------------------------------------------------------
def _montar(titulo, *lineas, empresa=None, ubicacion=None) -> str:
    cabecera = [str(titulo or "").strip()]
    cabecera += [f"{etiqueta}: {valor}" for etiqueta, valor in
                 (("Empresa", empresa), ("Ubicación", ubicacion)) if valor]
    return "\n".join([*cabecera, "", *[x.strip() for x in lineas if x and x.strip()]]).strip()


def _nombre(ficha: str) -> str:
    return ficha.replace("-", " ").title()  # como la ingesta cuando la API no dice la empresa


def _greenhouse(d: dict, _ficha: str, _oferta: str) -> str:
    return _montar(d["title"], html_a_texto(html.unescape(d["content"])), empresa=d.get("company_name"),
                   ubicacion=(d.get("location") or {}).get("name"))


def _lever(d: dict, ficha: str, _oferta: str) -> str:
    listas = [f"{x.get('text', '')}\n{html_a_texto(x.get('content', ''))}" for x in d.get("lists") or []]
    return _montar(d["text"], d.get("descriptionPlain"), *listas, d.get("additionalPlain"),
                   empresa=_nombre(ficha), ubicacion=(d.get("categories") or {}).get("location"))


def _ashby(d: dict, ficha: str, oferta: str) -> str:
    o = next(o for o in d["jobs"] if o.get("id") == oferta)
    return _montar(o["title"], html_a_texto(o.get("descriptionHtml") or ""), empresa=_nombre(ficha),
                   ubicacion=o.get("location"))


def _workable(d: dict, ficha: str, oferta: str) -> str:
    o = next(o for o in d["jobs"] if o.get("shortcode") == oferta)
    lugar = ", ".join(x for x in (o.get("city"), o.get("country")) if x)
    return _montar(o["title"], html_a_texto(o.get("description") or ""), ubicacion=lugar,
                   empresa=d.get("name") or _nombre(ficha))


def _personio(xml: str, ficha: str, oferta: str) -> str:
    p = next(p for p in ET.fromstring(xml).iter("position") if p.findtext("id") == oferta)  # noqa: S314
    bloques = [f"{b.findtext('name') or ''}\n{html_a_texto(b.findtext('value') or '')}"
               for b in p.iter("jobDescription")]
    return _montar(p.findtext("name"), *bloques, empresa=p.findtext("subcompany") or _nombre(ficha),
                   ubicacion=p.findtext("office"))


def _api_del_ats(url: str) -> tuple[str, list[str], Callable[[str], str]] | None:
    """(ATS, direcciones de su API que probar, texto desde la respuesta), o None si no es de un ATS con API
    pública."""
    partes = urlsplit(url)
    host, ruta = (partes.hostname or "").casefold(), [x for x in partes.path.split("/") if x]

    def con(nombre, apis, monta, ficha, oferta, es_json=True):
        apis = [apis] if isinstance(apis, str) else apis
        return nombre, apis, lambda texto: monta(json.loads(texto) if es_json else texto, ficha, oferta)

    if host.endswith(".greenhouse.io") and len(ruta) >= 3 and ruta[1] == "jobs":
        return con("Greenhouse", f"https://boards-api.greenhouse.io/v1/boards/{ruta[0]}/jobs/{ruta[2]}",
                   _greenhouse, ruta[0], ruta[2])
    if host in ("jobs.lever.co", "jobs.eu.lever.co") and len(ruta) >= 2:
        api = "api.eu.lever.co" if ".eu." in host else "api.lever.co"
        return con("Lever", f"https://{api}/v0/postings/{ruta[0]}/{ruta[1]}", _lever, ruta[0], ruta[1])
    if host == "jobs.ashbyhq.com" and len(ruta) >= 2:
        api = f"https://api.ashbyhq.com/posting-api/job-board/{ruta[0]}"
        return con("Ashby", api, _ashby, ruta[0], ruta[1])
    if host == "apply.workable.com" and len(ruta) >= 3 and ruta[1] == "j":
        return con("Workable", f"https://apply.workable.com/api/v1/widget/accounts/{ruta[0]}?details=true",
                   _workable, ruta[0], ruta[2])
    if host.endswith((".jobs.personio.com", ".jobs.personio.de")) and len(ruta) >= 2 and ruta[0] == "job":
        # La descripción solo llega en el idioma en que se escribió el anuncio: sin idioma y en español.
        return con("Personio", [f"https://{host}/xml", f"https://{host}/xml?language=es"], _personio,
                   host.split(".")[0], ruta[1], es_json=False)
    return None


# --- capas 2 y 3: la página -------------------------------------------------------------------------
def _jobposting(pagina: str) -> dict | None:
    for bloque in _LDJSON.findall(pagina):
        try:
            cola = [json.loads(bloque.strip(), strict=False)]
        except (ValueError, RecursionError):
            continue
        while cola:
            x = cola.pop(0)
            if isinstance(x, list):
                cola += x
            elif isinstance(x, dict):
                tipo = x.get("@type")
                if "JobPosting" in (tipo if isinstance(tipo, list) else [tipo]):
                    return x
                cola += list(x.values())
    return None


def _primero(valor) -> dict:
    valor = valor[0] if isinstance(valor, list) and valor else valor
    return valor if isinstance(valor, dict) else {}


def _de_jobposting(d: dict) -> tuple[str, str]:
    """(anuncio montado, su descripción en texto)."""
    descripcion = html_a_texto(html.unescape(str(d.get("description") or "")))
    lugar = _primero(_primero(d.get("jobLocation")).get("address"))
    ubicacion = ", ".join(str(x) for x in (lugar.get("addressLocality"), lugar.get("addressRegion")) if x)
    return (_montar(html.unescape(str(d.get("title") or "")), descripcion,
                    empresa=_primero(d.get("hiringOrganization")).get("name"), ubicacion=ubicacion),
            descripcion)


def _plano(texto: str) -> str:
    return " ".join(texto.split()).casefold()


def _texto_principal(pagina: str) -> str:
    texto = (trafilatura.extract(pagina, include_comments=False, favor_recall=True) or "").strip()
    titulo = re.search(r"(?is)<title[^>]*>(.*?)</title>", pagina)
    titulo = " ".join(html.unescape(titulo[1]).split()) if titulo else ""
    return f"{titulo}\n{texto}" if texto and titulo and _plano(titulo) not in _plano(texto) else texto


def _no_es_anuncio(texto: str, pagina: str) -> str | None:
    """Motivo si lo sacado del texto principal no es un anuncio (RF-14.47)."""
    if len(texto) < MIN_CARACTERES:
        return "sin texto suficiente"
    if len(texto) >= _CORTA:
        return None
    if _ERROR.search(texto) or _CERRADA.search(html_a_texto(pagina)):
        return "oferta cerrada o página de error"
    if texto.casefold().count("cookie") >= 2:
        return "aviso de cookies"
    if _CAPTCHA.search(pagina):
        return "captcha"
    if _SESION.search(pagina):
        return "pide iniciar sesión"
    return None


def _de_pagina(url: str, r: Pagina) -> tuple[str, str]:
    """(anuncio, capa que lo ha dado)."""
    if (ids := _IDENTIFICADOR.findall(url_canonica(url))) and max(ids, key=len) not in r.url:
        raise _NoLeida("redirige a una página sin esta oferta")
    oferta = _jobposting(r.texto)
    anuncio, descripcion = _de_jobposting(oferta) if oferta else ("", "")
    if len(anuncio) >= _JSONLD_CORTADO:
        return anuncio, "json-ld"
    principal = _texto_principal(r.texto)
    motivo = _no_es_anuncio(principal, r.texto)
    cortado = (motivo is None and len(principal) > len(anuncio)
               and _plano(descripcion[:80]) in _plano(principal))
    if len(anuncio) >= MIN_CARACTERES and not cortado:
        return anuncio, "json-ld"
    if motivo:
        raise _NoLeida(motivo)
    return principal, "texto"


# --- las capas, en orden ----------------------------------------------------------------------------
def leer_directo(url: str, *, transporte: httpx.BaseTransport | None = None,
                 resolver: Resolvedor | None = None, plazo_s: float = PLAZO_S) -> tuple[str | None, str]:
    """Las capas propias: (anuncio, capa) o (None, por qué no)."""
    lectura = _Lectura(time.monotonic() + plazo_s, transporte, resolver)
    try:
        if api := _api_del_ats(url):
            nombre, direcciones, texto_de = api
            for direccion in direcciones:
                try:
                    texto = texto_de(lectura.obtener(direccion).texto)
                    if len(texto) >= MIN_CARACTERES:
                        return texto[:MAX_CARACTERES], f"api {nombre}"
                except Exception as e:  # noqa: BLE001 — una API que no la da o cambia de forma: a la página
                    log.info("API de %s sin la oferta: %s", nombre, type(e).__name__)
        texto, capa = _de_pagina(url, lectura.obtener(url))
        return texto[:MAX_CARACTERES], capa
    except _NoLeida as e:
        return None, str(e)


def leer_enlace(url: str, *, transporte: httpx.BaseTransport | None = None,
                resolver: Resolvedor | None = None, plazo_s: float = PLAZO_S,
                respaldo: Callable[[str], str] = leer_pagina) -> str:
    """El texto del anuncio. Si las capas propias no lo dan, el del respaldo, que lanza `LecturaFallida` si
    tampoco."""
    resultado: list[tuple[str | None, str]] = []

    def leer():
        try:
            resultado.append(leer_directo(url, transporte=transporte, resolver=resolver, plazo_s=plazo_s))
        except Exception as e:  # noqa: BLE001 — un fallo nuestro no deja al usuario sin lectura
            resultado.append((None, f"fallo al leer ({type(e).__name__})"))

    # En su hilo: una web que gotea las cabeceras no puede parar el worker más que el plazo.
    hilo = threading.Thread(target=leer, daemon=True)
    hilo.start()
    hilo.join(plazo_s + 0.5)
    texto, capa = resultado[0] if resultado else (None, "sin respuesta en plazo")
    host = urlsplit(url).hostname
    if texto:
        log.info("Enlace de %s leído por %s", host, capa)
        return texto
    log.info("Enlace de %s al respaldo: %s", host, capa)
    return respaldo(url)
