"""Spec 010 · T83 (RF-10.23): las tareas periódicas del `worker` salen de una sola lista, con sus tiempos y cerrojos."""
# ruff: noqa: E501 - nombres de test largos
import contextlib
import threading
from dataclasses import replace

import pytest

from horma.web.queue import worker


def _con(monkeypatch, hacer_de: dict, **cada):
    """La lista real, con lo que hace cada una sustituido por una función de prueba y sin cerrojo."""
    lista = tuple(replace(p, hacer=hacer_de.get(p.nombre, lambda e, r: None),
                          cada=(lambda s=cada[p.nombre]: s) if p.nombre in cada else p.cada)
                  for p in worker.PERIODICAS)
    monkeypatch.setattr(worker, "_POR_NOMBRE", {p.nombre: p for p in lista})
    monkeypatch.setattr(worker, "periodica", lambda *_: contextlib.nullcontext(True))


def test_la_lista_tiene_las_catorce_con_su_cerrojo_y_sus_tiempos(monkeypatch):
    assert [p.nombre for p in worker.PERIODICAS] == [
        "plazos", "bajas", "inactividad", "vigia", "lotes", "programadas", "alertas", "aplazadas", "envios",
        "buzon", "correos_vencidos", "cobro", "correo_ofertas", "barrido_lotes"]
    assert len(set(worker.CERROJOS.values())) == 14   # cada una, el suyo
    monkeypatch.setenv("ALERTA_INTERVALO_MIN", "7")
    worker.ajustes.cache_clear()
    try:
        cada = {p.nombre: p.cada() for p in worker.PERIODICAS}
    finally:
        worker.ajustes.cache_clear()
    assert cada == {"plazos": 86400, "bajas": 86400, "inactividad": 86400, "vigia": 3600, "lotes": 300,
                    "programadas": 300, "alertas": 420, "aplazadas": 420, "envios": 60, "buzon": 300,
                    "correos_vencidos": 86400, "cobro": 300, "correo_ofertas": 300, "barrido_lotes": 86400}


@pytest.mark.parametrize("nombre,segundos", [("plazos", 86400), ("vigia", 3600), ("lotes", 300), ("envios", 60),
                                            ("buzon", 300), ("correos_vencidos", 86400)])
def test_cada_una_corre_a_su_tiempo_con_reloj_simulado(monkeypatch, nombre, segundos):
    veces = []
    _con(monkeypatch, {nombre: lambda e, r: veces.append(1)}, **{nombre: segundos})
    ultima = worker.comprobar(nombre, None, None, 1000.0)
    assert worker.comprobar(nombre, None, ultima, 1000.0 + segundos - 1) == ultima and len(veces) == 1
    assert worker.comprobar(nombre, None, ultima, 1000.0 + segundos) == 1000.0 + segundos and len(veces) == 2


def test_las_diarias_reciben_el_reloj_que_se_les_pasa(monkeypatch):
    from datetime import UTC, datetime

    vistas = []
    _con(monkeypatch, {"bajas": lambda e, r: vistas.append(r())})
    ahora = datetime(2026, 12, 16, tzinfo=UTC)
    worker.comprobar("bajas", None, None, 0.0, reloj=lambda: ahora)
    assert vistas == [ahora]


def test_si_una_falla_las_demas_siguen_y_se_reintenta_en_su_siguiente_turno(monkeypatch):
    hechas = []

    def rota(e, r):
        hechas.append("rota")
        raise RuntimeError("fallo")

    _con(monkeypatch, {"plazos": rota, "bajas": lambda e, r: hechas.append("bajas"),
                       "envios": lambda e, r: hechas.append("envios")}, plazos=10, bajas=10, envios=10)
    parar, vueltas = threading.Event(), []

    def procesar(engine):
        vueltas.append(1)
        if len(vueltas) == 2:
            parar.set()
        return "hecha"

    ahora = iter([0.0] * 14 + [10.0] * 14)   # primera vuelta en 0 s; la segunda, cuando les toca otra vez
    monkeypatch.setattr(worker.time, "monotonic", lambda: next(ahora))
    worker.servir(None, parar, procesar)   # no lanza: el fallo no para el worker
    assert hechas == ["rota", "bajas", "envios", "rota", "bajas", "envios"]


def test_el_fallo_se_registra_con_el_tipo_y_sin_datos(monkeypatch, caplog):
    def rota(e, r):
        raise ValueError("texto de una usuaria")

    _con(monkeypatch, {"buzon": rota})
    assert worker.comprobar("buzon", None, None, 5.0) == 5.0
    assert "No se pudo leer el buzón (ValueError)" in caplog.text and "usuaria" not in caplog.text


@pytest.mark.bd
@pytest.mark.usefixtures("bd_limpia")
def test_con_dos_worker_cada_una_corre_en_uno_solo(monkeypatch, motor_app):
    corrieron = []
    lista = tuple(replace(p, hacer=lambda e, r, n=p.nombre: corrieron.append(n)) for p in worker.PERIODICAS)
    monkeypatch.setattr(worker, "_POR_NOMBRE", {p.nombre: p for p in lista})
    for p in worker.PERIODICAS:
        with worker.periodica(motor_app, p.nombre) as otro_worker:
            assert otro_worker is True
            assert worker.comprobar(p.nombre, motor_app, None, 0.0) == 0.0   # el cerrojo está cogido: salta
    assert corrieron == []
    for p in worker.PERIODICAS:
        worker.comprobar(p.nombre, motor_app, None, 0.0)
    assert sorted(corrieron) == sorted(worker.CERROJOS)   # y suelto, corren las catorce
