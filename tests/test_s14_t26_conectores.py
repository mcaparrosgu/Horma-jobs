# ruff: noqa: E501
"""Spec 014 · T26 a T29 (RF-14.23): un conector por plataforma, con webs inventadas con la forma de cada
una."""
import json
from datetime import UTC, datetime

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.ingesta.conectores import tablones
from horma.tools.semilla import fuentes_semilla

HOY = datetime.now(UTC).date().isoformat()
SEMILLA = {f.nombre: f for f in fuentes_semilla()}
TEXTO = "Atención al público en tienda."


def _fuente(nombre):
    return SEMILLA[nombre].model_copy(update={"activa": True}).model_dump()


def _pasada(nombre, rutas, api=None, limite=None):
    api, web = api or ApiFalsa(), Web(rutas)
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": limite}, "fuente": _fuente(nombre)}, web.http())
    return api, api.cierres[-1], web


def _xml(texto):
    return httpx.Response(200, text=texto, headers={"Content-Type": "application/xml"})


def _titulos(api):
    return [o.datos["titulo"] for o in api.publicadas]


# --- T26: ATS ------------------------------------------------------------------------------------
def test_workable_lee_su_fichero_global_y_deja_lo_de_fuera_sin_montarlo():
    def job(i, pais, ciudad):
        return (f"<job><title><![CDATA[Puesto {i}]]></title><referencenumber>R{i}</referencenumber>"
                f"<url>https://apply.workable.com/j/{i}</url><company>Acme</company><city>{ciudad}</city>"
                f"<country>{pais}</country><date>{HOY}</date><description>{TEXTO}</description></job>")
    xml = f"<source>{job(1, 'ES', 'Madrid')}{job(2, 'US', 'Austin')}</source>"
    api, fin, _ = _pasada("workable", {"www.workable.com/boards/workable.xml": _xml(xml)})
    assert _titulos(api) == ["Puesto 1"] and fin["completa"] and fin["vistos"] == ["R1"]
    assert fin["embudo"]["descubiertas"] == 2 and fin["embudo"]["descartadas"] == {"fuera_espana": 1}
    assert fin["tablones"] is None


def _rss(*puestos):
    items = "".join(
        f"<item><title>{p}</title><guid>{p}</guid><link>https://x.test/{p}</link><description>{TEXTO}</description>"
        f"<pubDate>{HOY}</pubDate><tt:locations><tt:location><tt:city>Madrid</tt:city><tt:country>Spain</tt:country>"
        "</tt:location></tt:locations></item>" for p in puestos)
    return _xml(f'<rss xmlns:tt="https://teamtailor.test/ns"><channel><title>Acme</title>{items}</channel></rss>')


def _lista(monkeypatch, *hosts):
    monkeypatch.setattr(tablones, "lista_de", lambda plataforma: list(hosts))


def test_un_no_en_un_tablon_salta_solo_ese_y_no_se_vuelve_a_pedir(monkeypatch):
    _lista(monkeypatch, "veta.test", "prohibe.test", "roto.test", "bien.test")
    rutas = {"veta.test/robots.txt": "User-agent: ClaudeBot\nDisallow: /",
             "prohibe.test/jobs.rss": httpx.Response(403),
             "roto.test/jobs.rss": httpx.Response(500), "bien.test/jobs.rss": _rss("Cajera")}
    api, fin, web = _pasada("teamtailor", rutas)
    assert _titulos(api) == ["Cajera"] and fin["motivo"] is None and not api.paradas and fin["completa"]
    assert fin["tablones"] == {"leidos": ["bien.test"], "saltados": ["veta.test", "prohibe.test"]}
    assert fin["vistos"] == ["bien.test/Cajera"] and set(api.estado["saltados"]) == {"veta.test",
        "prohibe.test"}
    _, fin, web = _pasada("teamtailor", rutas, api)
    assert not [r for r in web.peticiones if r.url.host in ("veta.test", "prohibe.test")]
    assert fin["tablones"]["saltados"] == []


