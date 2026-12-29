"""Spec 014 · lector genérico `web_empleo` (D-195): sitemap → ficha → `JobPosting`, sin selectores por web.
Webs inventadas."""
import gzip
import json
from datetime import UTC, datetime

import httpx
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.tools.semilla import fuentes_semilla

HOY = datetime.now(UTC).date().isoformat()
BASE = "empleo.acme.test"
TEXTO = "Atención al público en la tienda, reposición y cobro en caja."


def _pasada(rutas, parametros=None, api=None):
    plantilla = next(f for f in fuentes_semilla() if f.nombre == "lidl")
    fuente = plantilla.model_copy(update={
        "nombre": "acme", "web": f"https://{BASE}", "url": f"https://{BASE}/sitemap.xml", "activa": True,
        "conector": "web_empleo", "parametros": parametros or {}}).model_dump()
    api, web = api or ApiFalsa(), Web(rutas)
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": None}, "fuente": fuente}, web.http())
    return api, api.cierres[-1], web


def _xml(texto):
    return httpx.Response(200, text=texto, headers={"Content-Type": "application/xml"})


def _urlset(*urls):
    return "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>"


def _indice(*urls):
    return _xml("<sitemapindex>" + "".join(f"<sitemap><loc>{u}</loc></sitemap>" for u in urls)
                + "</sitemapindex>")


def _ficha(titulo, **cambios):
    datos = {"@type": "JobPosting", "title": titulo, "description": f"<p>{TEXTO}</p>", "datePosted": HOY,
             "hiringOrganization": {"name": "Acme"},
             "jobLocation": {"address": {"addressLocality": "Madrid", "addressCountry": "ES"}}, **cambios}
    return f'<html><script type="application/ld+json">{json.dumps(datos)}</script></html>'


def _titulos(api):
    return [o.datos["titulo"] for o in api.publicadas]


def test_sigue_el_indice_de_sitemaps_tambien_comprimidos_y_solo_pide_fichas_de_empleo():
    comprimido = httpx.Response(200, content=gzip.compress(_urlset(
        f"https://{BASE}/oferta/2", f"https://{BASE}/aviso-legal").encode()),
        headers={"Content-Type": "application/gzip"})
    rutas = {f"{BASE}/sitemap.xml": _indice(f"https://{BASE}/a.xml", f"https://{BASE}/b.xml.gz"),
             f"{BASE}/a.xml": _xml(_urlset(f"https://{BASE}/oferta/1", f"https://{BASE}/blog/noticia")),
             f"{BASE}/b.xml.gz": comprimido,
             f"{BASE}/oferta/1": _ficha("Cajera"), f"{BASE}/oferta/2": _ficha("Reponedor")}

    api, fin, web = _pasada(rutas)

    assert _titulos(api) == ["Cajera", "Reponedor"] and fin["completa"]
    assert api.publicadas[0].url == f"https://{BASE}/oferta/1"
    assert "/blog/noticia" not in web.pedidas() and "/aviso-legal" not in web.pedidas()


def test_no_sale_del_dominio_de_la_web():
    rutas = {f"{BASE}/sitemap.xml": _indice("https://otra.test/s.xml", f"https://{BASE}/a.xml"),
             f"{BASE}/a.xml": _xml(_urlset("https://otra.test/oferta/9", "http://127.0.0.1/oferta/8",
                                           f"https://{BASE}/oferta/1")),
             f"{BASE}/oferta/1": _ficha("Cajera")}

    api, _, web = _pasada(rutas)

    assert _titulos(api) == ["Cajera"]
    assert {r.url.host for r in web.peticiones} == {BASE}


def test_una_ficha_sin_titulo_o_sin_texto_no_entra_y_el_patron_se_puede_fijar():
    urls = [f"https://{BASE}/p/{i}" for i in (1, 2, 3)]
    rutas = {f"{BASE}/sitemap.xml": _xml(_urlset(*urls)), f"{BASE}/p/1": _ficha("Cajera"),
             f"{BASE}/p/2": _ficha("Sin texto", description=""), f"{BASE}/p/3": _ficha("")}

    api, _, _ = _pasada(rutas, parametros={"patron": "/p/"})

    assert _titulos(api) == ["Cajera"]
