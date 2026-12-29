"""Spec 014, T68 (RF-14.44 a 14.48): el lector de enlaces por capas. Sin red, sin Apify y sin base."""
import json
import logging
import time

import httpx
import pytest

from horma import logs
from horma.tools import leer_enlace as lector

TAREAS = ("Atenderás a las clientas en tienda, repondrás producto, cobrarás en caja y prepararás los pedidos "
          "de la web con el resto del equipo. ")
DESCRIPCION = "Buscamos una persona para la tienda del centro de Sevilla. " + TAREAS * 6
UUID = "f8e6206c-bca6-40c7-ad95-b1826dccc547"


def _oferta_html(cuerpo=DESCRIPCION, titulo="Dependiente de tienda", extra=""):
    return (f"<html><head><title>{titulo}</title></head><body><nav>Inicio Contacto</nav>"
            f"<main><h1>{titulo}</h1><p>{cuerpo}</p></main>{extra}</body></html>")


def _jsonld(descripcion=DESCRIPCION, **otros):
    datos = {"@context": "https://schema.org", "@type": "JobPosting", "title": "Dependiente de tienda",
             "hiringOrganization": {"@type": "Organization", "name": "Modas Inventadas"},
             "jobLocation": {"@type": "Place", "address": {"addressLocality": "Sevilla"}},
             "description": f"<p>{descripcion}</p>", **otros}
    return f'<script type="application/ld+json">{json.dumps(datos, ensure_ascii=False)}</script>'


class Red:
    """Respuestas por «host/ruta»; lo que falte es un 404. Sin `robots.txt` propio, no hay reglas."""

    def __init__(self, rutas):
        self.rutas, self.pedidas = rutas, []

    def __call__(self, req):
        clave = req.headers["host"] + req.url.path
        self.pedidas.append(clave)
        valor = self.rutas.get(clave)
        if valor is None:
            return httpx.Response(404)
        if callable(valor):
            return valor(req)
        if isinstance(valor, (dict, list)):
            return httpx.Response(200, json=valor)
        return httpx.Response(200, text=valor)


def _leer(url, rutas, **kw):
    red = Red(rutas)
    texto, capa = lector.leer_directo(url, transporte=httpx.MockTransport(red),
                                      resolver=lambda _h: ["151.101.1.1"], **kw)
    return texto, capa, red


# --- capa 1: la API pública del ATS -------------------------------------------------------------
def test_greenhouse_se_lee_por_su_api_sin_pedir_la_pagina():
    texto, capa, red = _leer("https://job-boards.greenhouse.io/inventada/jobs/8184931", {
        "boards-api.greenhouse.io/v1/boards/inventada/jobs/8184931": {
            "title": "Dependiente de tienda", "company_name": "Modas Inventadas",
            "location": {"name": "Sevilla"}, "content": f"&lt;p&gt;{DESCRIPCION}&lt;/p&gt;"}})

    assert capa == "api Greenhouse"
    assert texto.startswith("Dependiente de tienda\nEmpresa: Modas Inventadas\nUbicación: Sevilla\n")
    assert "cobrarás en caja" in texto and "<p>" not in texto
    assert not [p for p in red.pedidas if p.startswith("job-boards.greenhouse.io")]


def test_lever_se_lee_por_su_api_aunque_la_pagina_vete_a_la_ia():
    texto, capa, red = _leer(f"https://jobs.lever.co/modas-inventadas/{UUID}/apply", {
        "jobs.lever.co/robots.txt": "User-agent: ClaudeBot\nDisallow: /",
        f"api.lever.co/v0/postings/modas-inventadas/{UUID}": {
            "text": "Dependiente de tienda", "categories": {"location": "Sevilla"},
            "descriptionPlain": DESCRIPCION,
            "lists": [{"text": "Pedimos", "content": "<li>Experiencia en caja</li>"}]}})

    assert capa == "api Lever"
    assert "Empresa: Modas Inventadas" in texto and "- Experiencia en caja" in texto


