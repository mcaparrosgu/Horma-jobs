"""Spec 014 · lector de feeds (D-203): el feed que da un anunciante con su «sí». Ficheros inventados con la
forma de los de Infoempleo, Stratos y Hacesfalta."""
import json
import logging
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.tools.semilla import fuentes_semilla

AHORA = datetime.now(UTC)
SEMILLA = {f.nombre: f for f in fuentes_semilla()}
VETO = "User-agent: *\nDisallow: /\n"
RUTA_PRIVADA = "/privado/abc123/feed.xml"
INFOEMPLEO = {
    "nombre": "infoempleo", "web": "https://www.infoempleo.test",
    "url": "https://cdn.test" + RUTA_PRIVADA, "conector": "feed_xml", "via": "feed", "activa": True,
    "parametros": {"etiqueta": "job"},
    "mapeo": {"id": "id", "titulo": "title", "empresa": "Company", "ubicacion": "Locality,Province",
              "fecha": "pubdate", "caduca": "expirydate", "url": "link",
              "descripcion": "description,offered"},
}


def _xml(texto):
    return httpx.Response(200, text=texto, headers={"Content-Type": "application/xml"})


def _job(i, provincia="Navarra", **mas):
    d = {"id": i, "title": f"Puesto {i}", "description": "Montaje de piezas. Escribe a rrhh@empresa.test",
         "offered": "Contrato fijo.", "salary": "0.00", "link": f"https://www.infoempleo.test/o/{i}",
         "Company": "Empresa Inventada", "Province": provincia, "Locality": "",
         "pubdate": format_datetime(AHORA - timedelta(days=90)),
         "expirydate": format_datetime(AHORA + timedelta(days=30)), **mas}
    return "<job>" + "".join(f"<{k}><![CDATA[{v}]]></{k}>" for k, v in d.items()) + "</job>"


def _pasada(fuente, rutas):
    api, web = ApiFalsa(), Web(rutas)
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": None}, "fuente": fuente}, web.http())
    return api, api.cierres[-1], web


def _semilla(nombre):
    return SEMILLA[nombre].model_copy(update={"activa": True}).model_dump()


def test_el_feed_dado_se_lee_aunque_su_robots_lo_vete_todo():
    feed = f"<rss><channel>{_job(1)}{_job(2, 'Otros países')}</channel></rss>"
    api, fin, web = _pasada(INFOEMPLEO, {"cdn.test/robots.txt": VETO, "cdn.test" + RUTA_PRIVADA: _xml(feed)})
    assert [o.id_externo for o in api.publicadas] == ["1"] and fin["completa"] and not api.paradas
    texto = api.publicadas[0].texto
    assert "Montaje de piezas" in texto and "Contrato fijo." in texto and "Navarra" in texto
    assert "rrhh@" not in texto and "0.00" not in texto
    assert api.publicadas[0].caduca > AHORA and fin["vistos"] == ["1", "2"]
    assert web.pedidas() == [RUTA_PRIVADA]


def test_la_ruta_del_feed_no_sale_en_el_registro_ni_en_el_error(caplog):
    caplog.set_level(logging.INFO)
    caplog.set_level(logging.WARNING, logger="httpx")  # en el ingestor ya va así
    _pasada(INFOEMPLEO, {"cdn.test" + RUTA_PRIVADA: _xml("<rss><channel/></rss>")})
    for respuesta in (httpx.Response(404), httpx.Response(403), httpx.Response(200, text="no es xml")):
        api, fin, _ = _pasada(INFOEMPLEO, {"cdn.test" + RUTA_PRIVADA: respuesta})
        assert fin["motivo"] and "abc123" not in fin["motivo"]

    def cae(_):
        raise httpx.ConnectError("no responde https://cdn.test" + RUTA_PRIVADA)
    _, fin, _ = _pasada(INFOEMPLEO, {"cdn.test" + RUTA_PRIVADA: cae})
    assert fin["motivo"] and "abc123" not in fin["motivo"]
    assert "abc123" not in caplog.text and "cdn.test" in caplog.text


def test_stratos_usa_el_id_del_atributo_y_deja_fuera_correo_e_inscripcion():
    fecha = (AHORA - timedelta(days=3)).strftime("%d.%m.%Y")
    feed = (f'<jobs><job id="52"><link>https://stratos-ad.com/trabajo?job=52</link><name>Técnica IT</name>'
            "<region>Madrid, España</region><description>Soporte a usuarias.&lt;br /&gt;Turno fijo."
            "</description><company>Estudio Inventado</company><email>seleccion@estudio.test</email>"
            f"<apply>https://otra.test/login</apply><pubDate>{fecha}</pubDate></job></jobs>")
    api, fin, _ = _pasada(_semilla("stratos"), {"stratos-ad.com/jooble": _xml(feed)})
    (o,) = api.publicadas
    assert o.id_externo == "52" and fin["completa"]
    assert "Turno fijo." in o.texto and "Estudio Inventado" in o.texto
    assert "seleccion@" not in o.texto and "otra.test" not in o.texto
    assert o.datos["fecha"] == (AHORA - timedelta(days=3)).date().isoformat()