def test_una_lista_cortada_retoma_donde_quedo_y_solo_la_ultima_pasada_es_completa(monkeypatch):
    _lista(monkeypatch, "a.test", "b.test")
    rutas = {"a.test/jobs.rss": _rss("Uno"), "b.test/jobs.rss": _rss("Dos")}
    api, fin, _ = _pasada("teamtailor", rutas, limite=1)
    assert not fin["completa"] and fin["tablones"]["leidos"] == ["a.test"] and api.estado["tablon"] == 1
    _, fin, web = _pasada("teamtailor", rutas, api, limite=1)
    assert fin["completa"] and fin["tablones"]["leidos"] == ["b.test"] and fin["embudo"]["descubiertas"] == 2
    assert api.estado["tablon"] == 0 and web.pedidas() == ["/jobs.rss"]


def test_personio_lee_su_xml(monkeypatch):
    _lista(monkeypatch, "acme.jobs.personio.test")
    xml = ("<workzag-jobs><position><id>7</id><name>Mozo</name><office>Madrid</office>"
           f"<createdAt>{HOY}</createdAt>"
           f"<jobDescriptions><jobDescription><value>{TEXTO}</value></jobDescription></jobDescriptions>"
           "</position></workzag-jobs>")
    api, fin, _ = _pasada("personio", {"acme.jobs.personio.test/xml": _xml(xml)})
    assert _titulos(api) == ["Mozo"] and api.publicadas[0].url == "https://acme.jobs.personio.test/job/7"
    assert fin["completa"]


def test_personio_pide_sin_idioma_la_descripcion_que_no_llega_en_espanol(monkeypatch):
    """Personio solo da la descripción en el idioma en que se escribió el anuncio."""
    _lista(monkeypatch, "acme.jobs.personio.test")

    def posicion(i, nombre, texto):
        return (f"<position><id>{i}</id><name>{nombre}</name><office>Madrid</office><createdAt>{HOY}</createdAt>"
                f"<jobDescriptions><jobDescription><value>{texto}</value></jobDescription></jobDescriptions>"
                "</position>")

    def xml(request):
        en_espanol = request.url.params.get("language") == "es"
        return _xml("<workzag-jobs>" + posicion(7, "Mozo", TEXTO if en_espanol else "")
                    + posicion(8, "Picker", "" if en_espanol else "Order picking.") + "</workzag-jobs>")

    api, fin, web = _pasada("personio", {"acme.jobs.personio.test/xml": xml})

    assert _titulos(api) == ["Mozo", "Picker"] and fin["completa"]
    assert api.publicadas[1].texto.count("Order picking.") == 1
    assert len(web.pedidas()) == 2


def test_greenhouse_ya_lee_con_el_conector_de_api():
    nombre = next(n for n in SEMILLA if n.startswith("gh-"))
    f = SEMILLA[nombre]
    partes = httpx.URL(f.url)
    datos = {"jobs": [{"id": 1, "title": "Soporte", "location": {"name": "Madrid, Spain"}, "updated_at": HOY,
                       "absolute_url": "https://boards.greenhouse.io/x/jobs/1", "content": TEXTO}]}
    api, fin, _ = _pasada(nombre, {partes.host + partes.path: datos})
    assert _titulos(api) == ["Soporte"] and fin["completa"]


# --- T27: datos abiertos -------------------------------------------------------------------------
def test_feina_activa():
    xml = (f"<source><ad><id>FA1</id><title>Dependent</title><url>https://feina.test/1</url><city>BARCELONA</city>"
           f"<company>Acme</company><date>{HOY}</date><content>{TEXTO}</content></ad></source>")
    api, fin, _ = _pasada("feina-activa", {"feinaactiva.gencat.cat/api/offers/offers-xml": _xml(xml)})
    assert _titulos(api) == ["Dependent"] and fin["completa"]


def test_lanbide_lee_su_jsonp_aunque_su_robots_vete_por_ser_dato_abierto():
    datos = [{"codigo": "1", "desEmpleo": "Soldador", "url": "https://web.lanbide.test/1",
              "municipio": "BILBAO",
              "pais": "ESPAÑA", "fecPub": datetime.now(UTC).strftime("%d/%m/%Y"), "desPuesto": "Soldadura."}]
    cuerpo = httpx.Response(200, content=f"datos({json.dumps(datos)});".encode("latin-1"))
    api, fin, _ = _pasada("lanbide", {"apps.lanbide.euskadi.net/robots.txt": "User-agent: *\nDisallow: /",
                                      "apps.lanbide.euskadi.net/apps/OF_OFERTAS_ODE_JSON": cuerpo})
    assert _titulos(api) == ["Soldador"] and fin["completa"]