def test_lever_europeo_usa_su_api_europea():
    _, capa, red = _leer(f"https://jobs.eu.lever.co/inventada/{UUID}", {
        f"api.eu.lever.co/v0/postings/inventada/{UUID}": {"text": "Puesto", "descriptionPlain": DESCRIPCION}})
    assert capa == "api Lever"


def test_ashby_busca_la_oferta_en_su_tablon():
    texto, capa, _ = _leer(f"https://jobs.ashbyhq.com/inventada/{UUID}", {
        "api.ashbyhq.com/robots.txt": lambda _r: httpx.Response(401),  # un 4xx no veta (RT-15)
        "api.ashbyhq.com/posting-api/job-board/inventada": {"jobs": [
            {"id": "otra", "title": "Otra", "descriptionHtml": "no"},
            {"id": UUID, "title": "Dependiente de tienda", "location": "Sevilla",
             "descriptionHtml": f"<p>{DESCRIPCION}</p>"}]}})

    assert capa == "api Ashby" and texto.startswith("Dependiente de tienda\n") and "cobrarás" in texto


def test_workable_busca_la_oferta_por_su_codigo():
    texto, capa, _ = _leer("https://apply.workable.com/inventada/j/815479E4EB", {
        "apply.workable.com/api/v1/widget/accounts/inventada": {"name": "Modas Inventadas", "jobs": [
            {"shortcode": "815479E4EB", "title": "Dependiente de tienda", "city": "Sevilla",
             "country": "Spain", "description": f"<p>{DESCRIPCION}</p>"}]}})

    assert capa == "api Workable" and "Empresa: Modas Inventadas" in texto
    assert "Ubicación: Sevilla, Spain" in texto


def test_personio_prueba_en_espanol_si_sin_idioma_llega_sin_descripcion():
    """Personio solo da la descripción en el idioma en que se escribió el anuncio."""
    def responder(req):
        texto = DESCRIPCION if req.url.params.get("language") == "es" else ""
        return httpx.Response(200, text=(
            "<workzag-jobs><position><id>2884699</id><name>Dependiente</name><jobDescriptions>"
            f"<jobDescription><name>Tareas</name><value>{texto}</value></jobDescription>"
            "</jobDescriptions></position></workzag-jobs>"))

    texto, capa, red = _leer("https://inventada.jobs.personio.com/job/2884699",
                             {"inventada.jobs.personio.com/xml": responder})

    assert capa == "api Personio" and "cobrarás" in texto


def test_personio_pide_su_xml_sin_idioma():
    xml = ("<workzag-jobs><position><id>2687722</id><office>Sevilla</office><name>Dependiente</name>"
           "<jobDescriptions><jobDescription><name>Tareas</name>"
           f"<value><![CDATA[<p>{DESCRIPCION}</p>]]></value></jobDescription></jobDescriptions>"
           "</position></workzag-jobs>")
    vistas = []

    def responder(req):
        vistas.append(str(req.url.query))
        return httpx.Response(200, text=xml)

    texto, capa, _ = _leer("https://inventada.jobs.personio.com/job/2687722",
                           {"inventada.jobs.personio.com/xml": responder})

    assert capa == "api Personio" and "Tareas" in texto and "cobrarás" in texto and "Sevilla" in texto
    assert vistas == ["b''"]


def test_si_la_api_no_la_tiene_se_lee_la_pagina():
    url = "https://job-boards.greenhouse.io/inventada/jobs/8184931"
    texto, capa, _ = _leer(url, {"job-boards.greenhouse.io/inventada/jobs/8184931": _oferta_html()})
    assert capa == "texto" and "cobrarás" in texto


def test_si_el_robots_de_la_api_veta_se_lee_la_pagina():
    texto, capa, red = _leer(f"https://jobs.lever.co/inventada/{UUID}", {
        "api.lever.co/robots.txt": "User-agent: *\nDisallow: /",
        f"jobs.lever.co/inventada/{UUID}": _oferta_html()})
    assert capa == "texto"
    assert f"api.lever.co/v0/postings/inventada/{UUID}" not in red.pedidas


