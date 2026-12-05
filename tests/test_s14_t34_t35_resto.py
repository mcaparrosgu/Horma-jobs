"""Spec 014 · resto de T34 y T35 (RF-14.23): sanidad, Lever, Ashby, Manfred y BOA, con webs inventadas."""
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.ingesta.conectores import tablones
from horma.tools.semilla import fuentes_semilla

HOY = datetime.now(UTC).date()
SEMILLA = {f.nombre: f for f in fuentes_semilla()}
TEXTO = "Atención al paciente en planta."
NUEVAS = ("grifols", "hospiten", "cofares", "lever", "ashby", "manfred", "boa-empleo-publico")


def _pasada(nombre, rutas):
    api, web = ApiFalsa(), Web(rutas)
    fuente = SEMILLA[nombre].model_copy(update={"activa": True}).model_dump()
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": None}, "fuente": fuente}, web.http())
    return api, api.cierres[-1], web


def _titulos(api):
    return [o.datos["titulo"] for o in api.publicadas]


def test_las_fuentes_nuevas_entran_inactivas():
    assert all(not SEMILLA[n].activa for n in NUEVAS)
    assert SEMILLA["boa-empleo-publico"].empleo_publico and SEMILLA["boa-empleo-publico"].extracto
    assert SEMILLA["boa-empleo-publico"].licencia_abierta


def test_andalucia_y_el_boe_son_dato_abierto_con_licencia():
    """D-226: CC BY 4.0 (catálogo de la Junta) y la licencia tipo del BOE, que pide esa cita literal."""
    assert SEMILLA["andalucia-empleo-publico"].licencia_abierta and SEMILLA["boe"].licencia_abierta
    assert SEMILLA["boe"].atribucion == "Fuente de los datos: Agencia Estatal Boletín Oficial del Estado"


def test_amavir_y_la_clinica_universidad_de_navarra_van_en_la_lista_de_teamtailor():
    assert {"empleo.amavir.es", "jobs.cun.es"} <= set(tablones.lista_de("teamtailor"))


# --- SuccessFactors sin lugar en el listado ------------------------------------------------------
def _ficha_sf(*metas):
    marcas = "".join(f'<meta itemprop="{k}" content="{v}">' for k, v in metas)
    return (f'<meta itemprop="datePosted" content="{HOY}"><h1 itemprop="title">Puesto</h1>{marcas}'
            f'<span class="jobdescription"><p>{TEXTO}</p></span>')


def _listado_sf(*puestos):
    filas = "".join(f'<li class="job-tile"><a href="/job/{p}/1/">{p}</a></li>' for p in puestos)
    return f"<ul>{filas}</ul>"


def test_hospiten_toma_el_pais_de_la_ficha_cuando_el_listado_no_dice_el_lugar():
    host = "jobs.hospiten.com"
    api, fin, _ = _pasada("hospiten", {
        f"{host}/search/": _listado_sf("Arona", "Cancun"),
        f"{host}/job/Arona/1/": _ficha_sf(("addressLocality", "Arona"), ("addressCountry", "ES")),
        f"{host}/job/Cancun/1/": _ficha_sf(("addressLocality", "Cancún"), ("addressCountry", "MX"))})
    assert len(api.publicadas) == 1 and "Arona" in api.publicadas[0].texto and fin["completa"]
    assert fin["embudo"]["descartadas"] == {"fuera_espana": 1}


def test_cofares_es_de_espana_y_su_lugar_sale_de_la_direccion():
    host = "empleo.cofares.es"
    api, fin, _ = _pasada("cofares", {
        f"{host}/search/": _listado_sf("Tecnico"),
        f"{host}/job/Tecnico/1/": _ficha_sf(("streetAddress", "UNICEFAR-BASAURI (0406), ES"))})
    assert "BASAURI" in api.publicadas[0].texto and "Cofares" in api.publicadas[0].texto and fin["completa"]


def test_grifols_solo_pide_las_fichas_de_espana():
    def fila(i, sitio):
        return (f'<tr class="data-row"><td><a href="/job/{i}/1/">Puesto {i}</a></td>'
                f'<td><span class="jobLocation">{sitio}</span></td></tr>')
    host = "jobsearch.grifols.com"
    tabla = f"<table>{fila(1, 'Parets del Vallès, ES')}{fila(2, 'AR-Fort Smith, US')}</table>"
    api, _, web = _pasada("grifols", {f"{host}/search/": tabla, f"{host}/job/1/1/": _ficha_sf()})
    assert len(api.publicadas) == 1 and f"{host}/job/2/1/" not in web.pedidas()


