"""017, T06 (RF-17.20 a 17.23, D-277): la candidatura sin margen, hasta mañana o guardada. Base real; nada
llama al modelo."""
from datetime import timedelta

# ruff: noqa: E501, F811 - nombres largos, SQL en línea y fixtures importadas
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import IdentidadFalsa, _oferta, _perfil, app, archivos, entrar  # noqa: F401

from horma.llm.simulado import ProveedorSimulado
from horma.web.queue import worker
from horma.web.services import candidaturas as servicio

pytestmark = pytest.mark.bd


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


def _lista(app, motor_app, motor_migrador, n=1, sub="google-A"):
    c, h, u = entrar(app, sub)
    _perfil(motor_app, u)
    return c, h, u, [_oferta(motor_app, f"Camarera {i}") for i in range(n)]


def _sin_dia(motor):
    _sql(motor, "update planes set tope_dia_usd = 0 where clave = 'pase'")


def _con_dia(motor):
    _sql(motor, "update planes set tope_dia_usd = 2 where clave = 'pase'")


def _sin_cupo(motor):
    _sql(motor, "update planes set candidaturas_periodo = 0 where clave = 'pase'")


def _pedir(c, h, oferta, **mas):
    return c.post("/api/candidaturas", headers=h, json={"oferta_id": oferta, **mas})


def _filas(motor):
    return [tuple(f) for f in _sql(motor, "select preparacion, espera from candidaturas order by id")]


def _tareas(motor):
    return _sql(motor, "select count(*) from tareas where tipo = 'candidatura'")[0][0]


def _hoy(motor):
    return _sql(motor, "select (now() at time zone 'Europe/Madrid')::date")[0][0]


def test_sin_margen_y_sin_pulsar_nada_da_409_con_fecha_y_no_crea_nada(app, motor_app, motor_migrador):
    c, h, u, (o,) = _lista(app, motor_app, motor_migrador)
    _sin_dia(motor_migrador)
    r = _pedir(c, h, o)
    assert r.status_code == 409
    assert (r.json()["motivo"], r.json()["vuelve"]) == ("dia", str(_hoy(motor_migrador) + timedelta(days=1)))
    assert _filas(motor_migrador) == [] and _tareas(motor_migrador) == 0


def test_preparar_manana_se_prepara_sola_al_volver_el_margen_por_orden_de_llegada(app, motor_app, motor_migrador):
    c, h, u, (una, otra) = _lista(app, motor_app, motor_migrador, 2)
    _sin_dia(motor_migrador)
    r = _pedir(c, h, una, esperar=True)
    assert r.status_code == 202 and r.json()["espera"] == "manana" and r.json()["tarea_id"] is None
    _pedir(c, h, otra, esperar=True)
    assert _filas(motor_migrador) == [("en_espera", "manana")] * 2 and _tareas(motor_migrador) == 0
    assert servicio.preparar_en_espera(motor_app) == 0 and _tareas(motor_migrador) == 0
    _con_dia(motor_migrador)  # «al subir el tope»
    assert servicio.preparar_en_espera(motor_app) == 2
    assert _filas(motor_migrador) == [("en_curso", None)] * 2
    assert [f[0] for f in _sql(motor_migrador, "select entidad_id from tareas order by id")] == \
        [f[0] for f in _sql(motor_migrador, "select id from candidaturas order by id")]


def test_una_manana_que_llega_en_otro_periodo_pasa_a_guardada(app, motor_app, motor_migrador):
    c, h, u, (o,) = _lista(app, motor_app, motor_migrador)
    _sin_dia(motor_migrador)
    _pedir(c, h, o, esperar=True)
    _sql(motor_migrador, "update pases set hasta = now() - interval '1 second'")
    assert servicio.preparar_en_espera(motor_app) == 0
    assert _filas(motor_migrador) == [("en_espera", "guardada")] and _tareas(motor_migrador) == 0


def test_sin_cupo_queda_guardada_y_no_se_prepara_sola_con_otro_pase(app, motor_app, motor_migrador):
    c, h, u, (o,) = _lista(app, motor_app, motor_migrador)
    _sin_cupo(motor_migrador)
    assert _pedir(c, h, o).json()["motivo"] == "cupo"
    assert _pedir(c, h, o, esperar=True).json()["espera"] == "guardada"
    _sql(motor_migrador, "update planes set candidaturas_periodo = 20 where clave = 'pase'")
    _sql(motor_migrador, "update pases set desde = now()")
    assert servicio.preparar_en_espera(motor_app) == 0 and _tareas(motor_migrador) == 0