# --- capas 2 y 3: JSON-LD y texto principal -----------------------------------------------------
def test_usa_el_jobposting_de_la_pagina():
    texto, capa, _ = _leer("https://empresa.com/empleo/1234", {
        "empresa.com/empleo/1234": _oferta_html("Portada sin más.", extra=_jsonld())})

    assert capa == "json-ld"
    assert texto.startswith("Dependiente de tienda\nEmpresa: Modas Inventadas\nUbicación: Sevilla\n")
    assert "cobrarás en caja" in texto and "<p>" not in texto


def test_si_el_jobposting_viene_cortado_usa_el_texto_de_la_pagina():
    corta = "Buscamos una persona para la tienda del centro de Sevilla."
    texto, capa, _ = _leer("https://empresa.com/empleo/1234", {
        "empresa.com/empleo/1234": _oferta_html(extra=_jsonld(corta))})
    assert capa == "texto" and "cobrarás en caja" in texto


def test_sin_jobposting_usa_el_texto_principal_con_su_titulo():
    texto, capa, _ = _leer("https://empresa.com/empleo/1234", {"empresa.com/empleo/1234": _oferta_html()})
    assert capa == "texto" and "Dependiente de tienda" in texto and "cobrarás" in texto


def test_un_captcha_en_el_formulario_no_tapa_la_oferta():
    pagina = _oferta_html(extra=_jsonld() + "<script src='/cdn-cgi/challenge-platform/x.js'></script>")
    _, capa, _ = _leer("https://empresa.com/empleo/1234", {"empresa.com/empleo/1234": pagina})
    assert capa == "json-ld"


def test_no_devuelve_codigo_ni_mas_de_20000_caracteres():
    largo = (TAREAS + "<script>alert(1)</script>") * 400
    texto, _, _ = _leer("https://empresa.com/empleo/1234",
                        {"empresa.com/empleo/1234": _oferta_html(extra=_jsonld(largo))})
    assert len(texto) == 20_000 and "alert(1)" not in texto and "<" not in texto


# --- lo que no se da por anuncio ----------------------------------------------------------------
@pytest.mark.parametrize("pagina", [
    _oferta_html("Muy corto."),
    "<html><body><h2>¡Uy! Esta oferta de trabajo ya no existe.</h2><div><p>"
    + "Esta página solo utiliza cookies estrictamente necesarias para funcionar. " * 6
    + "</p></div></body></html>",
    _oferta_html("Sorry, the job you're looking for is not available. "
                 + "Find other jobs at our company. " * 14),
    _oferta_html("Usamos cookies propias y de terceros. Puedes rechazar las cookies. " * 8),
    _oferta_html("Identifícate para ver la oferta completa en nuestro portal de empleo. " * 8,
                 extra="<form><input type='password'></form>"),
    _oferta_html("Comprueba que eres una persona antes de continuar hacia la oferta. " * 8,
                 extra="<div class='g-recaptcha'></div>"),
], ids=["corta", "cerrada", "no-disponible", "cookies", "sesion", "captcha"])
def test_no_da_por_anuncio(pagina):
    texto, _, _ = _leer("https://empresa.com/empleo/1234", {"empresa.com/empleo/1234": pagina})
    assert texto is None


def test_no_da_por_anuncio_el_listado_al_que_lleva_una_oferta_cerrada():
    texto, _, _ = _leer("https://empresa.com/go/oferta/9008801/", {
        "empresa.com/go/oferta/9008801/": lambda _r: httpx.Response(302, headers={"location": "/empleos/"}),
        "empresa.com/empleos/": _oferta_html()})
    assert texto is None


def test_un_parametro_de_seguimiento_que_se_pierde_no_es_una_oferta_cerrada():
    texto, _, _ = _leer("https://empresa.com/empleo/dependiente?utm_id=123456", {
        "empresa.com/empleo/dependiente": lambda req: (
            httpx.Response(301, headers={"location": "/empleo/dependiente-sevilla"}) if req.url.query
            else httpx.Response(200, text=_oferta_html())),
        "empresa.com/empleo/dependiente-sevilla": _oferta_html()})
    assert texto and "cobrarás" in texto


