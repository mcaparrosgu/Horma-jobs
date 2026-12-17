"""Spec 014 · T45 (RF-14.28): el vigía revisa cada día, por código, la salud de las fuentes y de las herramientas.
Sin red: transporte simulado."""
# ruff: noqa: F811, E501 - las fixtures de pytest se importan y se reciben con el mismo nombre
import contextlib
import json
from urllib.parse import urlsplit

import httpx
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import activar

from horma.ingesta import vigia as red
from horma.web.db import sesion_sistema
from horma.web.services import vigia as servicio

VETA_IA = "User-agent: ClaudeBot\nDisallow: /\n"
LIBRE = "User-agent: *\nDisallow:\n"


class Web:
    """Un internet inventado: `rutas` = {«host/ruta»: (código, cuerpo, cabeceras)}; apunta lo pedido."""

    def __init__(self, **rutas):
        self.rutas, self.pedidas = dict(rutas), []

    def __call__(self, peticion: httpx.Request) -> httpx.Response:
        clave = peticion.url.host + peticion.url.path
        self.pedidas.append(clave)
        codigo, cuerpo, *resto = self.rutas.get(clave, (404, ""))
        return httpx.Response(codigo, text=cuerpo, headers=resto[0] if resto else {})

    def cliente(self):
        return httpx.Client(transport=httpx.MockTransport(self), follow_redirects=True)


def host_de(motor, nombre="arbeitnow"):
    with sesion_sistema(motor) as s:
        return urlsplit(s.execute(text("select url from fuentes where nombre=:n"), {"n": nombre}).scalar_one()).netloc


def informe(motor):
    with sesion_sistema(motor) as s:
        return s.execute(text("select contenido from informes_vigia order by id desc limit 1")).scalar_one()


def estado(motor, nombre="arbeitnow"):
    with sesion_sistema(motor) as s:
        return tuple(s.execute(text("select activa, estado, motivo_estado from fuentes where nombre=:n"),
                               {"n": nombre}).one())


# --- comprobaciones de red -----------------------------------------------------------------------
def test_el_robots_que_veta_a_claudebot_se_ve_y_su_huella_cambia():
    web = Web(**{"portal.test/robots.txt": (200, VETA_IA)})
    r = red.leer_robots(web.cliente(), "https://portal.test")
    assert r["vetan"] == ["ClaudeBot"] and len(r["huella"]) == 64
    web.rutas["portal.test/robots.txt"] = (200, LIBRE)
    libre = red.leer_robots(web.cliente(), "https://portal.test")
    assert libre["vetan"] == [] and libre["huella"] != r["huella"]


def test_sin_robots_no_hay_vetos_y_si_el_servidor_cae_no_se_sabe():
    assert red.leer_robots(Web().cliente(), "https://portal.test") == {"huella": "", "vetan": []}
    assert red.leer_robots(Web(**{"portal.test/robots.txt": (503, "")}).cliente(), "https://portal.test") is None


def test_la_huella_de_las_condiciones_ignora_los_espacios():
    a = Web(**{"portal.test/condiciones": (200, "<p>Uso   de\n los datos</p>")})
    b = Web(**{"portal.test/condiciones": (200, "<p>Uso de los datos</p>")})
    assert (red.huella_pagina(a.cliente(), "https://portal.test/condiciones")
            == red.huella_pagina(b.cliente(), "https://portal.test/condiciones"))


def test_murcia_redirige_a_un_captcha():
    captcha = Web(**{"sefapps.test/ofertas": (302, "", {"location": "https://sefapps.test/captcha"}),
                     "sefapps.test/captcha": (200, '<div class="g-recaptcha"></div>')})
    assert red.responde_json(captcha.cliente(), "https://sefapps.test/ofertas") is False
    abierto = Web(**{"sefapps.test/ofertas": (200, '[{"titulo": "x"}]')})
    assert red.responde_json(abierto.cliente(), "https://sefapps.test/ofertas") is True


def test_apify_estado_y_precio_del_conector():
    ficha = {"data": {"isDeprecated": False, "pricingInfos": [
        {"pricingModel": "PAY_PER_EVENT", "pricePerUnitUsd": 0.0012},
        {"pricingModel": "PRICE_PER_DATASET_ITEM", "pricePerUnitUsd": 0.0015, "startedAt": "2026-12-01"}]}}
    web = Web(**{"api.apify.com/v2/acts/user~conector": (200, json.dumps(ficha))})
    assert red.actor_apify(web.cliente(), "tok", "user~conector") == {"estado": "activo", "precio_usd": 0.0015}
    assert red.actor_apify(Web().cliente(), "tok", "user~conector") == {"estado": "no encontrado",
                                                                          "precio_usd": None}