def test_hacesfalta_lee_su_rss_y_la_ficha_aunque_lleve_ventana_de_acceso():
    base = "www.hacesfalta.org/oportunidades/remuneradas"
    feed = ("<rss><channel><title>H</title><item><title>Gobernanta</title><description>Gobernanta (Murcia)"
            "</description><author>ONG Inventada</author>"
            f"<link>https://{base}/detalle/?IdOportunidad=7</link><id>7</id></item></channel></rss>")
    datos = {"@type": "JobPosting", "title": "Gobernanta", "datePosted": AHORA.date().isoformat(),
             "validThrough": (AHORA + timedelta(days=6)).strftime("%Y-%m-%dT00:00:00.0000000"),
             "description": "<p>Cuidado del hogar de menores.</p>",
             "hiringOrganization": {"name": "ONG Inventada"},
             "jobLocation": [{"address": {"addressLocality": "Murcia", "addressCountry": "España"}}]}
    ficha = (f'<script type="application/ld+json">{json.dumps(datos)}</script>'
             '<div class="modal"><input type="password"></div>')
    api, fin, web = _pasada(_semilla("hacesfalta"), {f"{base}/buscador/rss.aspx": _xml(feed),
                                                     f"{base}/detalle/": ficha})
    (o,) = api.publicadas
    assert o.id_externo == "7" and fin["completa"] and not api.paradas
    assert "Cuidado del hogar" in o.texto and "ONG Inventada" in o.texto and "Murcia" in o.texto


def test_una_pagina_que_solo_pide_acceso_sigue_parando_la_fuente():
    base = "www.hacesfalta.org/oportunidades/remuneradas"
    feed = (f"<rss><channel><item><link>https://{base}/detalle/?IdOportunidad=7</link><id>7</id></item>"
            "</channel></rss>")
    api, fin, _ = _pasada(_semilla("hacesfalta"), {f"{base}/buscador/rss.aspx": _xml(feed),
                                                   f"{base}/detalle/": '<input type="password">'})
    assert not api.publicadas and api.paradas and "sesión" in fin["motivo"]


# Colejobs (D-203, D-234): como la de Infoempleo, solo vive en la base.
# Forma de su feed (Trovit), con datos inventados.
COLEJOBS = {
    "nombre": "colejobs", "web": "https://www.colejobs.test",
    "url": "https://www.colejobs.test" + RUTA_PRIVADA,
    "conector": "feed_xml", "via": "feed", "activa": True, "origen": "portal",
    "atribucion": "Fuente: Colejobs", "parametros": {"etiqueta": "ad"},
    "mapeo": {"id": "id", "titulo": "title", "empresa": "company", "ubicacion": "city",
              "fecha": "date", "url": "url", "descripcion": "content,requirements"},
}


def _ad(i, ciudad):
    d = {"id": i, "url": f"https://www.colejobs.test/o/{i}", "title": "Docente de Primaria",
         "content": "Tutoría de 3.º. Envía tu CV a seleccion@colegio.test", "city": ciudad,
         "salary": "Según convenio", "working_hours": "Completa", "company": "Colegio Inventado",
         "experience": "", "requirements": "Grado en Primaria.", "date": AHORA.strftime("%d-%m-%Y")}
    return "<ad>" + "".join(f"<{k}><![CDATA[{v}]]></{k}>" for k, v in d.items()) + "</ad>"


def test_colejobs_se_lee_con_el_lector_que_ya_hay():
    feed = f"<trovit>{_ad('c1', 'Madrid')}{_ad('c2', 'EEUU')}</trovit>"
    api, fin, web = _pasada(COLEJOBS, {"www.colejobs.test/robots.txt": VETO,
                                       "www.colejobs.test" + RUTA_PRIVADA: _xml(feed)})
    (o,) = api.publicadas  # la de fuera de España no entra
    assert o.id_externo == "c1" and fin["completa"] and not api.paradas
    assert "Tutoría" in o.texto and "Grado en Primaria." in o.texto and "Colegio Inventado" in o.texto
    assert "seleccion@" not in o.texto and o.datos["fecha"] == AHORA.date().isoformat()
    assert web.pedidas() == [RUTA_PRIVADA]


def test_las_dos_fuentes_publicas_van_sembradas_inactivas_y_con_atribucion():
    for nombre in ("stratos", "hacesfalta"):
        f = SEMILLA[nombre]
        assert f.via == "feed" and not f.activa and f.atribucion and not f.licencia_abierta
    assert "infoempleo" not in SEMILLA  # su URL solo vive en la base
