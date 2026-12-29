"""Spec 014 · T40 (RF-14.25; D-140, D-143, D-249): conector de Apify con tope de resultados y de coste, solo
lo nuevo y parada ante un bloqueo. Apify inventado: sin red ni gasto."""
import json
from urllib.parse import parse_qs

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web, fuente
from scrapy.exceptions import DownloadTimeoutError

from horma.ingesta import pasada
from horma.ingesta.conectores import apify

CONECTOR = "https://api.apify.com/v2/acts/valig~linkedin-jobs-scraper/run-sync-get-dataset-items"
RUTA = "api.apify.com/v2/acts/valig~linkedin-jobs-scraper/run-sync-get-dataset-items"
ENTORNO = {"APIFY_TOKEN": "token-de-prueba"}


def linkedin(**parametros) -> dict:
    return fuente(
        nombre="linkedin", web="https://www.linkedin.com", url=CONECTOR, metodo="POST", conector="apify",
        via="apify", pausa_s=1, variable_clave="APIFY_TOKEN",
        cabeceras={"Authorization": "Bearer ${APIFY_TOKEN}"},
        parametros={"campo_lugar": "location", "campo_tope": "limit", "tope_resultados": 3, "tope_usd": 0.5,
                    "precio_oferta_usd": 0.0004, "campo_fecha": "datePosted", "valor_fecha": "r86400",
                    "keywords": "", **parametros},
        mapeo={"id": "id", "titulo": "title", "empresa": "company", "descripcion": "description",
               "ubicacion": "location", "url": "url", "pais": "country"})


def puesto(i, **mas):
    return {"id": f"l{i}", "title": f"Puesto {i}", "company": "Acme", "description": f"Texto {i}",
            "location": "Madrid", "country": "ES", "url": f"https://www.linkedin.com/jobs/view/{i}", **mas}


@pytest.fixture
def lugares(monkeypatch):
    def poner(*nombres):
        monkeypatch.setattr(apify, "lugares_de", lambda nombre: list(nombres))
    return poner


class Apify:
    """Apify inventado: una respuesta por ejecución, y apunta lo que se le pidió."""

    def __init__(self, *respuestas, estado=201):
        self.respuestas, self.estado = list(respuestas), estado
        self.cuerpos, self.consultas, self.cabeceras = [], [], []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.cuerpos.append(json.loads(request.content))
        self.consultas.append({k: v[0] for k, v in parse_qs(request.url.query.decode()).items()})
        self.cabeceras.append(request.headers)
        valor = self.respuestas.pop(0) if len(self.respuestas) > 1 else self.respuestas[0]
        return valor if isinstance(valor, httpx.Response) else httpx.Response(self.estado, json=valor)


def pasar(apify_falso, f=None, limite=1000, api=None):
    api = api or ApiFalsa()
    web = Web({RUTA: apify_falso})
    encargo = {"ejecucion": {"id": 1, "limite": limite}, "fuente": f or linkedin()}
    res = pasada.ejecutar(api, encargo, web.http(), entorno=ENTORNO)
    return api, res, web


def test_una_ejecucion_por_lugar_con_su_tope_y_solo_lo_ultimo(lugares):
    lugares("Madrid, Spain", "Barcelona, Spain")
    falso = Apify([puesto(1), puesto(2)], [puesto(3)])
    api, res, _ = pasar(falso)
    assert [c["location"] for c in falso.cuerpos] == ["Madrid, Spain", "Barcelona, Spain"]
    assert all(c["limit"] == 3 and c["datePosted"] == "r86400" for c in falso.cuerpos)
    assert all(c["maxItems"] == "3" and c["maxTotalChargeUsd"] == "0.5" for c in falso.consultas)
    assert falso.cabeceras[0]["Authorization"] == "Bearer token-de-prueba"
    assert res["estado"] == "hecha" and len(api.publicadas) == 3 and api.cierres[-1]["completa"] is False