# --- el informe ------------------------------------------------------------------------------------
@pytest.mark.usefixtures("bd_limpia")
def test_un_robots_que_pasa_a_vetar_a_claudebot_sale_en_el_informe_y_para_la_fuente(motor_app):
    activar(motor_app)
    host = host_de(motor_app)
    web = Web(**{f"{host}/robots.txt": (200, LIBRE)})
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01")
    assert informe(motor_app)["robots"]["cambios"] == [] and estado(motor_app)[0] is True
    web.rutas[f"{host}/robots.txt"] = (200, VETA_IA)
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-02")
    cambio, = informe(motor_app)["robots"]["cambios"]
    assert cambio["host"] == host and cambio["veta"] == ["ClaudeBot"] and cambio["fuentes"] == ["arbeitnow"]
    activa, est, motivo = estado(motor_app)
    assert not activa and est == "no_apta" and "ClaudeBot" in motivo


@pytest.mark.usefixtures("bd_limpia")
def test_un_cambio_de_robots_que_no_veta_se_anota_y_no_para_nada(motor_app):
    activar(motor_app)
    host = host_de(motor_app)
    web = Web(**{f"{host}/robots.txt": (200, LIBRE)})
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01")
    web.rutas[f"{host}/robots.txt"] = (200, LIBRE + "Crawl-delay: 5\n")
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-02")
    cambio, = informe(motor_app)["robots"]["cambios"]
    assert cambio["veta"] == [] and estado(motor_app)[0] is True


@pytest.mark.usefixtures("bd_limpia")
def test_un_cambio_en_las_condiciones_sale_en_el_informe_sin_parar_la_fuente(motor_app):
    activar(motor_app)
    host = host_de(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update calificaciones_fuente set condiciones_url=:u"), {"u": f"https://{host}/terminos"})
    web = Web(**{f"{host}/robots.txt": (200, LIBRE), f"{host}/terminos": (200, "<p>Uso libre</p>")})
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01")
    assert informe(motor_app)["condiciones"]["cambios"] == []
    web.rutas[f"{host}/terminos"] = (200, "<p>Prohibido copiar</p>")
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-02")
    assert informe(motor_app)["condiciones"]["cambios"] == [
        {"host": host, "url": f"https://{host}/terminos", "fuentes": ["arbeitnow"]}]
    assert estado(motor_app)[0] is True


@pytest.mark.usefixtures("bd_limpia")
def test_el_informe_recoge_avisos_pausas_y_403(motor_app):
    activar(motor_app)
    activar(motor_app, "jobicy")
    activar(motor_app, "himalayas")
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set estado='aviso', motivo_estado='Trajo 0 ofertas y venía trayendo 80.' "
                       "where nombre='arbeitnow'"))
        s.execute(text("update fuentes set estado='pausada', activa=false, motivo_estado='3 pasadas fallidas' "
                       "where nombre='jobicy'"))
        himalayas = s.execute(text("select id from fuentes where nombre='himalayas'")).scalar_one()
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado, motivo_error, terminada_en) "
                       "values (:f, 'error', 'https://x.test → 403', now())"), {"f": himalayas})
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-01")
    f = informe(motor_app)["fuentes"]
    assert [a["fuente"] for a in f["avisos"]] == ["arbeitnow"] and "venía trayendo 80" in f["avisos"][0]["motivo"]
    assert [a["fuente"] for a in f["pausadas"]] == ["jobicy"]
    assert [a["fuente"] for a in f["bloqueos_403"]] == ["himalayas"]


def _ofertas(motor, fuente, total, sin_ubicacion):
    with sesion_sistema(motor) as s:
        fid = s.execute(text("select id from fuentes where nombre=:n"), {"n": fuente}).scalar_one()
        for i in range(total):
            s.execute(text(
                "insert into ofertas (texto_crudo, titulo, empresa, ubicacion, url, publicada_en, fuente_id, "
                "id_externo) values ('texto largo', 't', 'e', :u, 'https://x.test/'||:i, current_date, :f, :i)"),
                {"u": None if i < sin_ubicacion else "Madrid", "i": str(i), "f": fid})


