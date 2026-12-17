"""Spec 012 · T35 (D-364, D-378): la primera tanda es de 10 y las demás de 30, con 150 ofertas como mucho
(10 + 4 × 30 + 20, seis tandas). Una primera tanda sin notas en el rango no para sola."""
from horma.flows.recomendar import MAX_PUNTUADAS, MAX_TANDAS, PRIMERA, TANDA, crear
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.preferencias import Preferencias
from tests.test_f2_t08_t10_flujos import _cand, _match, _perfil_dict


def _tamanos(prov):
    return [x["usuario"].count('"oferta_id"') for x in prov.llamadas]


def _correr(n, nota, tam_respuestas, al_tanda=None):
    """`nota(i)` da la nota de la oferta i; `tam_respuestas` los tamaños de las respuestas simuladas."""
    respuestas, desde = [], 1
    for tam in tam_respuestas:
        respuestas.append({"matches": [_match(i, nota=nota(i)) for i in range(desde, desde + tam)]})
        desde += tam
    prov = ProveedorSimulado(respuestas)
    e = crear(proveedor=prov, al_tanda=al_tanda).run({
        "perfil": _perfil_dict(), "preferencias": Preferencias().model_dump(mode="json"),
        "candidatas": [_cand(i) for i in range(1, n + 1)]})
    return prov, e


def test_los_tamanos():
    assert (PRIMERA, TANDA, MAX_PUNTUADAS, MAX_TANDAS) == (10, 30, 150, 6)


def test_la_primera_es_de_10_y_la_siguiente_de_30():
    avances = []
    prov, e = _correr(45, lambda i: 80, [10, 30, 5], al_tanda=lambda n, h, p: avances.append((len(n), h, p)))
    assert _tamanos(prov) == [10, 30, 5]
    assert avances == [(10, 1, 3), (30, 2, 3), (5, 3, 3)]
    assert len(e["recomendaciones"]) == 45 and e["tandas"] == 3


def test_con_10_o_menos_es_una_sola_tanda():
    prov, e = _correr(7, lambda i: 80, [7])
    assert _tamanos(prov) == [7] and e["tandas"] == 1


def test_una_primera_de_10_sin_notas_en_el_rango_no_para_sola():
    # rango por defecto 40-100: la primera deja 10 notas de 10, y la siguiente decide
    prov, e = _correr(60, lambda i: 10 if i <= 10 else 80, [10, 30, 20])
    assert _tamanos(prov) == [10, 30, 20] and len(e["recomendaciones"]) == 60


def test_si_la_segunda_tampoco_deja_ninguna_en_el_rango_para():
    prov, e = _correr(60, lambda i: 10, [10, 30])
    assert len(prov.llamadas) == 2 and e["tandas"] == 2 and e["quedan_sin_puntuar"] == 20


def test_tope_de_150_ofertas_en_seis_tandas():
    prov, e = _correr(200, lambda i: 80, [10, 30, 30, 30, 30, 20])
    assert _tamanos(prov) == [10, 30, 30, 30, 30, 20]
    assert e["tandas"] == MAX_TANDAS and len(e["recomendaciones"]) == 150 and e["quedan_sin_puntuar"] == 50