def test_una_ejecucion_que_devuelve_el_maximo_justo_deja_aviso(lugares):
    lugares("Madrid, Spain", "Soria, Spain")
    _, _, _ = pasar(Apify([puesto(1), puesto(2), puesto(3)], [puesto(4)]), api=(api := ApiFalsa()))
    assert api.cierres[-1]["embudo"]["llenas"] == ["Madrid, Spain"]


def test_el_tope_de_la_pasada_corta_antes_de_lanzar_otra_ejecucion(lugares):
    lugares("A", "B", "C")
    f = linkedin(precio_oferta_usd=0.2, tope_pasada_usd=0.5)
    falso = Apify([puesto(1), puesto(2), puesto(3)])  # 3 × 0,2 + 0,001 ya pasa de 0,5
    api, _, _ = pasar(falso, f)
    assert len(falso.cuerpos) == 1 and api.cierres[-1]["embudo"]["cortada"] is True


def test_el_coste_de_arrancar_cuenta_para_el_tope_de_la_pasada(lugares):
    lugares("A", "B", "C")
    falso = Apify([puesto(1)])  # 0,4 de arranque + 0,0004: la segunda ejecución ya no cabe en 0,5
    api, _, _ = pasar(falso, linkedin(inicio_usd=0.4, tope_pasada_usd=0.3))
    assert len(falso.cuerpos) == 1


def test_el_limite_de_la_pasada_acorta_el_tope_de_cada_ejecucion(lugares):
    lugares("A", "B")
    falso = Apify([puesto(1), puesto(2)])
    pasar(falso, limite=2)
    assert falso.consultas[0]["maxItems"] == "2" and len(falso.cuerpos) == 1


def test_el_lugar_puede_ir_como_lista_de_uno(lugares):
    """InfoJobs de `easyapi` pide `searchUrls`, una lista de direcciones de búsqueda."""
    lugares("https://www.infojobs.net/ofertas-trabajo/madrid")
    falso = Apify([puesto(1)])
    pasar(falso, linkedin(campo_lugar="searchUrls", lugar_en_lista=True))
    assert falso.cuerpos[0]["searchUrls"] == ["https://www.infojobs.net/ofertas-trabajo/madrid"]


def test_la_entrada_fija_del_conector_va_con_cada_ejecucion(lugares, monkeypatch):
    lugares("A")
    monkeypatch.setattr(apify, "entrada_de", lambda nombre: {"proxyConfiguration": {"useApifyProxy": True}})
    falso = Apify([puesto(1)])
    pasar(falso)
    assert falso.cuerpos[0]["proxyConfiguration"] == {"useApifyProxy": True}


def test_sin_lugares_es_una_sola_ejecucion(lugares):
    lugares()
    falso = Apify([puesto(1)])
    pasar(falso)
    assert len(falso.cuerpos) == 1 and "location" not in falso.cuerpos[0]


@pytest.mark.parametrize("error", ["Blocked by LinkedIn: captcha", "Request blocked (403)",
                                   "Too many requests"])
def test_un_aviso_de_bloqueo_deja_la_fuente_parada(lugares, error):
    lugares("A", "B")
    falso = Apify([puesto(1), {"error": error}], [puesto(2)])
    api, res, _ = pasar(falso)
    assert res["estado"] == "error" and len(api.paradas) == 1 and len(falso.cuerpos) == 1
    assert "bloqueo" in res["motivo_error"] and [o.id_externo for o in api.publicadas] == ["l1"]


def test_un_error_que_no_es_bloqueo_se_salta_y_sigue(lugares):
    lugares("A")
    api, res, _ = pasar(Apify([{"error": "ficha sin contenido"}, puesto(1)]))
    assert res["estado"] == "hecha" and api.paradas == [] and len(api.publicadas) == 1


def test_sin_saldo_para_la_pasada_pero_no_marca_la_fuente_como_no_apta(lugares):
    lugares("A")
    api, res, _ = pasar(Apify(httpx.Response(402, json={"error": {"type": "not-enough-usage"}})))
    assert res["estado"] == "error" and "402" in res["motivo_error"] and api.paradas == []


