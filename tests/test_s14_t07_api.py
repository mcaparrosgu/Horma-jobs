"""Spec 014 · T03, T06 y T07 en la API: solo fuentes aptas, «no apta» con motivo y estado incremental."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import subprocess

import httpx
import pytest
from ingesta_falsa import ApiFalsa, Web
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures
    activar,
    ajustes_prueba,
    app,
    bearer,
    cliente,
    crear_clave,
    entrar,
)

from horma import ingesta
from horma.schemas.fuente import Fuente
from horma.web.db import sesion_sistema
from horma.web.services import ingesta as servicio

pytestmark = pytest.mark.bd


def _lista(request):
    return httpx.Response(200, json={"data": [{"slug": "a", "title": "Dev", "location": "Madrid", "url": "https://x.es/a",
                                          "description": "Python"}]}, headers={"ETag": '"v1"'})


def _web(robots=None):
    return Web({"www.arbeitnow.com/robots.txt": robots, "www.arbeitnow.com/api/job-board-api": _lista})


def _fuente(motor):
    with sesion_sistema(motor) as s:
        return dict(s.execute(text("select activa, estado, motivo_estado, estado_incremental from fuentes "
                                   "where nombre='arbeitnow'")).mappings().one())


def test_sin_calificacion_apta_no_se_pide(cliente, motor_app):
    activar(motor_app)
    with sesion_sistema(motor_app) as s:
        s.execute(text("insert into calificaciones_fuente (url, dominio, estado, apta) values "
                       "('https://www.arbeitnow.com', 'arbeitnow.com', 'hecha', false)"))
    with pytest.raises(servicio.Conflicto):
        servicio.empezar_ejecucion(motor_app, "arbeitnow", 5)


def test_una_pendiente_de_una_fuente_que_deja_de_ser_apta_se_cierra_sin_pedirse(cliente, motor_app):
    fid = activar(motor_app)
    servicio.pedir_ejecucion(motor_app, fid, 5)
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=false where id=:i"), {"i": fid})
    assert servicio.reclamar_ejecucion(motor_app) is None
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select estado from ejecuciones_ingesta")).scalar_one() == "error"


def test_se_guarda_el_estado_incremental_y_las_ofertas_conocidas(cliente, motor_app):
    activar(motor_app)
    api = ingesta.ClienteApi("", crear_clave(cliente), http=cliente)
    ingesta.ingestar_fuente(api, "arbeitnow", 5, _web().http())
    previo = api.conocidas("arbeitnow")
    assert list(previo["ofertas"]) == ["a"] and previo["estado_incremental"] == {"etag": '"v1"'}
    assert _fuente(motor_app)["estado_incremental"] == {"etag": '"v1"'}


def test_un_veto_deja_la_fuente_no_apta_con_motivo_hasta_que_se_reactiva(cliente, motor_app):
    fid = activar(motor_app)
    api = ingesta.ClienteApi("", crear_clave(cliente), http=cliente)
    r = ingesta.ingestar_fuente(api, "arbeitnow", 5, _web("User-agent: *\nDisallow: /").http())
    assert r["estado"] == "error"
    f = _fuente(motor_app)
    assert (f["activa"], f["estado"]) == (False, "no_apta") and "robots.txt" in f["motivo_estado"]
    h = entrar(cliente)
    fila = next(x for x in cliente.get("/api/ingesta/resumen").json()["fuentes"] if x["id"] == fid)
    datos = {k: fila[k] for k in Fuente.model_fields} | {"activa": True}
    assert cliente.put(f"/api/fuentes/{fid}", json=datos, headers=h).status_code == 200
    f = _fuente(motor_app)
    assert (f["estado"], f["motivo_estado"]) == ("activa", None)


def test_cambiar_la_url_olvida_el_estado_incremental(cliente, motor_app):
    fid = activar(motor_app)
    api = ingesta.ClienteApi("", crear_clave(cliente), http=cliente)
    api.guardar_estado("arbeitnow", {"etag": '"v1"'})
    h = entrar(cliente)
    fila = next(x for x in cliente.get("/api/ingesta/resumen").json()["fuentes"] if x["id"] == fid)
    datos = {k: fila[k] for k in Fuente.model_fields}
    cliente.put(f"/api/fuentes/{fid}", json=datos, headers=h)
    assert _fuente(motor_app)["estado_incremental"] == {"etag": '"v1"'}
    cliente.put(f"/api/fuentes/{fid}", json=datos | {"url": "https://www.arbeitnow.com/otra"}, headers=h)
    assert _fuente(motor_app)["estado_incremental"] == {}


def test_las_rutas_del_ingestor_exigen_su_clave(cliente):
    clave = crear_clave(cliente, "ofertas")
    for metodo, ruta in (("GET", "conocidas"), ("PUT", "estado"), ("POST", "parar")):
        r = cliente.request(metodo, f"/api/ingesta/fuentes/arbeitnow/{ruta}", headers=bearer(clave), json={})
        assert r.status_code in (401, 403), ruta


@pytest.mark.parametrize("fallo", [1, subprocess.TimeoutExpired("x", 1)])
def test_la_pasada_va_en_un_subproceso_y_si_se_cae_la_ejecucion_se_cierra(monkeypatch, fallo):
    lanzado = []

    def correr(orden, **kw):
        lanzado.append((orden, kw["input"]))
        if isinstance(fallo, Exception):
            raise fallo
        return subprocess.CompletedProcess(orden, fallo)

    monkeypatch.setattr(subprocess, "run", correr)
    api = ApiFalsa()
    ingesta.en_subproceso(api, {"ejecucion": {"id": 7}, "fuente": {}})
    assert lanzado[0][0][1:] == ["-m", "horma.ingesta"] and '"id": 7' in lanzado[0][1]
    assert api.cierres[0]["motivo"]
