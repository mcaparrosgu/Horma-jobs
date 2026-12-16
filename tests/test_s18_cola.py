"""Spec 018 · T02 (RF-18.1 a 18.3): `reclamar_tarea()` con una tarea en curso por dueña y la vuelta a la cola de
las que llevan 5 minutos sin latido. Base real."""
# ruff: noqa: E501 - nombres de test largos y datos inventados
import threading

import pytest
from sqlalchemy import text

from horma.web.queue import cola

pytestmark = pytest.mark.bd


def _usuaria(motor, sub):
    with motor.begin() as c:
        return c.execute(text("insert into usuarias (google_sub) values (:s) returning id"), {"s": sub}).scalar_one()


def _tarea(motor, usuaria_id, tipo="perfilar", entidad_id=1, estado="pendiente", latido_hace="0 minutes"):
    with motor.begin() as c:
        return c.execute(text(
            "insert into tareas (usuaria_id, tipo, entidad_id, estado, tope_coste, actualizada_en) "
            "values (:u, :t, :e, :s, 1, now() - cast(:h as interval)) returning id"),
            {"u": usuaria_id, "t": tipo, "e": entidad_id, "s": estado, "h": latido_hace}).scalar_one()


def _oferta_propia(motor, usuaria_id):
    with motor.begin() as c:
        return c.execute(text("insert into ofertas (texto_crudo, usuaria_id) values ('texto', :u) returning id"),
                         {"u": usuaria_id}).scalar_one()


def _estado(motor, tarea_id):
    with motor.begin() as c:
        return tuple(c.execute(text("select estado, intentos from tareas where id=:i"), {"i": tarea_id}).one())


@pytest.mark.usefixtures("bd_limpia")
def test_con_una_en_curso_la_siguiente_de_la_misma_dueña_espera_y_la_de_otra_sale(motor_app, motor_migrador):
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    _tarea(motor_migrador, ana, estado="en_curso")
    de_ana, de_eva = _tarea(motor_migrador, ana), _tarea(motor_migrador, eva)
    assert cola.reclamar(motor_app)["id"] == de_eva
    assert cola.reclamar(motor_app) is None  # la de Ana sigue esperando
    assert _estado(motor_migrador, de_ana) == ("pendiente", 0)