def test_un_403_para_la_fuente(lugares):
    lugares("A")
    api, res, _ = pasar(Apify(httpx.Response(403)))
    assert res["estado"] == "error" and len(api.paradas) == 1


def test_una_respuesta_que_no_es_una_lista_para_la_pasada(lugares):
    lugares("A")
    api, res, _ = pasar(Apify({"datos": []}))
    assert res["estado"] == "error" and "lista" in res["motivo_error"]


@pytest.mark.parametrize("url", [
    "https://api.apify.com/v2/acts/valig~linkedin-jobs-scraper/runs",
    "https://api.apify.com/v2/acts/valig~linkedin-jobs-scraper/run-sync-get-dataset-items?token=x",
    "https://otro.example/v2/acts/valig~linkedin-jobs-scraper/run-sync-get-dataset-items",
    "https://api.apify.com/v2/acts/linkedin/run-sync-get-dataset-items"])
def test_solo_un_conector_fijado_por_nombre_en_apify(lugares, url):
    lugares("A")
    web = Web({})
    api = ApiFalsa()
    res = pasada.ejecutar(api, {"ejecucion": {"id": 1, "limite": 10}, "fuente": linkedin() | {"url": url}},
                          web.http(), entorno=ENTORNO)
    assert res["estado"] == "error" and "fijado por nombre" in res["motivo_error"] and web.peticiones == []


def test_el_token_no_sale_en_el_motivo_de_un_fallo(lugares):
    lugares("A")
    _, res, _ = pasar(Apify(httpx.Response(500, text="token-de-prueba")))
    assert "token-de-prueba" not in (res["motivo_error"] or "")


# ---------- T71: una ejecución de pago no se repite sola y una lista vacía avisa ----------
@pytest.mark.parametrize("fallo", [429, 503, "tiempo"])
def test_una_ejecucion_de_pago_no_se_repite_sola(lugares, fallo):
    lugares("A")
    pedidas = []

    def falla(request: httpx.Request) -> httpx.Response:
        pedidas.append(request)
        if fallo == "tiempo":
            raise DownloadTimeoutError("30 s")
        return httpx.Response(fallo, headers={"Retry-After": "0"})

    _, res, _ = pasar(falla)
    assert len(pedidas) == 1
    assert res["estado"] == "error" and res["motivo_error"]


def test_si_todos_los_lugares_salen_vacios_es_posible_bloqueo(lugares):
    lugares("Madrid, Spain", "Barcelona, Spain")
    falso = Apify([])
    api, res, _ = pasar(falso)
    motivo = res["motivo_error"]
    assert len(falso.cuerpos) == 2 and res["estado"] == "error"
    assert "posible bloqueo" in motivo and "Madrid" in motivo and "Barcelona" in motivo
    assert api.paradas == []  # posible, no seguro: la fuente no se marca como no apta


def test_si_solo_algunos_salen_vacios_la_pasada_vale_y_se_anotan(lugares):
    """La ventana es incremental: una provincia pequeña puede no tener nada nuevo."""
    lugares("Soria, Spain", "Teruel, Spain", "Madrid, Spain")
    falso = Apify([], [], [puesto(1)])
    api, res, _ = pasar(falso)
    assert len(falso.cuerpos) == 3 and res["estado"] == "hecha" and len(api.publicadas) == 1
    assert api.cierres[-1]["embudo"]["vacias"] == ["Soria, Spain", "Teruel, Spain"]


def test_si_los_tres_primeros_salen_vacios_no_se_pagan_mas(lugares):
    lugares("A", "B", "C", "D", "E")
    falso = Apify([], [], [], [puesto(1)])
    _, res, _ = pasar(falso)
    assert len(falso.cuerpos) == 3 and res["estado"] == "error" and "posible bloqueo" in res["motivo_error"]