@pytest.mark.usefixtures("bd_limpia")
def test_los_campos_por_debajo_del_90_por_ciento_salen_en_el_informe(motor_app):
    activar(motor_app)
    _ofertas(motor_app, "arbeitnow", total=40, sin_ubicacion=8)  # ubicación al 80 %
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-01")
    bajos = informe(motor_app)["fuentes"]["campos_bajos"]
    assert [(b["fuente"], b["campo"], b["pct"], b["nuevo"]) for b in bajos] == [("arbeitnow", "ubicacion", 80, True)]
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-02")
    assert informe(motor_app)["fuentes"]["campos_bajos"][0]["nuevo"] is False  # ya estaba así ayer


@pytest.mark.usefixtures("bd_limpia")
def test_con_pocas_ofertas_no_se_juzgan_los_campos(motor_app):
    activar(motor_app)
    _ofertas(motor_app, "arbeitnow", total=10, sin_ubicacion=10)
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-01")
    assert informe(motor_app)["fuentes"]["campos_bajos"] == []


@pytest.mark.usefixtures("bd_limpia")
def test_apify_precio_distinto_del_configurado_y_murcia_con_captcha(motor_app):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true, via='apify', url=:u, "
                       "parametros=cast(:p as jsonb) where nombre='arbeitnow'"),
                  {"u": "https://api.apify.com/v2/acts/user~conector/run-sync-get-dataset-items",
                   "p": json.dumps({"precio_oferta_usd": 0.001})})
    ficha = {"data": {"isDeprecated": False, "pricingInfos": [{"pricingModel": "PRICE_PER_DATASET_ITEM",
                                                               "pricePerUnitUsd": 0.002}]}}
    web = Web(**{"api.apify.com/v2/acts/user~conector": (200, json.dumps(ficha)),
                 "sefapps.carm.es/sefApps/rest/ofertas/ofertas": (302, "", {"location": "https://x.test/captcha"}),
                 "x.test/captcha": (200, '<div class="g-recaptcha"></div>')})
    servicio.revisar(motor_app, web.cliente(), token_apify="tok", dormir=lambda s: None, hoy="2026-12-01")
    r = informe(motor_app)
    assert r["apify"] == [{"fuente": "arbeitnow", "actor": "user~conector", "estado": "activo", "precio_usd": 0.002,
                           "precio_configurado": 0.001, "difiere": True}]
    assert r["murcia"] == {"responde_json": False}
    assert "api.apify.com/v2/acts/user~conector" in web.pedidas


@pytest.mark.usefixtures("bd_limpia")
def test_el_informe_es_uno_al_dia_y_no_vuelve_a_pedir(motor_app):
    activar(motor_app)
    host = host_de(motor_app)
    web = Web(**{f"{host}/robots.txt": (200, LIBRE)})
    assert servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01") is not None
    pedidas = len(web.pedidas)
    assert servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01") is None
    assert len(web.pedidas) == pedidas
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from informes_vigia")).scalar_one() == 1


@pytest.mark.usefixtures("bd_limpia")
def test_con_el_servidor_caido_no_hay_cambio_ni_parada(motor_app):
    activar(motor_app)
    host = host_de(motor_app)
    web = Web(**{f"{host}/robots.txt": (200, LIBRE)})
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-01")
    web.rutas[f"{host}/robots.txt"] = (503, "")
    servicio.revisar(motor_app, web.cliente(), dormir=lambda s: None, hoy="2026-12-02")
    r = informe(motor_app)
    assert r["robots"]["cambios"] == [] and r["robots"]["sin_leer"] == [host] and estado(motor_app)[0] is True
    assert r["robots"]["huellas"][host]  # se conserva la de ayer para comparar mañana


# --- el worker ---------------------------------------------------------------------------------------
def test_el_worker_mira_cada_hora_y_un_fallo_no_lo_para(monkeypatch):
    from horma.web.queue import worker

    llamadas = []

    def revisar(engine, **kw):
        llamadas.append(kw)
        raise RuntimeError("sin red")

    monkeypatch.setattr(worker.servicio_vigia, "revisar", revisar)
    monkeypatch.setattr(worker, "periodica", lambda *_: contextlib.nullcontext(True))  # el cerrojo, en test_s18_cola
    ultima = worker.comprobar("vigia", None, None, 1000.0)
    assert ultima == 1000.0 and len(llamadas) == 1
    assert worker.comprobar("vigia", None, ultima, 1000.0 + 3599) == 1000.0 and len(llamadas) == 1
    assert worker.comprobar("vigia", None, ultima, 1000.0 + 3600) == 4600.0 and len(llamadas) == 2


