"""Spec 014 · T15 (RF-14.9, 14.10): la pasada dice si es completa y cuenta su embudo. Sin red."""
import json

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web

from horma import ingesta
from horma.ingesta import pasada
from horma.schemas.fuente import Fuente
from horma.tools import normalizar

MAPEO = {"lista": "data", "id": "id", "titulo": "title", "ubicacion": "location", "url": "url",
         "descripcion": "description", "desplazamiento": "offset", "total": "total"}
FUENTE = Fuente(nombre="prueba", web="https://a.es", url="https://a.es/api", mapeo=MAPEO,
                activa=True).model_dump()


def _oferta(i, **cambios):
    return {"id": str(i), "title": "Dependiente", "location": "Madrid", "url": f"https://a.es/{i}",
            "description": "Atención en tienda.", **cambios}


def _web(ofertas, total=None, tamano=2):
    def api(request):
        desde = int(request.url.params.get("offset", 0))
        return httpx.Response(200, json={"data": ofertas[desde:desde + tamano],
                                         "total": len(ofertas) if total is None else total})
    return Web({"a.es/api": api})


def _pasada(web, limite=None, fuente=FUENTE, api=None, **encargo):
    api = api or ApiFalsa()
    ingesta.ejecutar(api, {"ejecucion": {"id": 1, "limite": limite}, "fuente": fuente, **encargo}, web.http())
    return api, api.cierres[-1]


def test_un_listado_entero_es_completo_y_manda_lo_visto():
    api, fin = _pasada(_web([_oferta(i) for i in range(5)]))
    assert fin["completa"] and sorted(fin["vistos"]) == ["0", "1", "2", "3", "4"]
    assert fin["embudo"]["descubiertas"] == fin["embudo"]["espana"] == fin["embudo"]["nuevas"] == 5
    assert fin["embudo"]["con_texto"] == 5 and fin["peticiones"] == {"200": 3}  # el robots.txt no cuenta
    assert len(api.publicadas) == 5


def test_un_listado_truncado_no_es_completo():
    _, fin = _pasada(_web([_oferta(i) for i in range(5)]), limite=3)
    assert not fin["completa"]
    _, fin = _pasada(_web([_oferta(i) for i in range(2)], total=40))  # página vacía antes del total
    assert not fin["completa"]


def test_un_cero_completo_es_valido():
    _, fin = _pasada(_web([]))
    assert fin["completa"] and fin["embudo"]["descubiertas"] == 0 and fin["motivo"] is None


def test_el_embudo_cuenta_cada_descarte_y_lo_que_no_tiene_lugar():
    ofertas = [_oferta(1), _oferta(2, location="Berlin"), _oferta(3, description=""),
               _oferta(4, location="Berlin"), _oferta(5, location="España")]
    api, fin = _pasada(_web(ofertas))
    assert fin["embudo"]["descartadas"] == {"fuera_espana": 2, "sin_texto": 1}
    assert fin["embudo"]["espana"] == 3 and fin["embudo"]["sin_lugar"] == 1
    assert [o.id_externo for o in api.publicadas] == ["1", "5"]
    assert sorted(fin["vistos"]) == ["1", "2", "3", "4", "5"]


def test_la_oferta_entregada_lleva_sus_codigos_del_ine():
    api, _ = _pasada(_web([_oferta(1, location="Alcobendas")]))
    assert api.extras[0] == {"municipio_ine": "28006", "provincia_ine": "28", "comunidad_ine": "13",
                                    "url_candidatura": None}


def test_sin_tiempo_se_corta_sin_error_y_no_es_completa(monkeypatch):
    monkeypatch.setattr(pasada, "MINUTOS_DE_LECTURA", 0)
    _, fin = _pasada(_web([_oferta(i) for i in range(5)]))
    assert not fin["completa"] and fin["motivo"] is None and fin["embudo"]["cortada"]


def test_un_304_cuenta_como_completa_sin_cambios():
    web = Web({"a.es/api": httpx.Response(304)})
    api = ApiFalsa(estado={"etag": '"v1"'})
    _, fin = _pasada(web, api=api)
    assert fin["completa"] and fin["sin_cambios"] and fin["vistos"] == []


def test_una_oferta_ya_conocida_no_se_vuelve_a_entregar():
    api, _ = _pasada(_web([_oferta(1)]))
    otra = ApiFalsa(ofertas={"1": normalizar.huella(api.publicadas[0].texto)})
    _, fin = _pasada(_web([_oferta(1)]), api=otra)
    assert otra.publicadas == [] and fin["embudo"]["sin_cambios"] == 1 and fin["vistos"] == ["1"]


@pytest.mark.parametrize("parametros", [{"count": 2}])
def test_un_feed_que_solo_da_las_ultimas_no_es_completo(parametros):
    fuente = {**FUENTE, "parametros": parametros,
              "mapeo": {k: v for k, v in MAPEO.items() if k not in ("desplazamiento", "total")}}
    web = Web({"a.es/api": httpx.Response(200, content=json.dumps({"data": [_oferta(1), _oferta(2)]}))})
    _, fin = _pasada(web, fuente=fuente)
    assert not fin["completa"]


def test_si_el_tope_de_la_api_es_todo_lo_que_da_la_pasada_es_completa():
    """D-304 (Jobicy): su API no pagina y 50 es lo máximo que da: llegar al tope es haberlo leído."""
    mapeo = {k: v for k, v in MAPEO.items() if k not in ("desplazamiento", "total")}
    fuente = {**FUENTE, "parametros": {"count": 2}, "mapeo": {**mapeo, "tope_api": "entero"}}
    web = Web({"a.es/api": httpx.Response(200, content=json.dumps({"data": [_oferta(1), _oferta(2)]}))})
    _, fin = _pasada(web, fuente=fuente)
    assert fin["completa"] and sorted(fin["vistos"]) == ["1", "2"]


def test_la_semilla_de_jobicy_marca_su_tope_como_entero():
    from horma.tools.semilla import fuentes_semilla
    assert next(f for f in fuentes_semilla() if f.nombre == "jobicy").mapeo["tope_api"] == "entero"
