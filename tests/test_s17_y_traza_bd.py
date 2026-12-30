"""Spec 017, bloque Y, T29 (RF-17.53 a 17.55, 17.58 y 17.59), con Postgres (en la CI) y proveedor simulado."""
import io
import json
import zipfile
from datetime import datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_f3_t12_t13_bd_worker import (
    APROBADO,
    CARTA,
    CV,
    FELIZ,
    _candidatura,
    _encolar,
    _oferta,
    _perfil_y_cv_base,
    _usuarias,
)

from horma.config import ajustes
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.contacto import Contacto
from horma.web.db import sesion_de, sesion_sistema
from horma.web.queue import worker
from horma.web.repositories import trazas as repo_trazas
from horma.web.services import candidaturas as servicio_candidaturas
from horma.web.services import contacto as servicio_contacto
from horma.web.services import cuenta

pytestmark = pytest.mark.bd

LLAMADAS = 4   # CV, carta, lector-ia y juez
NOMBRE, CORREO, TELEFONO = "Ana Pérez", "ana.perez@correo.es", "+34 612 34 56 78"


@pytest.fixture
def admin_es_a(monkeypatch):
    monkeypatch.setattr(ajustes(), "horma_admins", "google-A")


def _preparar(motor, u, con_contacto=False):
    """Perfil, CV base, oferta, candidatura y su tarea en cola."""
    _perfil_y_cv_base(motor, u)
    if con_contacto:
        servicio_contacto.guardar(motor, u, Contacto(nombre=NOMBRE, correo=CORREO, telefono=TELEFONO))
        with sesion_de(motor, u) as s:
            s.execute(text("update perfiles set cv_maestro = cv_maestro || :x"),
                      {"x": f"\nContacto: {CORREO} · {TELEFONO}\n"})
    cid = _candidatura(motor, u, _oferta(motor))
    _encolar(motor, u, "candidatura", cid)
    return cid


def _trazas(motor_migrador):
    with motor_migrador.connect() as c:
        return c.execute(text("select t.candidatura_id, t.llamada_id, t.entrada, t.salida, l.agente "
                              "from trazas t join llm_llamadas l on l.id = t.llamada_id "
                              "order by t.id")).mappings().all()


def _llamadas(motor_migrador):
    with motor_migrador.connect() as c:
        return c.execute(text("select id, agente, coste, resultado from llm_llamadas order by id")).all()