def test_ecyl_entra_sin_contactos():
    datos = [{"identificador": "1", "titulo": "Peón", "localidad_asset": "Burgos", "fecha_publicacion": HOY,
              "enlace_al_contenido": "https://jcyl.test/1",
              "descripcion": "<p>Obra. Contactar con Marta Ruiz, marta@acme.es, 612 345 678.</p>"}]
    ruta = "analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/ofertas-de-empleo/exports/json"
    api, _, _ = _pasada("ecyl", {ruta: httpx.Response(200, json=datos)})
    texto = api.publicadas[0].texto
    assert "Obra." in texto and "marta@" not in texto and "612" not in texto and "Marta" not in texto


# --- T28 y T29: webs -----------------------------------------------------------------------------
def _posting(titulo="Reponedor", pais="ES", ciudad="Madrid", **mas):
    datos = {"@type": "JobPosting", "title": titulo, "description": f"<p>{TEXTO}</p>", "datePosted": HOY,
             "hiringOrganization": {"name": "Acme"},
             "jobLocation": {"address": {"addressLocality": ciudad, "addressCountry": pais}}, **mas}
    return f'<html><script type="application/ld+json">{json.dumps(datos)}</script></html>'


def test_sitemap_pide_solo_las_fichas_nuevas_o_cambiadas_y_no_repite_las_descartadas():
    base = "santander.wd3.myworkdayjobs.com"

    def sitemap(marca):
        return _xml(f"<urlset><url><loc>https://{base}/c/job/madrid/A_1</loc><lastmod>{marca}</lastmod></url>"
                    f"<url><loc>https://{base}/c/job/london/B_2</loc></url>"
                    f"<url><loc>https://{base}/c/otra</loc></url></urlset>")
    rutas = {f"{base}/SantanderCareers/siteMap.xml": sitemap("1"), f"{base}/c/job/madrid/A_1": _posting(),
             f"{base}/c/job/london/B_2": _posting(pais="United Kingdom", ciudad="London")}
    api, fin, _ = _pasada("workday-santander", rutas)
    assert _titulos(api) == ["Reponedor"] and fin["completa"] and fin["embudo"]["descubiertas"] == 2
    _, fin, web = _pasada("workday-santander", rutas, api)
    assert web.pedidas() == ["/SantanderCareers/siteMap.xml"] and len(fin["vistos"]) == 2
    rutas[f"{base}/SantanderCareers/siteMap.xml"] = sitemap("2")
    _, _, web = _pasada("workday-santander", rutas, api)
    assert web.pedidas()[1:] == ["/c/job/madrid/A_1"]


def test_una_ficha_que_falta_por_el_limite_deja_la_pasada_incompleta():
    base = "empleo.lidl.es"
    sitemap = _xml("".join(f"<url><loc>https://{base}/job/{i}</loc></url>" for i in (1, 2)))
    rutas = {f"{base}/sitemap-jobs.xml": sitemap, f"{base}/job/1": _posting("Uno"),
             f"{base}/job/2": _posting("Dos")}
    _, fin, _ = _pasada("lidl", rutas, limite=1)
    assert not fin["completa"] and len(fin["vistos"]) == 2


def test_mcdonalds():
    ficha = "careers.talentclue.com/es/node/1/2/modal"
    rutas = {"careers.talentclue.com/es/company/3277d5dd7c62b36c4e13b1f9b8a7f3e4/jsoffers/modal":
             f'<a href="https://{ficha}">x</a>', ficha: _posting("Equipo")}
    api, fin, _ = _pasada("mcdonalds", rutas)
    assert _titulos(api) == ["Equipo"] and fin["completa"]


