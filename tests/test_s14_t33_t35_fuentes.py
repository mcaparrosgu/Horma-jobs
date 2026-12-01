"""Spec 014 · T33 a T35 (RF-14.23): fuentes de la tanda 2, con webs inventadas con la forma de cada una."""
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.ingesta.middlewares import bloqueo
from horma.tools.semilla import fuentes_semilla

HOY = datetime.now(UTC).date()
SEMILLA = {f.nombre: f for f in fuentes_semilla()}
TEXTO = "Atención al público en tienda."
JUNTA = "https://www.juntadeandalucia.es/organismos/transparencia/empleo-publico/entidades-instrumentales"


def _pasada(nombre, rutas):
    api, web = ApiFalsa(), Web(rutas)
    fuente = SEMILLA[nombre].model_copy(update={"activa": True}).model_dump()
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": None}, "fuente": fuente}, web.http())
    return api, api.cierres[-1], web


def _xml(texto):
    return httpx.Response(200, text=texto, headers={"Content-Type": "application/xml"})


def _posting(descripcion=f"<p>{TEXTO}</p>", **mas):
    datos = {"@type": "JobPosting", "title": "Reponedor", "description": descripcion,
             "datePosted": HOY.isoformat(), "hiringOrganization": {"name": "Otra"},
             "jobLocation": {"address": {"addressLocality": "Madrid", "addressCountry": "ES"}}, **mas}
    return f'<html><script type="application/ld+json">{json.dumps(datos)}</script></html>'


def test_el_css_que_nombra_recaptcha_no_es_un_captcha():
    assert bloqueo('<style media="all">.g-recaptcha:focus{outline:0}</style><table></table>') is None
    assert bloqueo('<style>a{}</style><div class="g-recaptcha"></div>') == "la página es un captcha"


def test_michael_page_pagina_su_listado_y_no_guarda_al_consultor():
    ficha = "/job-detail/reponedor/ref/jn-1"
    listado = f'<div class="job-title"><h3><a href="{ficha}">Reponedor</a></h3></div>'
    pagina = _posting() + "<dl><dt>Nombre del consultor</dt><dd>Marta Ruiz</dd></dl>"
    api, fin, _ = _pasada("michael-page", {"www.michaelpage.es/jobs": listado,
                                           f"www.michaelpage.es{ficha}": pagina})
    assert [o.datos["titulo"] for o in api.publicadas] == ["Reponedor"] and fin["completa"]
    texto = api.publicadas[0].texto
    assert "Marta" not in texto and "Michael Page" in texto


def test_adecco_lee_su_sitemap_de_espana_y_deshace_el_html_escapado():
    ficha = "www.adecco.com/es-es/ofertas-trabajo/reponedor-madrid/abc"
    sitemap = _xml(f"<urlset><url><loc>https://{ficha}</loc><lastmod>{HOY}</lastmod></url></urlset>")
    pagina = _posting(f"{TEXTO}&#60;br&#62;Turno de tarde&#46;")
    api, fin, _ = _pasada("adecco", {"www.adecco.com/sitemap-jobs-spain-es.xml": sitemap, ficha: pagina})
    texto = api.publicadas[0].texto
    assert "Turno de tarde." in texto and "<br>" not in texto and "Adecco" in texto and fin["completa"]


@pytest.mark.parametrize(("nombre", "host", "empresa"), [
    ("telefonica", "jobs.telefonica.com", "Telefónica"), ("caixabank", "caixabankcareers.com", "CaixaBank")])
def test_successfactors_nuevos(nombre, host, empresa):
    listado = ('<style>.g-recaptcha{}</style><table><tr class="data-row"><td><a href="/job/Uno/1/">Gestor</a>'
               '</td><td><span class="jobLocation">BARCELONA, ES</span></td></tr></table>')
    ficha = ('<meta itemprop="datePosted" content="%s"><h1 itemprop="title">Gestor</h1>'
             '<span class="jobdescription"><p>%s</p></span>') % (HOY.isoformat(), TEXTO)
    api, fin, _ = _pasada(nombre, {f"{host}/search/": [httpx.Response(200, text=listado, headers={
        "Content-Type": "text/html"})], f"{host}/job/Uno/1/": ficha})
    assert empresa in api.publicadas[0].texto and fin["completa"]


def test_andalucia_solo_las_convocatorias_en_curso_marcadas_como_empleo_publico():
    def oferta(i, estado):
        return {"id": i, "job_name": f"Puesto {i}", "announcement_status": estado, "publish_date": str(HOY),
                "deadline_application": str(HOY + timedelta(days=10)), "functions": f"<p>{TEXTO}</p>",
                "job_agreement": "Indefinido", "job_other_requirements": "Carné B",
                "job_location": [{"locality": "Camas", "field_lugar_provincia": [{"provinces": "Sevilla"}]}],
                "organization": None}
    ruta = "datos.juntadeandalucia.es/api/v0/job-offering-public-sector/all"
    api, fin, _ = _pasada("andalucia-empleo-publico",
                          {ruta: [httpx.Response(200, json=[oferta("1", "En curso"),
                                                            oferta("2", "Concluido")])]})
    assert [o.url for o in api.publicadas] == [f"{JUNTA}/ofertas-empleo/detalle/1.html"] and fin["completa"]
    assert "Camas, Sevilla" in api.publicadas[0].texto and "Carné B" in api.publicadas[0].texto
    assert SEMILLA["andalucia-empleo-publico"].empleo_publico


def _sumario(*titulos):
    items = [{"identificador": f"BOE-A-{i}", "titulo": t, "url_html": f"https://www.boe.es/diario_boe/{i}",
              "url_xml": f"https://www.boe.es/diario_boe/xml.php?id=BOE-A-{i}"} for i, t in
             enumerate(titulos)]
    return {"data": {"sumario": {"diario": [{"seccion": [
        {"codigo": "2A", "departamento": [{"nombre": "X", "item": items[0]}]},
        {"codigo": "2B", "departamento": [{"nombre": "ADMINISTRACIÓN LOCAL",
                                           "epigrafe": [{"nombre": "Personal", "item": items}]}]}]}]}}}


def test_boe_se_queda_con_las_convocatorias_de_plazas_y_lee_su_texto():
    sumario = _sumario(
        "Resolución del Ayuntamiento de Berga, referente a la convocatoria para proveer una plaza.",
        "Resolución por la que se publica la relación de aprobados del proceso selectivo.",
        "Resolución por la que se convoca la provisión de puesto por libre designación.",
        "Resolución por la que se corrigen errores en la que se convoca proceso selectivo.")
    xml = f"<documento><texto><p>{TEXTO}</p></texto></documento>"
    rutas = {f"www.boe.es/datosabiertos/api/boe/sumario/{HOY:%Y%m%d}": sumario,
             "www.boe.es/diario_boe/xml.php": _xml(xml)}
    api, fin, web = _pasada("boe", rutas)
    assert len(api.publicadas) == 1 and fin["completa"]
    oferta = api.publicadas[0]
    assert TEXTO in oferta.texto and "Ayuntamiento de Berga" in oferta.datos["titulo"]
    assert oferta.url == "https://www.boe.es/diario_boe/0" and SEMILLA["boe"].empleo_publico
    sumarios = [r for r in web.peticiones if "sumario" in r.url.path]
    assert len(sumarios) == 30 and sumarios[0].headers["Accept"] == "application/json"