def test_preparar_una_guardada_y_las_n_hasta_donde_llega(app, motor_app, motor_migrador):
    c, h, u, ids = _lista(app, motor_app, motor_migrador, 3)
    _sin_cupo(motor_migrador)
    primera, *_ = [_pedir(c, h, o, esperar=True).json()["id"] for o in ids]
    r = c.post(f"/api/candidaturas/{primera}/preparar", headers=h)
    assert r.status_code == 409 and r.json()["motivo"] == "cupo" and r.json()["vuelve"]
    _sql(motor_migrador, "update planes set candidaturas_periodo = 2 where clave = 'pase'")
    assert c.post(f"/api/candidaturas/{primera}/preparar").status_code == 403  # sin CSRF
    assert c.post(f"/api/candidaturas/{primera}/preparar", headers=h).status_code == 202
    assert c.post(f"/api/candidaturas/{primera}/preparar", headers=h).status_code == 409  # ya no está guardada
    r = c.post("/api/candidaturas/guardadas/preparar", headers=h)
    assert r.status_code == 200 and (r.json()["preparadas"], r.json()["motivo"]) == (1, "cupo")
    assert _filas(motor_migrador) == [("en_curso", None), ("en_curso", None), ("en_espera", "guardada")]


def test_con_la_oferta_cerrada_no_se_prepara_y_se_cierra(app, motor_app, motor_migrador):
    c, h, u, (una, otra) = _lista(app, motor_app, motor_migrador, 2)
    _sin_dia(motor_migrador)
    _pedir(c, h, una, esperar=True)
    _sin_cupo(motor_migrador)
    guardada = _pedir(c, h, otra, esperar=True).json()["id"]
    _sql(motor_migrador, "update ofertas set cerrada_en = now()")
    _con_dia(motor_migrador)
    texto = "Esta oferta ya no está abierta: no hemos preparado la candidatura."
    assert servicio.preparar_en_espera(motor_app) == 0
    r = c.post(f"/api/candidaturas/{guardada}/preparar", headers=h)
    assert (r.status_code, r.json()["detail"]) == (409, texto)
    assert [tuple(f) for f in _sql(motor_migrador, "select estado, motivo_error, espera from candidaturas "
                                   "order by id")] == [("cerrada", texto, None)] * 2
    assert _tareas(motor_migrador) == 0


def test_quitar_no_gasta_y_otra_usuaria_no_ve_las_suyas(app, motor_app, motor_migrador):
    c, h, u, (o,) = _lista(app, motor_app, motor_migrador)
    _sin_cupo(motor_migrador)
    cid = _pedir(c, h, o, esperar=True).json()["id"]
    otra, hb, _ = entrar(app, "google-B")
    assert otra.post(f"/api/candidaturas/{cid}/preparar", headers=hb).status_code == 404
    assert otra.delete(f"/api/candidaturas/{cid}", headers=hb).status_code == 404
    assert otra.post("/api/candidaturas/guardadas/preparar", headers=hb).json()["preparadas"] == 0
    assert c.delete(f"/api/candidaturas/{cid}", headers=h).status_code == 204
    assert _filas(motor_migrador) == [] and _sql(motor_migrador, "select count(*) from consumo")[0][0] == 0


def test_la_que_empieza_sin_margen_queda_en_espera_sin_llamar_al_modelo(app, motor_app, motor_migrador):
    c, h, u, (o,) = _lista(app, motor_app, motor_migrador)
    assert _pedir(c, h, o).status_code == 202
    _sin_dia(motor_migrador)
    proveedor = ProveedorSimulado([])
    assert worker.procesar_una(motor_app, proveedor) == "hecha"
    assert _filas(motor_migrador) == [("en_espera", "manana")]


def test_las_tareas_sin_margen_no_se_encolan_y_perfil_y_propias_llevan_la_fecha(app, motor_app, motor_migrador):
    c, h, u, _ = _lista(app, motor_app, motor_migrador, 0)
    _sin_dia(motor_migrador)
    manana = str(_hoy(motor_migrador) + timedelta(days=1))
    r = c.post("/ofertas", headers=h, json={"texto": "Buscamos camarera con experiencia en sala. Sueldo 1.300 euros."})
    assert (r.json()["aplazada"], r.json()["vuelve"]) == (True, manana)
    assert c.post("/api/entrevista", headers=h).status_code == 429
    assert _sql(motor_migrador, "select count(*) from tareas")[0][0] == 0
