"""Spec 014 · carga inicial (4-dic): la API de Horma frena a 60 ofertas por minuto y el ingestor las perdía; y
Himalayas no deja pasar de offset 10000, así que se pagina con su cursor."""
import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas
from sqlalchemy import text

from horma.ingesta import api as modulo
from horma.ingesta.api import ClienteApi, ErrorApi
from horma.llm import lotes
from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo


def _cliente(respuestas, esperas):
    http = httpx.Client(transport=httpx.MockTransport(lambda r: respuestas.pop(0)))
    return ClienteApi("http://api.test", "clave", http, dormir=esperas.append)


def test_la_api_que_dice_demasiadas_peticiones_se_reintenta():
    esperas = []
    respuestas = [httpx.Response(429), httpx.Response(429), httpx.Response(200, json={"a": 1})]
    cliente = _cliente(respuestas, esperas)
    assert cliente.catalogo() == {"a": 1} and esperas == [modulo.ESPERA_S] * 2


def test_si_no_afloja_acaba_en_error_tras_mas_de_una_ventana():
    esperas = []
    with pytest.raises(ErrorApi, match="429"):
        _cliente([httpx.Response(429)] * 50, esperas).catalogo()
    assert sum(esperas) > 60


def test_el_cursor_de_la_fuente_pagina_y_su_fin_completa_la_pasada():
    web = Web({"empleo.test/api": [httpx.Response(200, json={**ofertas("a"), "nextCursor": "c1"}),
                                   httpx.Response(200, json={**ofertas("b"), "nextCursor": None})]})
    api = ApiFalsa()
    f = fuente()
    f["mapeo"] = {**f["mapeo"], "cursor": "nextCursor"}
    res = correr(api, f, web)
    pedidas = [str(r.url) for r in web.peticiones if r.url.path != "/robots.txt"]
    assert res["nuevas"] == 2 and "cursor=c1" in pedidas[1] and api.cierres[-1]["completa"]


@pytest.mark.bd
@pytest.mark.usefixtures("bd_limpia")
def test_el_recuento_sin_cambios_no_rompe_el_cierre_de_la_pasada_siguiente(motor_app):
    """El embudo guarda en `sin_cambios` cuántas no cambiaron (o `true` si fue un 304): leerlo como
    booleano daba un 500 al cerrar la pasada siguiente."""
    with sesion_sistema(motor_app) as s:
        fuente_id = s.execute(text("select id from fuentes order by id limit 1")).scalar_one()
        for descubiertas, sin_cambios in ((30, "20"), (40, "1"), (50, "true")):
            s.execute(text(
                "insert into ejecuciones_ingesta (fuente_id, estado, completa, embudo) values "
                "(:f, 'hecha', true, cast(:e as jsonb))"),
                {"f": fuente_id, "e": f'{{"descubiertas": {descubiertas}, "sin_cambios": {sin_cambios}}}'})
        assert repo.pasadas_buenas(s, fuente_id, 10**9) == [40, 30]


def test_la_estimacion_del_lote_no_se_queda_corta():
    """Medido en la carga (4-dic): una oferta media, de 13.300 caracteres de petición, cuesta 0,00069 USD.
    Estimando de menos, el lote pasaba el tope del día."""
    peticion = {"alias": "pequeno", "sistema": "x" * 13_300, "usuario": "", "esquema": {}}
    assert 0.00069 <= lotes.estimar(peticion) <= 0.0008