def test_mcdonalds_no_repite_cada_pasada_las_fichas_sin_datos_hasta_pasados_7_dias():
    """8-dic (T50): sus fichas llegaron sin JSON-LD y cada pasada volvía a pedir las mismas."""
    ok, vacia = "careers.talentclue.com/es/node/1/2/modal", "careers.talentclue.com/es/node/3/2/modal"
    rutas = {"careers.talentclue.com/es/company/3277d5dd7c62b36c4e13b1f9b8a7f3e4/jsoffers/modal":
             f'<a href="https://{ok}">x</a><a href="https://{vacia}">y</a>', ok: _posting("Equipo"),
             vacia: "<html><script type='application/ld+json'></script></html>"}
    api, fin, web = _pasada("mcdonalds", rutas)
    assert fin["completa"] and web.pedidas().count("/es/node/3/2/modal") == 1
    clave = "es/node/3/2/modal"
    assert api.estado["no_leidas"].keys() == {clave}
    web.peticiones.clear()
    _, fin, web = _pasada("mcdonalds", rutas, api=api)
    assert "/es/node/3/2/modal" not in web.pedidas() and fin["completa"]
    api.estado["no_leidas"][clave] = "2000-01-01"  # hace más de 7 días: se reintenta
    _, _, web = _pasada("mcdonalds", rutas, api=api)
    assert "/es/node/3/2/modal" in web.pedidas()


FICHA_MCD_SIN_JSONLD = (
    "<html><script type='application/ld+json'></script><h1>Forma parte de McDonald's Collblanc</h1>"
    '<ul class="job-summary__list">'
    '<li class="job-summary__row"><span class="job-summary__text"><strong>Posición:</strong> Personal de Equipo</span></li>'
    '<li class="job-summary__row"><span class="job-summary__text"><strong>Ubicación:</strong> l&#039;Hospitalet de Llobregat (España)</span></li>'
    '</ul><div class="job-description"><div class="intro description-block"><h2 class="job-description__title">McDonald&#039;s Collblanc</h2>'
    '<div class="job-description__content"></div></div>'
    '<div class="description description-block"><h2 class="job-description__title">Descripción de la oferta</h2>'
    '<div class="job-description__content"><p>Vive la experiencia de trabajar en McDonald&#039;s con un equipo joven.</p></div></div>'
    '<div class="description-block"><h2 class="job-description__title">Requisitos</h2>'
    '<div class="job-description__content"><ul><li>Tener al menos 18 años.</li></ul></div></div></div></html>')


def test_mcdonalds_lee_la_ficha_aunque_su_json_ld_llegue_vacio():
    """8-dic (T50): la web dejó vacío el JSON-LD y las 100 fichas salían «no leídas»: los datos están en el HTML."""
    ficha = "careers.talentclue.com/es/node/1/2/modal"
    rutas = {"careers.talentclue.com/es/company/3277d5dd7c62b36c4e13b1f9b8a7f3e4/jsoffers/modal":
             f'<a href="https://{ficha}">x</a>', ficha: FICHA_MCD_SIN_JSONLD}
    api, fin, _ = _pasada("mcdonalds", rutas)
    assert _titulos(api) == ["Personal de Equipo"] and fin["completa"]
    texto = api.publicadas[0].texto
    assert "Hospitalet" in texto and "18 años" in texto and "equipo joven" in texto
    assert not api.estado.get("no_leidas")


def test_una_pasada_donde_ninguna_ficha_da_datos_no_es_completa_ni_deja_las_fichas_en_no_leidas():
    """8-dic (T50): si la web cambia de formato, 100 fichas «no leídas» no son una pasada completa (ni para T50 ni
    para el vigía), y arreglado el conector no hay que esperar 7 días a reintentarlas."""
    listado = "careers.talentclue.com/es/company/3277d5dd7c62b36c4e13b1f9b8a7f3e4/jsoffers/modal"
    fichas = [f"careers.talentclue.com/es/node/{i}/2/modal" for i in (1, 2, 3)]
    rutas = {listado: "".join(f'<a href="https://{f}">x</a>' for f in fichas),
             **{f: "<html><p>nada</p></html>" for f in fichas}}
    api, fin, _ = _pasada("mcdonalds", rutas)
    assert not fin["completa"] and "ninguna ficha" in fin["motivo"].lower()
    assert not api.estado.get("no_leidas")