# --- Lever y Ashby -------------------------------------------------------------------------------
@pytest.fixture
def lista(monkeypatch):
    def poner(*slugs, empresas=None):
        monkeypatch.setattr(tablones, "lista_de", lambda plataforma: list(slugs))
        monkeypatch.setattr(tablones, "empresas_de", lambda plataforma: empresas or {})
    return poner


def test_lever_lee_cada_tablon_y_deja_lo_de_fuera(lista):
    def puesto(i, pais, ciudad):
        return {"id": f"u{i}", "text": f"Puesto {i}", "country": pais, "workplaceType": "hybrid",
                "categories": {"location": ciudad, "allLocations": [ciudad]},
                "createdAt": int(datetime.now(UTC).timestamp() * 1000), "description": f"<p>{TEXTO}</p>",
                "lists": [{"text": "Requisitos", "content": "<li>Carné B</li>"}],
                "additional": "<p>Turno de tarde</p>", "hostedUrl": f"https://jobs.lever.co/acme/u{i}"}
    lista("acme", "borrada", empresas={"acme": "Acme Salud"})
    api, fin, _ = _pasada("lever", {"api.lever.co/v0/postings/acme": httpx.Response(
        200, json=[puesto(1, "ES", "Madrid"), puesto(2, "CO", "Cali")])})
    assert _titulos(api) == ["Puesto 1"] and fin["completa"] and fin["vistos"] == ["acme/u1"]
    texto = api.publicadas[0].texto
    assert all(x in texto for x in ("Acme Salud", "Madrid", TEXTO, "Requisitos", "Carné B", "Turno de tarde"))
    assert fin["embudo"]["descartadas"] == {"fuera_espana": 1}
    assert fin["tablones"]["leidos"] == ["acme", "borrada"]


def test_lever_no_confunde_una_ciudad_de_otro_pais_con_la_de_espana(lista):
    def puesto(i, *ciudades):
        return {"id": f"u{i}", "text": f"Puesto {i}", "country": "CO", "description": f"<p>{TEXTO}</p>",
                "categories": {"allLocations": list(ciudades)}, "hostedUrl": f"https://jobs.lever.co/acme/u{i}"}
    lista("acme")
    api, fin, _ = _pasada("lever", {"api.lever.co/v0/postings/acme": httpx.Response(
        200, json=[puesto(1, "Barranquilla, CO", "Cartagena, CO"), puesto(2, "Bogota", "Madrid, Spain")])})
    assert _titulos(api) == ["Puesto 2"] and "Bogota" not in api.publicadas[0].texto
    assert fin["embudo"]["descartadas"] == {"fuera_espana": 1}


def test_ashby_solo_las_publicadas_y_admite_el_remoto_en_espana(lista):
    def puesto(i, sitio, pais, **mas):
        return {"id": f"u{i}", "title": f"Puesto {i}", "location": sitio, "secondaryLocations": [],
                "address": {"postalAddress": {"addressCountry": pais}}, 
                "publishedAt": f"{HOY}T08:00:00+00:00",
                "isListed": True, "isRemote": False, "descriptionHtml": f"<p>{TEXTO}</p>",
                "jobUrl": f"https://jobs.ashbyhq.com/acme/u{i}", **mas}
    puestos = [puesto(1, "Madrid", "Spain"), puesto(2, "Austin", "United States"),
               puesto(3, "Madrid", "Spain", isListed=False),
               puesto(4, "Berlin", "Germany",
                      secondaryLocations=[{"location": "Barcelona", "address": {"addressCountry": "Spain"}}])]
    lista("acme")
    api, fin, _ = _pasada("ashby", {"api.ashbyhq.com/posting-api/job-board/acme": {"jobs": puestos}})
    assert _titulos(api) == ["Puesto 1", "Puesto 4"] and fin["completa"]
    assert "Acme" in api.publicadas[0].texto


