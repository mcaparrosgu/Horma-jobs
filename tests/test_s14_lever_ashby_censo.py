"""Spec 014 · Lever y Ashby (D-200): censo semanal de los tablones y lectura diaria solo de los que tienen
España; en Lever, la vigencia (RF-14.21) se pregunta a su API. Webs inventadas."""
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.ingesta.conectores import tablones
from horma.tools.semilla import fuentes_semilla
from horma.tools.sigue_abierta import motivo_cierre

SEMILLA = {f.nombre: f for f in fuentes_semilla()}
LEVER = "api.lever.co/v0/postings/"
EU = "api.eu.lever.co/v0/postings/"


@pytest.fixture
def lista(monkeypatch):
    def poner(*slugs):
        monkeypatch.setattr(tablones, "lista_de", lambda plataforma: list(slugs))
        monkeypatch.setattr(tablones, "empresas_de", lambda plataforma: {})
    return poner


def puesto(i, pais="ES", ciudad="Madrid", **mas):
    return {"id": f"u{i}", "text": f"Puesto {i}", "country": pais, "description": "<p>Texto del puesto</p>",
            "categories": {"allLocations": [ciudad]}, "hostedUrl": f"https://jobs.lever.co/x/u{i}",
            "createdAt": int(datetime.now(UTC).timestamp() * 1000), **mas}


def pasada(api, rutas, limite=None):
    # La web falsa toma una lista por respuestas sucesivas: el tablón va envuelto.
    web = Web({k: httpx.Response(200, json=v) for k, v in rutas.items()})
    fuente = SEMILLA["lever"].model_copy(update={"activa": True}).model_dump()
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": limite}, "fuente": fuente}, web.http())
    return api.cierres[-1], web.pedidas()


def hace(dias):
    return (datetime.now(UTC).date() - timedelta(days=dias)).isoformat()


def test_el_censo_marca_los_tablones_con_espana_y_con_remoto_abierto(lista):
    lista("aqui", "fuera", "remoto")
    api = ApiFalsa()
    fin, _ = pasada(api, {LEVER + "aqui": [puesto(1)], LEVER + "fuera": [puesto(2, "US", "Austin")],
                          LEVER + "remoto": [puesto(3, "", "Remote, Europe", workplaceType="remote")]})
    assert fin["completa"] and sorted(api.estado["espana"]) == ["aqui", "remoto"]
    assert api.estado["censado"] == hace(0)


def test_sin_censo_pendiente_solo_se_leen_los_marcados(lista):
    lista("aqui", "fuera")
    api = ApiFalsa(estado={"censado": hace(3), "espana": {"aqui": 0}})
    fin, pedidas = pasada(api, {LEVER + "aqui": [puesto(1)]})
    assert pedidas == ["/v0/postings/aqui"] and fin["completa"]
    assert fin["tablones"]["leidos"] == ["aqui"] and fin["embudo"]["descubiertas"] == 1


def test_a_los_siete_dias_se_vuelve_a_censar_todo(lista):
    lista("aqui", "fuera")
    api = ApiFalsa(estado={"censado": hace(7), "espana": {"aqui": 0}})
    _, pedidas = pasada(api, {LEVER + "aqui": [puesto(1)], LEVER + "fuera": []})
    assert pedidas == ["/v0/postings/aqui", "/v0/postings/fuera"]


def test_lo_descubierto_no_cuenta_lo_de_otros_paises(lista):
    """Si no, el día del censo y los demás no se parecerían y la vigilancia (RF-14.11) avisaría."""
    lista("aqui", "fuera")
    fin, _ = pasada(ApiFalsa(), {LEVER + "aqui": [puesto(1)], LEVER + "fuera": [puesto(2, "US", "Austin")]})
    assert fin["embudo"]["descubiertas"] == 1 and fin["embudo"]["descartadas"] == {"fuera_espana": 1}


def test_un_censo_cortado_sigue_donde_quedo(lista):
    lista("a", "b")
    api = ApiFalsa()
    rutas = {LEVER + "a": [puesto(1)], LEVER + "b": [puesto(2)]}
    fin, _ = pasada(api, rutas, limite=1)
    assert not fin["completa"] and "censado" not in api.estado and api.estado["censando"]
    fin, pedidas = pasada(api, rutas)
    assert pedidas == ["/v0/postings/b"] and fin["completa"] and sorted(api.estado["espana"]) == ["a", "b"]


def test_un_marcado_pierde_la_marca_tras_dos_lecturas_sin_espana(lista):
    """Dos lecturas: así sus ofertas suman dos ausencias y se cierran (RF-14.19)."""
    lista("a")
    api = ApiFalsa(estado={"censado": hace(1), "espana": {"a": 0}})
    pasada(api, {LEVER + "a": []})
    assert "a" in api.estado["espana"]
    fin, _ = pasada(api, {LEVER + "a": []})
    assert api.estado["espana"] == {} and fin["tablones"]["leidos"] == ["a"]


def test_lever_prueba_el_host_europeo_y_recuerda_el_bueno(lista):
    lista("europea")
    api = ApiFalsa()
    rutas = {EU + "europea": [puesto(1)]}
    pasada(api, rutas)
    assert api.estado["eu"] == ["europea"] and len(api.publicadas) == 1
    _, pedidas = pasada(api, rutas)
    assert pedidas == ["/v0/postings/europea"]  # una sola petición: ya no se prueba el otro host


def test_un_tablon_con_404_en_dos_censos_sale_de_la_lista(lista):
    lista("borrada")
    api = ApiFalsa()
    for _ in range(2):
        pasada(api, {})
        api.estado["censado"] = hace(7)
    _, pedidas = pasada(api, {})
    assert pedidas == []


# --- RF-14.21 ------------------------------------------------------------------------------------
@pytest.mark.parametrize("url, api", [
    ("https://jobs.lever.co/acme/abc", "api.lever.co/v0/postings/acme/abc"),
    ("https://jobs.eu.lever.co/acme/abc/apply", "api.eu.lever.co/v0/postings/acme/abc"),
])
@pytest.mark.parametrize("codigo, cerrada", [(200, False), (404, True)])
def test_en_lever_la_vigencia_se_pregunta_a_la_api(url, api, codigo, cerrada):
    web = Web({api: httpx.Response(codigo, json={"text": "This position has been filled"})})
    motivo = motivo_cierre(url, transporte=httpx.MockTransport(web), resolver=lambda host: ["93.184.216.34"])
    assert bool(motivo) is cerrada
    assert not any(r.url.host.startswith("jobs.") for r in web.peticiones)


def test_una_direccion_de_lever_sin_oferta_no_se_pide():
    web = Web({})
    assert motivo_cierre("https://jobs.lever.co/acme", transporte=httpx.MockTransport(web)) is None
    assert web.peticiones == []