@pytest.mark.parametrize("nombre", ["iman", "grupo-crit"])
def test_bizneo(nombre):
    base = httpx.URL(SEMILLA[nombre].url).host
    listado = (f'<a class="job-card" href="https://{base}/jobs/carretillero"><span '
               f'class="title">Carretillero</span>'
               '<div class="details"><span>Getafe</span></div></a>')
    ficha = (f'<h1>Carretillero</h1><div class="general-content"><p>{TEXTO}</p></div>')
    api, fin, _ = _pasada(nombre, {f"{base}/jobs": listado, f"{base}/jobs/carretillero": ficha})
    assert _titulos(api) == ["Carretillero"] and fin["completa"] and "Getafe" in api.publicadas[0].texto


def test_eurofirms():
    base = "jobs.eurofirms.com/es/es/buscador-Ofertas-Empleo"
    listado = ('<a href="/es/es/oferta/9"><article '
               'data-offerid="9"><h3>Operario</h3><h4>Sevilla</h4></article></a>')
    ficha = ('<section class="psf-offer-detail-section"><h2>Descripción</h2><p>Línea de '
             'montaje.</p></section>'
             '<section class="psf-offer-detail-section"><h2>Otra</h2><p>Ruido</p></section>')
    api, fin, _ = _pasada("eurofirms", {base: listado, "jobs.eurofirms.com/es/es/oferta/9": ficha})
    assert api.publicadas[0].id_externo == "9" and fin["completa"]
    assert "Línea de montaje." in api.publicadas[0].texto and "Ruido" not in api.publicadas[0].texto


def test_successfactors_solo_pide_las_fichas_de_espana():
    def fila(i, lugar):
        return (f'<tr class="data-row"><td><a href="/job/{i}">Chef</a></td>'
                f'<td><span class="jobLocation">{lugar}</span></td></tr>')
    ficha = (f'<h1>Chef</h1><meta itemprop="datePosted" content="{HOY}"><meta itemprop="streetAddress" '
             f'content="Palma, ES"><div class="jobdescription">{TEXTO}</div>')
    listado = f"<table>{fila(1, 'Palma, ES')}{fila(2, 'Cancun, MX')}</table>"
    api, fin, web = _pasada("melia", {"careers.melia.com/search/": listado, "careers.melia.com/job/1": ficha})
    assert _titulos(api) == ["Chef"] and "/job/2" not in web.pedidas() and fin["completa"]
    assert fin["embudo"]["descartadas"]["fuera_espana"] == 1


def test_ananda_solo_guarda_el_extracto_y_el_enlace():
    ficha = "oficina-virtual.ananda.es/oferta/5"
    larga = _posting("Cuidadora").replace(TEXTO, "palabra " * 500)
    api, _, _ = _pasada("ananda", {"www.ananda.es/ofertas-de-empleo/": f'<a href="https://{ficha}">x</a>',
                                   ficha: larga})
    o = api.publicadas[0]
    assert o.url == f"https://{ficha}" and len(o.texto) < 900


def test_las_fuentes_nuevas_entran_inactivas_con_su_conector_y_sus_pausas():
    assert not any(f.activa for f in SEMILLA.values())
    assert SEMILLA["eurofirms"].pausa_s == 3 and SEMILLA["mcdonalds"].pausa_s == 10
    assert SEMILLA["lanbide"].licencia_abierta and SEMILLA["ecyl"].licencia_abierta
    assert SEMILLA["ananda"].extracto
    lista = tablones.lista_de("teamtailor")
    assert len(lista) > 1000 and "sacyr.teamtailor.com" in lista
    assert len([f for f in SEMILLA if f.startswith("workday-")]) == 10


def test_una_ficha_cambiada_que_responde_410_se_retira_enseguida():
    base = "empleo.lidl.es"

    def sitemap(marca):
        return _xml(f"<urlset><url><loc>https://{base}/job/1</loc><lastmod>{marca}</lastmod></url></urlset>")
    rutas = {f"{base}/sitemap-jobs.xml": sitemap("1"), f"{base}/job/1": _posting()}
    api, _, _ = _pasada("lidl", rutas)
    rutas.update({f"{base}/sitemap-jobs.xml": sitemap("2"), f"{base}/job/1": httpx.Response(410)})
    _, fin, _ = _pasada("lidl", rutas, api)
    assert fin["retiradas"] == ["job/1"] and fin["vistos"] == []