@pytest.mark.usefixtures("bd_limpia")
def test_una_procesar_oferta_propia_cuenta_para_su_dueña(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    oferta = _oferta_propia(motor_migrador, ana)
    _tarea(motor_migrador, ana, estado="en_curso")
    propia = _tarea(motor_migrador, None, tipo="procesar_oferta", entidad_id=oferta)
    assert cola.reclamar(motor_app) is None
    with motor_migrador.begin() as c:
        c.execute(text("update tareas set estado='hecha' where estado='en_curso'"))
    assert cola.reclamar(motor_app)["id"] == propia


@pytest.mark.usefixtures("bd_limpia")
def test_una_en_curso_de_la_propia_oferta_frena_las_otras_de_su_dueña(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    oferta = _oferta_propia(motor_migrador, ana)
    _tarea(motor_migrador, None, tipo="procesar_oferta", entidad_id=oferta, estado="en_curso")
    _tarea(motor_migrador, ana)
    assert cola.reclamar(motor_app) is None


@pytest.mark.usefixtures("bd_limpia")
def test_las_del_catalogo_y_sin_dueña_salen_aunque_haya_otras_en_curso(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    catalogo = _oferta_propia(motor_migrador, None)
    _tarea(motor_migrador, ana, estado="en_curso")
    _tarea(motor_migrador, None, tipo="calificar_fuente", estado="en_curso")
    a, b = (_tarea(motor_migrador, None, tipo="calificar_fuente"),
            _tarea(motor_migrador, None, tipo="procesar_oferta", entidad_id=catalogo))
    assert [cola.reclamar(motor_app)["id"], cola.reclamar(motor_app)["id"]] == [a, b]


@pytest.mark.usefixtures("bd_limpia")
def test_dos_reclamaciones_a_la_vez_nunca_dan_dos_de_la_misma_dueña(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    for _ in range(2):
        _tarea(motor_migrador, ana)
    salida, barrera = [], threading.Barrier(2)

    def reclamar():
        barrera.wait()
        salida.append(cola.reclamar(motor_app))

    hilos = [threading.Thread(target=reclamar) for _ in range(2)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert sorted(t is None for t in salida) == [False, True]


@pytest.mark.usefixtures("bd_limpia")
def test_una_en_curso_sin_latido_desde_hace_6_minutos_vuelve_a_la_cola_y_una_de_4_no(motor_app, motor_migrador):
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    vieja = _tarea(motor_migrador, ana, estado="en_curso", latido_hace="6 minutes")
    reciente = _tarea(motor_migrador, eva, estado="en_curso", latido_hace="4 minutes")
    siguiente_de_eva = _tarea(motor_migrador, eva)
    assert cola.reclamar(motor_app)["id"] == vieja  # vuelve a «pendiente» y se reclama: el intento cuenta
    assert _estado(motor_migrador, vieja) == ("en_curso", 1)
    assert _estado(motor_migrador, reciente) == ("en_curso", 0)
    assert _estado(motor_migrador, siguiente_de_eva) == ("pendiente", 0)


@pytest.mark.usefixtures("bd_limpia")
def test_la_que_ya_agotó_sus_reintentos_sin_latido_queda_en_error_y_no_vuelve_para_siempre(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    t = _tarea(motor_migrador, ana, estado="en_curso", latido_hace="6 minutes")
    with motor_migrador.begin() as c:
        c.execute(text("update tareas set intentos = tope_reintentos where id=:i"), {"i": t})
    assert cola.reclamar(motor_app) is None
    with motor_migrador.begin() as c:
        assert tuple(c.execute(text("select estado, motivo_error is not null from tareas where id=:i"),
                               {"i": t}).one()) == ("error", True)


# --- T03: el latido ---------------------------------------------------------------------------------
@pytest.mark.usefixtures("bd_limpia")
def test_mientras_dura_la_tarea_el_latido_la_mantiene_en_curso_y_al_terminar_se_para(motor_app, motor_migrador):
    import time

    from horma.web.queue.latido import Latido

    ana = _usuaria(motor_migrador, "ana")
    t = _tarea(motor_migrador, ana, estado="en_curso", latido_hace="6 minutes")  # ya pasada de los 5 minutos
    with Latido(motor_app, t, cada=0.05):
        time.sleep(0.4)
        assert cola.reclamar(motor_app) is None  # el latido la salvó: sigue en curso, no vuelve a la cola
    with motor_migrador.begin() as c:
        c.execute(text("update tareas set actualizada_en = now() - interval '6 minutes' where id=:i"), {"i": t})
    time.sleep(0.3)  # parado: ya no late
    assert cola.reclamar(motor_app)["id"] == t


def test_el_hilo_del_latido_se_para_al_salir():
    import threading

    from horma.web.queue.latido import Latido

    class MotorMuerto:
        def begin(self):
            raise RuntimeError("sin base")  # un latido que falla no tumba nada

    with Latido(MotorMuerto(), 1, cada=0.01) as latido:
        pass
    assert not latido._hilo.is_alive() and all(h.name != "latido-1" for h in threading.enumerate())


def test_un_worker_que_arranca_no_devuelve_a_la_cola_las_tareas_en_curso_de_otro():
    import inspect

    from horma.web.queue import worker

    assert "reencolar_interrumpidas" not in inspect.getsource(worker.main)


# --- T04: parada ordenada ---------------------------------------------------------------------------
def test_con_la_orden_de_parar_a_mitad_de_tarea_la_termina_no_reclama_otra_y_sale(monkeypatch):
    import threading

    from horma.web.queue import worker

    for nombre in ("comprobar_vigia", "comprobar_lotes", "comprobar_programadas", "comprobar_alertas",
                   "comprobar_aplazadas"):
        monkeypatch.setattr(worker, nombre, lambda engine, ultima, ahora: ultima)
    parar, hechas = threading.Event(), []

    def procesar(engine):
        hechas.append(1)
        parar.set()  # llega el SIGTERM mientras trabaja
        return "hecha"

    worker.servir(None, parar, procesar)
    assert hechas == [1]


def test_sin_tarea_sale_al_momento(monkeypatch):
    import threading
    import time

    from horma.web.queue import worker

    for nombre in ("comprobar_vigia", "comprobar_lotes", "comprobar_programadas", "comprobar_alertas",
                   "comprobar_aplazadas"):
        monkeypatch.setattr(worker, nombre, lambda engine, ultima, ahora: ultima)
    parar = threading.Event()
    threading.Timer(0.1, parar.set).start()
    t0 = time.monotonic()
    worker.servir(None, parar, lambda engine: None)
    assert time.monotonic() - t0 < 0.9  # no espera el segundo entero


def test_el_compose_de_produccion_da_diez_minutos_para_parar_al_worker():
    import json
    import subprocess
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent
    r = subprocess.run(["docker", "compose", "-f", "docker-compose.yml", "-f", "docker-compose.prod.yml",
                        "config", "--format", "json"], cwd=raiz, capture_output=True, text=True,
                       env={**__import__("os").environ, "HORMA_DOMINIO": "localhost"})
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["services"]["worker"]["stop_grace_period"] == "10m0s"


# --- T05: periódicas una sola vez ---------------------------------------------------------------------
def test_dos_worker_a_la_vez_las_periodicas_corren_una_vez_por_turno(monkeypatch, motor_app):
    import threading
    import time

    from horma.web.queue import worker

    corridas, dentro = [], threading.Event()

    def avanzar(engine, cliente):
        corridas.append(1)
        dentro.set()
        time.sleep(0.4)  # tarda: el otro worker llega mientras tanto

    monkeypatch.setattr(worker.lotes, "avanzar", avanzar)
    monkeypatch.setattr(worker.lotes, "cliente_por_defecto", lambda: object())
    monkeypatch.setattr(worker, "ajustes", lambda: type("A", (), {"horma_ingesta_lotes": True})())
    primero = threading.Thread(target=worker.comprobar_lotes, args=(motor_app, None, 1000.0))
    primero.start()
    dentro.wait(2)
    worker.comprobar_lotes(motor_app, None, 1000.0)  # el segundo worker: salta
    primero.join()
    assert corridas == [1]
    worker.comprobar_lotes(motor_app, None, 1000.0)  # al acabar, el cerrojo se suelta
    assert corridas == [1, 1]


def test_una_periodica_larga_no_deja_entrar_a_otra_igual_pero_si_a_las_demas(motor_app):
    from horma.web.queue import worker

    with worker.periodica(motor_app, "lotes") as a, worker.periodica(motor_app, "lotes") as b, \
            worker.periodica(motor_app, "programadas") as c:
        assert (a, b, c) == (True, False, True)


def test_al_cerrarse_la_conexion_del_que_la_tenia_otro_la_toma(motor_app):
    from horma.web.queue import worker

    c = motor_app.connect()
    assert c.execute(text("select pg_try_advisory_lock(:k)"), {"k": worker.CERROJOS["alertas"]}).scalar_one()
    with worker.periodica(motor_app, "alertas") as libre:
        assert libre is False
    c.close()
    motor_app.dispose()  # el worker muerto: su conexión se cierra de verdad
    with worker.periodica(motor_app, "alertas") as libre:
        assert libre is True


def test_un_fallo_en_alertas_no_impide_aplazadas(monkeypatch, motor_app):
    from horma.web.queue import worker

    hechas = []
    monkeypatch.setattr(worker.alertas, "comprobar", lambda e, a: 1 / 0)
    monkeypatch.setattr(worker.servicio_ofertas, "encolar_propias_aplazadas", lambda e: hechas.append("ofertas"))
    monkeypatch.setattr(worker.servicio_cv, "rehacer_aplazados", lambda e: hechas.append("cv"))
    worker.comprobar_alertas(motor_app, None, 1000.0)
    worker.comprobar_aplazadas(motor_app, None, 1000.0)
    assert hechas == ["ofertas", "cv"]


# --- T06: varios worker en producción ---------------------------------------------------------------------
def _servicios(*ficheros, **entorno):
    import json
    import os
    import subprocess
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent
    orden = ["docker", "compose"] + [x for f in ficheros for x in ("-f", f)] + ["config", "--format", "json"]
    r = subprocess.run(orden, cwd=raiz, capture_output=True, text=True,
                       env={**os.environ, "HORMA_DOMINIO": "localhost", **entorno})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)["services"]


def test_las_conexiones_que_declara_el_compose_de_produccion_quedan_por_debajo_de_100():
    s = _servicios("docker-compose.yml", "docker-compose.prod.yml")
    worker = s["worker"]
    n, grupo = worker["deploy"]["replicas"], int(worker["environment"]["DB_CONEXIONES"])
    api, herramientas = 15, 10  # grupo por defecto de la API; consolas y migraciones
    assert n == 5 and grupo == 3
    assert n * grupo + api + herramientas < 100


def test_en_local_sigue_un_solo_worker():
    s = _servicios("docker-compose.yml")
    assert "deploy" not in s["worker"] and "DB_CONEXIONES" not in s["worker"]["environment"]


def test_el_grupo_de_conexiones_se_fija_con_db_conexiones(monkeypatch):
    from horma.config import ajustes
    from horma.web import db

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:5999/x")
    monkeypatch.setenv("DB_CONEXIONES", "3")
    ajustes.cache_clear()
    db.motor.cache_clear()
    try:
        e = db.motor()
        assert (e.pool.size(), e.pool._max_overflow) == (3, 0)
    finally:
        ajustes.cache_clear()
        db.motor.cache_clear()


# --- T07: /salud/cola --------------------------------------------------------------------------------------
@pytest.fixture
def web(motor_app, bd_limpia, monkeypatch):
    from fastapi.testclient import TestClient

    from horma.web.main import crear_app

    with TestClient(crear_app(engine=motor_app, identidad=None), follow_redirects=False) as c:
        yield c


def _antigua(motor, minutos):
    with motor.begin() as c:
        c.execute(text("update tareas set creada_en = now() - make_interval(mins => :m)"), {"m": minutos})


def test_la_cola_vacia_responde_200(web):
    assert web.get("/salud/cola").status_code == 200


def test_pendiente_de_hace_11_minutos_y_ninguna_en_curso_da_503_sin_datos(web, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    _tarea(motor_migrador, ana)
    _antigua(motor_migrador, 11)
    r = web.get("/salud/cola")  # sin sesión
    assert r.status_code == 503 and r.json() == {"estado": "parada"}
    assert "ana" not in r.text and "perfilar" not in r.text


def test_con_una_en_curso_con_latido_la_cola_sigue_sana_y_una_pendiente_reciente_tambien(web, motor_migrador):
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    _tarea(motor_migrador, ana)
    _antigua(motor_migrador, 11)
    _tarea(motor_migrador, eva, estado="en_curso", latido_hace="1 minute")
    assert web.get("/salud/cola").json() == {"estado": "ok"}
    with motor_migrador.begin() as c:
        c.execute(text("update tareas set estado='hecha' where estado='en_curso'"))
        c.execute(text("update tareas set creada_en = now() - interval '9 minutes'"))
    assert web.get("/salud/cola").status_code == 200


# --- Spec 010 · T81 (RF-10.21 a 10.21c): primero lo que ella espera ---
@pytest.mark.usefixtures("bd_limpia")
def test_con_dueña_antes_que_las_del_sistema_y_como_escribes_detras_de_las_suyas(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    oferta = _tarea(motor_migrador, None, tipo="procesar_oferta", entidad_id=_oferta_catalogo(motor_migrador))
    estilo = _tarea(motor_migrador, ana, tipo="analizar_estilo")
    puntuar = _tarea(motor_migrador, ana, tipo="puntuar_propias")
    salidas = []
    for _ in range(3):
        t = cola.reclamar(motor_app)
        salidas.append(t["id"])
        with motor_migrador.begin() as c:
            c.execute(text("update tareas set estado='hecha' where id=:i"), {"i": t["id"]})
    assert salidas == [puntuar, estilo, oferta]


@pytest.mark.usefixtures("bd_limpia")
def test_como_escribes_conserva_su_turno_si_ella_tiene_una_candidatura_pendiente(motor_app, motor_migrador):
    ana = _usuaria(motor_migrador, "ana")
    estilo = _tarea(motor_migrador, ana, tipo="analizar_estilo")
    _tarea(motor_migrador, ana, tipo="candidatura", entidad_id=7)
    _tarea(motor_migrador, ana, tipo="puntuar_propias")
    assert cola.reclamar(motor_app)["id"] == estilo


@pytest.mark.usefixtures("bd_limpia")
def test_la_candidatura_pendiente_de_otra_no_adelanta_como_escribes(motor_app, motor_migrador):
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    _tarea(motor_migrador, ana, tipo="analizar_estilo")
    _tarea(motor_migrador, eva, tipo="candidatura", entidad_id=7)
    puntuar = _tarea(motor_migrador, ana, tipo="puntuar_propias")
    assert cola.reclamar(motor_app)["id"] == _tarea_de(motor_migrador, "candidatura")
    with motor_migrador.begin() as c:
        c.execute(text("update tareas set estado='hecha' where estado='en_curso'"))
    assert cola.reclamar(motor_app)["id"] == puntuar


@pytest.mark.usefixtures("bd_limpia")
def test_dos_dueñas_a_la_vez_no_se_bloquean_con_el_nuevo_orden(motor_app, motor_migrador):
    ana, eva = _usuaria(motor_migrador, "ana"), _usuaria(motor_migrador, "eva")
    de_ana, de_eva = _tarea(motor_migrador, ana, tipo="puntuar_propias"), _tarea(motor_migrador, eva, tipo="puntuar_propias")
    assert {cola.reclamar(motor_app)["id"], cola.reclamar(motor_app)["id"]} == {de_ana, de_eva}


def _oferta_catalogo(motor):
    with motor.begin() as c:
        return c.execute(text("insert into ofertas (texto_crudo) values ('catálogo') returning id")).scalar_one()


def _tarea_de(motor, tipo):
    with motor.begin() as c:
        return c.execute(text("select id from tareas where tipo = :t"), {"t": tipo}).scalar_one()