# --- Qué guarda ----------------------------------------------------------------------------------------
def test_una_candidatura_de_un_administrador_deja_una_traza_por_llamada(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, _ = _usuarias(motor_app)
    cid = _preparar(motor_app, a)
    assert worker.procesar_una(motor_app, ProveedorSimulado(FELIZ)) == "hecha"
    filas, llamadas = _trazas(motor_migrador), _llamadas(motor_migrador)
    assert len(llamadas) == LLAMADAS
    assert [f["llamada_id"] for f in filas] == [ll[0] for ll in llamadas]   # enlazadas a su fila
    assert {f["candidatura_id"] for f in filas} == {cid}
    assert all(f["entrada"] and f["salida"] for f in filas)


def test_la_traza_no_copia_lo_que_ya_esta_en_llm_llamadas(motor_migrador, bd_limpia):
    with motor_migrador.connect() as c:
        columnas = {r[0] for r in c.execute(text(
            "select column_name from information_schema.columns where table_name = 'trazas'"))}
    assert columnas == {"id", "usuaria_id", "candidatura_id", "llamada_id", "entrada", "salida", "creada_en"}


def test_la_misma_candidatura_de_quien_no_es_administrador_no_deja_nada(motor_app, motor_migrador, bd_limpia):
    a, _ = _usuarias(motor_app)   # sin `admin_es_a`: nadie es administrador
    _preparar(motor_app, a)
    assert worker.procesar_una(motor_app, ProveedorSimulado(FELIZ)) == "hecha"
    assert len(_llamadas(motor_migrador)) == LLAMADAS and _trazas(motor_migrador) == []


def test_una_puntuacion_no_deja_traza(motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, _ = _usuarias(motor_app)
    assert worker._candidatura_trazada(motor_app, {"usuaria_id": a, "tipo": "puntuar_una",
                                                    "entidad_id": 1}) is None


def test_releer_y_envio_se_trazan_en_su_candidatura_y_el_resto_de_tipos_no(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, b = _usuarias(motor_app)
    cid = _candidatura(motor_app, a, _oferta(motor_app))
    with sesion_de(motor_app, a) as s:
        envio = s.execute(text("insert into envios (usuaria_id, candidatura_id, origen) "
                               "values (:u, :c, 'por_mi') returning id"), {"u": a, "c": cid}).scalar_one()
    def tarea(tipo, entidad):
        return {"usuaria_id": a, "tipo": tipo, "entidad_id": entidad}
    assert worker._candidatura_trazada(motor_app, tarea("releer", cid)) == cid
    assert worker._candidatura_trazada(motor_app, tarea("envio", envio)) == cid
    assert worker._candidatura_trazada(motor_app, tarea("recomendar", cid)) is None
    assert worker._candidatura_trazada(motor_app, {"usuaria_id": None, "tipo": "candidatura",
                                                    "entidad_id": cid}) is None
    assert worker._candidatura_trazada(motor_app, {"usuaria_id": b, "tipo": "releer",
                                                    "entidad_id": cid}) is None   # no es administradora


def test_una_llamada_que_falla_deja_su_entrada_y_la_salida_nula(
        motor_app, motor_migrador, bd_limpia, admin_es_a, monkeypatch):
    monkeypatch.setattr(ajustes(), "llm_reintentos", 1)
    a, _ = _usuarias(motor_app)
    _preparar(motor_app, a)
    worker.procesar_una(motor_app, ProveedorSimulado([ConnectionError("sin red")]))
    [fila] = _trazas(motor_migrador)
    assert fila["entrada"] and fila["salida"] is None
    assert _llamadas(motor_migrador)[0][3] == "error"


def test_con_un_reintento_de_validacion_hay_una_fila_con_la_ultima_respuesta(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, _ = _usuarias(motor_app)
    _preparar(motor_app, a)
    mala = {"contenido": 7}   # no cumple el esquema: el reintento corrige
    assert worker.procesar_una(motor_app, ProveedorSimulado([mala, CV, CARTA, APROBADO])) == "hecha"
    filas = _trazas(motor_migrador)
    assert len(filas) == LLAMADAS and len(_llamadas(motor_migrador)) == LLAMADAS
    assert json.loads(filas[0]["salida"])["contenido"] == CV["contenido"]


# --- Privacidad ----------------------------------------------------------------------------------------
def test_la_traza_guarda_marcadores_y_no_nombre_correo_ni_telefono(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, _ = _usuarias(motor_app)
    _preparar(motor_app, a, con_contacto=True)
    prov = ProveedorSimulado(FELIZ)
    assert worker.procesar_una(motor_app, prov) == "hecha"
    todo = "\n".join(f["entrada"] + (f["salida"] or "") for f in _trazas(motor_migrador))
    for fuera in (NOMBRE, "Pérez", CORREO, "612 34 56 78"):
        assert fuera not in todo, fuera
    assert "[NOMBRE_1]" in todo or "[CORREO_1]" in todo or "[TELEFONO_1]" in todo
    assert all(NOMBRE not in ll["usuario"] for ll in prov.llamadas)


def test_otro_usuario_no_lee_la_fila_y_la_app_sigue_sin_leer_llm_llamadas(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, b = _usuarias(motor_app)
    cid = _preparar(motor_app, a)
    worker.procesar_una(motor_app, ProveedorSimulado(FELIZ))
    with sesion_de(motor_app, b) as s:
        assert s.execute(text("select count(*) from trazas")).scalar_one() == 0
        assert s.execute(text("select count(*) from traza_de_candidatura(:c)"), {"c": cid}).scalar_one() == 0
    with sesion_de(motor_app, a) as s:
        n = s.execute(text("select count(*) from traza_de_candidatura(:c)"), {"c": cid}).scalar_one()
        assert n == LLAMADAS
    with pytest.raises(DBAPIError), sesion_de(motor_app, a) as s:
        s.execute(text("select * from llm_llamadas"))


# --- Borrar --------------------------------------------------------------------------------------------
def _con_una_traza(motor_app):
    a, b = _usuarias(motor_app)
    cid = _preparar(motor_app, a)
    assert worker.procesar_una(motor_app, ProveedorSimulado(FELIZ)) == "hecha"
    return a, cid


def test_a_los_31_dias_no_esta_y_a_los_29_si(motor_app, motor_migrador, bd_limpia, admin_es_a):
    _con_una_traza(motor_app)
    ahora = datetime.now().astimezone()
    for dias, quedan in ((29, LLAMADAS), (31, 0)):
        with sesion_sistema(motor_app) as s:
            borradas = s.execute(text("select trazas from borrar_vencidos(:a)"),
                                 {"a": ahora + timedelta(days=dias) - timedelta(seconds=5)}).scalar_one()
        assert len(_trazas(motor_migrador)) == quedan and borradas == (0 if quedan else LLAMADAS)


def test_desaparece_al_borrar_la_candidatura(motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, cid = _con_una_traza(motor_app)
    servicio_candidaturas.borrar(motor_app, a, cid)
    assert _trazas(motor_migrador) == []


def test_desaparece_al_borrar_un_cv(motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, _ = _con_una_traza(motor_app)
    with sesion_de(motor_app, a) as s:
        assert repo_trazas.borrar_todas(s) == LLAMADAS
    assert _trazas(motor_migrador) == []


def test_al_eliminar_un_cv_se_borran_las_trazas(motor_app, motor_migrador, bd_limpia, admin_es_a):
    from horma.web.services import cv as servicio_cv
    a, _ = _con_una_traza(motor_app)
    with sesion_de(motor_app, a) as s:
        cv_id = s.execute(text(
            "insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, texto, tamano) "
            "values (:u, 'CV', 'cv.md', 'x/cv.md', 'md', 'fuente', 'Camarera', 8) returning id"),
            {"u": a}).scalar_one()
    assert servicio_cv.eliminar(motor_app, a, cv_id) is not None
    assert _trazas(motor_migrador) == []


def test_desaparece_al_borrar_la_cuenta_y_sale_al_descargar_mis_datos(
        motor_app, motor_migrador, bd_limpia, admin_es_a):
    a, cid = _con_una_traza(motor_app)
    z = zipfile.ZipFile(io.BytesIO(cuenta.descargar(motor_app, a)))
    datos = json.loads(z.read("datos/trazas.json"))
    assert len(datos) == LLAMADAS and {d["candidatura_id"] for d in datos} == {cid}
    cuenta.borrar(motor_app, a)
    assert _trazas(motor_migrador) == []


def test_deshacer_y_rehacer_la_migracion_funciona(bd_migrada, motor_migrador):
    from pathlib import Path

    from alembic import command
    from alembic.config import Config
    cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0075")
    try:
        with motor_migrador.connect() as c:
            assert c.execute(text("select to_regclass('trazas')")).scalar_one() is None
            assert len(c.execute(text("select * from borrar_vencidos(now())")).one()) == 3
    finally:
        command.upgrade(cfg, "head")
    with motor_migrador.connect() as c:
        assert c.execute(text("select to_regclass('trazas')")).scalar_one() == "trazas"
        assert len(c.execute(text("select * from borrar_vencidos(now())")).one()) == 4


# --- No estorba ----------------------------------------------------------------------------------------
def test_si_guardar_la_traza_falla_la_candidatura_sigue_y_el_gasto_queda_una_vez(
        motor_app, motor_migrador, bd_limpia, admin_es_a, monkeypatch):
    def roto(*_a, **_k):
        raise RuntimeError("no hay disco")
    monkeypatch.setattr(repo_trazas, "guardar", roto)
    a, _ = _usuarias(motor_app)
    cid = _preparar(motor_app, a)
    assert worker.procesar_una(motor_app, ProveedorSimulado(FELIZ)) == "hecha"
    with sesion_de(motor_app, a) as s:
        assert s.execute(text("select preparacion from candidaturas where id = :i"),
                         {"i": cid}).scalar_one() == "lista"
    assert _trazas(motor_migrador) == []
    llamadas = _llamadas(motor_migrador)
    assert len(llamadas) == LLAMADAS
    with motor_migrador.connect() as c:
        acumulado = c.execute(text("select coste_acumulado from tareas")).scalar_one()
    assert float(acumulado) == pytest.approx(float(sum(ll[2] for ll in llamadas)))