def test_un_tablon_de_ashby_con_otro_formato_no_retira_nada(lista):
    lista("acme")
    _, fin, _ = _pasada("ashby", {"api.ashbyhq.com/posting-api/job-board/acme": {"otra": 1}})
    assert fin["tablones"] == {"leidos": [], "saltados": []}


# --- Manfred -------------------------------------------------------------------------------------
def _manfred(ciudades, remoto=0, activa=True):
    oferta = {
        "title": "Técnico de datos", "company": "Saltoki", "active": activa, "remote": remoto,
        "locationsSummary": {"trimmedCities": ciudades, "extraCities": []},
        "jsonld": json.dumps({"datePosted": f"{HOY}T08:00:00.000Z"}),
        "heroSectionData": {"jobDescription": "Descripción **corta**."},
        "requirementsSectionData": {"requirementsIntro": "Para situarte.",
                                    "responsabilities": [{"item": "Formar al equipo"}]},
        "howSectionData": {"howIntro": "Trabajo ágil."},
        "whenSectionData": {"whenIntro": "Jornada completa."},
        "skillsSectionData": {"intro": "Imprescindible.", "skills": {"must": [{"skill": "Python"}]}},
        "teamSectionData": {"teamInfo": "Trabajarás con Marta Ruiz."}}
    datos = {"props": {"pageProps": {"offer": oferta}}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(datos)}</script>'


def test_manfred_lee_la_oferta_entera_de_los_datos_de_la_pagina_y_no_el_equipo():
    base = "www.getmanfred.com/ofertas-empleo"
    sitemap = "".join(f"<url><loc>https://{base}/{i}/x</loc><lastmod>{HOY}</lastmod></url>" for i in (1, 2))
    api, fin, _ = _pasada("manfred", {
        "www.getmanfred.com/sitemap-offers.xml": httpx.Response(
            200, text=f"<urlset>{sitemap}</urlset>", headers={"Content-Type": "application/xml"}),
        f"{base}/1/x": _manfred(["Pamplona"]),
        f"{base}/2/x": _manfred(["Madrid"], activa=False)})
    assert _titulos(api) == ["Técnico de datos"] and fin["completa"]
    texto = api.publicadas[0].texto
    for trozo in ("Saltoki", "Pamplona", "Formar al equipo", "Trabajo ágil.", "Jornada completa.", "Python"):
        assert trozo in texto
    assert "Marta" not in texto


# --- BOA -----------------------------------------------------------------------------------------
def test_boa_solo_las_convocatorias_con_su_titulo_y_nunca_el_texto():
    def anuncio(i, titulo):
        enlace = f"https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VEROBJ&MLKOB={i}"
        return (f'{{"DOCN":"{i}","FechaPublicacion":"{HOY:%Y%m%d}","Emisor":"DIPUTACIÓN DE HUESCA",'
                f'"Titulo":"{titulo}","Texto":"Ruta C:\\datos de Marta Ruiz","UrlPdf":"`{enlace}´`otra´"}}')
    anuncios = [
        anuncio(1, "RESOLUCIÓN relativa a la convocatoria para proveer, mediante oposición, dos plazas."),
        anuncio(2, "RESOLUCIÓN por la que se convoca proceso selectivo para el ingreso en la escala."),
        anuncio(3, "CORRECCIÓN de errores de la resolución, relativa a la convocatoria para proveer plazas."),
        anuncio(4, "RESOLUCIÓN por la que se anuncia la Oferta de Empleo Público para 2026."),
        anuncio(5, "RESOLUCIÓN por la que se modifica la que convoca proceso selectivo.")]
    cuerpo = f"[{','.join(anuncios)}]".encode("latin-1", errors="replace")
    api, fin, web = _pasada("boa-empleo-publico", {"www.boa.aragon.es/cgi-bin/EBOA/BRSCGI": httpx.Response(
        200, content=cuerpo, headers={"Content-Type": "application/json"})})
    assert [o.id_externo for o in api.publicadas] == ["1", "2"] and fin["completa"]
    oferta = api.publicadas[0]
    assert oferta.url.endswith("MLKOB=1") and "HUESCA" in oferta.texto and "dos plazas" in oferta.texto
    assert "Marta" not in oferta.texto
    consulta = str(web.peticiones[-1].url)
    desde = f"{HOY - timedelta(days=30):%Y%m%d}"
    assert desde in consulta and f"{HOY:%Y%m%d}" in consulta and "{" not in consulta