# --- días sin pasada (7-dic: el PC dormido tumbó la pasada de las 10:00 sin que nadie lo viera) ----------
def _pasada_hace(motor, horas):
    with sesion_sistema(motor) as s:
        fid = s.execute(text("select id from fuentes where nombre='arbeitnow'")).scalar_one()
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado, completa, terminada_en) "
                       "values (:f, 'hecha', true, now() - make_interval(hours => :h))"), {"f": fid, "h": horas})


@pytest.mark.usefixtures("bd_limpia")
@pytest.mark.parametrize(("horas", "aviso"), [(30, True), (2, False)])
def test_el_informe_avisa_si_pasan_mas_de_26_horas_sin_pasada_completa(motor_app, horas, aviso):
    activar(motor_app)
    _pasada_hace(motor_app, horas)
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-01")
    sin = informe(motor_app)["fuentes"]["sin_pasada"]
    assert sin["aviso"] is aviso and abs(sin["horas"] - horas) < 1


@pytest.mark.usefixtures("bd_limpia")
def test_sin_ninguna_pasada_todavia_no_se_avisa(motor_app):
    activar(motor_app)
    servicio.revisar(motor_app, Web().cliente(), dormir=lambda s: None, hoy="2026-12-01")
    assert informe(motor_app)["fuentes"]["sin_pasada"] == {"horas": None, "aviso": False}


# --- aviso por fuente (5b, D-280): cada fuente activa con más de 26 h sin pasada completa -------------------
def _ejecucion(motor, nombre, horas, *, completa, estado="hecha", motivo=None):
    with sesion_sistema(motor) as s:
        fid = s.execute(text("select id from fuentes where nombre=:n"), {"n": nombre}).scalar_one()
        s.execute(text("insert into ejecuciones_ingesta (fuente_id, estado, completa, motivo_error, terminada_en) "
                       "values (:f, :e, :c, :m, now() - make_interval(hours => :h))"),
                  {"f": fid, "e": estado, "c": completa, "m": motivo, "h": horas})


def _avisadas(motor, hoy="2026-12-01"):
    servicio.revisar(motor, Web().cliente(), dormir=lambda s: None, hoy=hoy)
    return {f["fuente"] for f in informe(motor)["fuentes"]["sin_pasada_fuentes"] if f["aviso"]}


@pytest.mark.usefixtures("bd_limpia")
def test_avisa_de_la_fuente_sin_pasada_completa_aunque_otra_la_tenga_reciente(motor_app):
    activar(motor_app)
    _ejecucion(motor_app, "arbeitnow", 40, completa=True)
    _ejecucion(motor_app, "arbeitnow", 2, completa=False, estado="error", motivo="Se cortó sin terminar")
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true where nombre='jobicy'"))
    _ejecucion(motor_app, "jobicy", 1, completa=True)
    assert _avisadas(motor_app) == {"arbeitnow"}


@pytest.mark.usefixtures("bd_limpia")
def test_un_corte_de_la_propia_fuente_no_cuenta_pero_un_fallo_nuestro_si(motor_app):
    activar(motor_app)
    _ejecucion(motor_app, "arbeitnow", 40, completa=True)
    _ejecucion(motor_app, "arbeitnow", 2, completa=False, estado="error", motivo="429 Retry-After: 50400")
    assert _avisadas(motor_app) == set()
    _ejecucion(motor_app, "arbeitnow", 1, completa=False, estado="error", motivo="Se cortó sin terminar")
    assert _avisadas(motor_app, "2026-12-02") == {"arbeitnow"}


@pytest.mark.usefixtures("bd_limpia")
def test_una_fuente_sin_ninguna_pasada_o_inactiva_no_avisa(motor_app):
    activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=false where nombre='arbeitnow'"))
    _ejecucion(motor_app, "arbeitnow", 100, completa=True)
    assert _avisadas(motor_app) == set()