def test_un_dominio_que_solo_se_parece_a_greenhouse_no_usa_su_api():
    _, _, red = _leer("https://jobs.falsogreenhouse.io/inventada/jobs/8184931", {})
    assert not [p for p in red.pedidas if p.startswith("boards-api.greenhouse.io")]


@pytest.mark.parametrize("estado", [401, 403, 404, 410, 429, 500])
def test_una_web_que_no_la_da_no_se_lee(estado):
    texto, motivo, _ = _leer("https://empresa.com/empleo/1234", {
        "empresa.com/empleo/1234": lambda _r: httpx.Response(estado, text=_oferta_html())})
    assert texto is None and str(estado) in motivo


# --- robots.txt y portales vetados --------------------------------------------------------------
@pytest.mark.parametrize("robots", [
    "User-agent: *\nDisallow: /empleo/",
    "User-agent: ClaudeBot\nDisallow: /",
    lambda _r: httpx.Response(503),
], ids=["todos", "ia", "caido"])
def test_no_pide_la_pagina_si_el_robots_la_veta(robots):
    texto, motivo, red = _leer("https://empresa.com/empleo/1234", {
        "empresa.com/robots.txt": robots, "empresa.com/empleo/1234": _oferta_html()})
    assert texto is None and "robots" in motivo
    assert "empresa.com/empleo/1234" not in red.pedidas


def test_no_pide_nada_a_un_portal_vetado():
    texto, _, red = _leer("https://www.linkedin.com/jobs/view/1234", {})
    assert texto is None and red.pedidas == []


# --- la cadena entera: respaldo, plazo y log ----------------------------------------------------
def _enlace(url, rutas, respaldo, **kw):
    return lector.leer_enlace(url, transporte=httpx.MockTransport(Red(rutas)),
                              resolver=lambda _h: ["151.101.1.1"], respaldo=respaldo, **kw)


def test_si_la_lee_no_llama_al_respaldo_y_anota_la_capa_sin_la_direccion(caplog):
    with caplog.at_level(logging.INFO):
        texto = _enlace("https://empresa.com/empleo/1234?token=secreto",
                        {"empresa.com/empleo/1234": _oferta_html()},
                        lambda u: pytest.fail("no debía llamar al respaldo"))

    assert "cobrarás" in texto
    propios = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("horma"))
    assert "texto" in propios and "empresa.com" in propios
    assert "secreto" not in propios and "/empleo/" not in propios


def test_los_logs_de_la_app_no_llevan_la_direccion_de_cada_peticion():
    """`httpx` la anota entera a nivel INFO: en la web y el worker se calla (RF-14.48)."""
    previos = {n: logging.getLogger(n).level for n in ("", "httpx", "httpcore")}
    manejadores = logging.getLogger().handlers[:]
    try:
        logs.configurar_logs()
        assert logging.getLogger("httpx").level == logging.getLogger("httpcore").level == logging.WARNING
    finally:
        logging.getLogger().handlers = manejadores
        for nombre, nivel in previos.items():
            logging.getLogger(nombre).setLevel(nivel)


def test_si_no_la_lee_usa_el_respaldo():
    llamadas = []
    texto = _enlace("https://empresa.com/empleo/1234", {}, lambda u: llamadas.append(u) or "del respaldo")
    assert texto == "del respaldo" and llamadas == ["https://empresa.com/empleo/1234"]


def test_una_lectura_que_no_acaba_pasa_al_respaldo():
    def eterna(_req):
        time.sleep(1)
        return httpx.Response(200, text=_oferta_html())

    inicio = time.monotonic()
    texto = _enlace("https://empresa.com/empleo/1234", {"empresa.com/robots.txt": eterna},
                    lambda u: "del respaldo", plazo_s=0.2)

    assert texto == "del respaldo" and time.monotonic() - inicio < 0.9


def test_un_fallo_inesperado_pasa_al_respaldo():
    def rota(_req):
        raise RuntimeError("inesperado")

    assert _enlace("https://empresa.com/empleo/1234", {"empresa.com/empleo/1234": rota},
                   lambda u: "del respaldo") == "del respaldo"
