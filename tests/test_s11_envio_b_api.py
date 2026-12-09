"""011, parte 2, bloque B (T11, T14, T15 y T17): la regla de envío por la API, sin enviar nada."""
import json

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    _candidatura,
    _oferta,
    _perfil,
    archivos,  # noqa: F401
    entrar,
)

from horma.tools.normalizar_titulo import normalizar_titulo
from horma.web import legal
from horma.web.db import sesion_de, sesion_sistema
from horma.web.main import crear_app

pytestmark = pytest.mark.bd
V = legal.VERSION_ENVIO


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _con_correo(motor, u):
    with sesion_de(motor, u) as s:
        s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
                  {"c": json.dumps({"nombre": "Lucía Ramos", "correo": "lucia@ejemplo.test"}), "u": u})


def _preferencias(c, h, **cambios):
    base = c.get("/api/preferencias").json()
    assert c.put("/api/preferencias", json={**base, **cambios}, headers=h).status_code == 200


def _activar(c, h, **cambios):
    datos = {"version": V, "encender": True, "compatibilidad_minima": 75, "tope_diario": 3,
             "reutilizar": [], "puestos": [], **cambios}
    return c.post("/api/envio/activar", json=datos, headers=h)


def test_de_fabrica_esta_apagado(app):
    c, _, _ = entrar(app, "ana")
    e = c.get("/api/envio").json()
    assert (e["activo"], e["consentido"]) == (False, False)
    assert (e["compatibilidad_minima"], e["tope_diario"]) == (75, 3)
    assert e["modo"] == "prueba" and e["direccion"] is None and e["guardar_datos"] is False


def test_sin_correo_no_se_activa(app):
    c, h, _ = entrar(app, "ana")
    r = _activar(c, h)
    assert r.status_code == 409 and "correo" in r.json()["detail"]
    assert c.get("/api/envio").json()["consentido"] is False


def test_sin_consentimiento_el_interruptor_no_enciende(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert c.put("/api/envio/interruptor", json={"activo": True}, headers=h).status_code == 409
    assert c.post("/api/envio/candidaturas/1", headers=h).status_code == 409


def test_activar_guarda_el_texto_que_vio_y_una_direccion_que_no_cambia(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert _activar(c, h, version="1999-01-01").status_code == 409   # otro texto
    assert _activar(c, h).status_code == 204
    e = c.get("/api/envio").json()
    assert e["activo"] and e["consentido"] and e["direccion"].startswith("lucia.ramo")
    with sesion_de(motor_app, u) as s:
        texto = s.execute(text("select texto from consentimientos where tipo = 'envio'")).scalar_one()
    assert "no se puede deshacer" in texto and "75" in texto
    assert _activar(c, h).status_code == 204
    assert c.get("/api/envio").json()["direccion"] == e["direccion"]


def test_enviala_por_mi_no_enciende_la_regla(app, motor_app):   # D-310
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert _activar(c, h, encender=False).status_code == 204
    e = c.get("/api/envio").json()
    assert e["consentido"] and not e["activo"]


def test_cambiar_la_busqueda_no_cambia_la_copia_hasta_el_si(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    madrid = {"texto": "Remoto", "tipo": "remoto", "codigo": None}
    _preferencias(c, h, lugares=[madrid])
    _activar(c, h)
    _preferencias(c, h, lugares=[], excluidos=["comercial"])
    assert c.get("/api/envio").json()["filtros_cambiados"] is True
    with sesion_de(motor_app, u) as s:
        copia = s.execute(text("select filtros from envio_usuaria")).scalar_one()
    assert copia["lugares"] == [madrid] and copia["excluidos"] == []
    assert c.post("/api/envio/filtros", headers=h).status_code == 204
    assert c.get("/api/envio").json()["filtros_cambiados"] is False


def test_puestos_de_envio(app, motor_app):
    c, h, _ = entrar(app, "ana")
    with sesion_de(motor_app, 1) as s:
        s.execute(text("insert into preferencias (usuaria_id, puestos, puestos_sugeridos) values (1, :p, "
                       "cast(:s as jsonb)) on conflict (usuaria_id) do update set puestos = :p, "
                       "puestos_sugeridos = cast(:s as jsonb)"),
                  {"p": ["Recepcionista"], "s": json.dumps(
                      [{"titulo": "Camarera", "dato": "x", "nivel": 1},
                       {"titulo": "Dependienta", "dato": "y", "nivel": 2}])})

    def puestos():
        return {p["puesto"]: p["activo"] for p in c.get("/api/envio").json()["puestos"]}

    assert puestos() == {"Camarera": True, "Dependienta": False, "Recepcionista": False}
    assert c.put("/api/envio/puestos", json={"puesto": "Dependienta", "activo": True},
                 headers=h).status_code == 204
    assert c.delete("/api/envio/puestos", params={"puesto": "Camarera"}, headers=h).status_code == 204
    assert puestos() == {"Dependienta": True, "Recepcionista": False}   # lo eliminado no vuelve


def test_nunca_reutilizar_desmarca_las_otras(app):
    c, h, _ = entrar(app, "ana")
    c.put("/api/envio/ajustes", json={"reutilizar": ["misma", "parecida"]}, headers=h)
    assert c.get("/api/envio").json()["reutilizar"] == ["misma", "parecida"]
    c.put("/api/envio/ajustes", json={"reutilizar": ["misma", "nunca"], "hora": "09:15", "dias": [5, 1],
                                      "tope_diario": 10}, headers=h)
    e = c.get("/api/envio").json()
    assert (e["reutilizar"], e["hora"], e["dias"], e["tope_diario"]) == (["nunca"], "09:15", [1, 5], 10)
    assert c.put("/api/envio/ajustes", json={"tope_diario": 11}, headers=h).status_code == 422


def test_guardar_para_otros_envios_pide_consentimiento_y_apagarlo_borra(app, motor_app):
    c, h, u = entrar(app, "ana")
    url = "/api/envio/guardar-datos"
    assert c.put(url, json={"activo": True}, headers=h).status_code == 409
    assert c.put(url, json={"activo": True, "version": V}, headers=h).status_code == 204
    with sesion_de(motor_app, u) as s:
        s.execute(text("insert into datos_envio (usuaria_id, tipo, valor) values (:u, 'nacionalidad', 'x')"),
                  {"u": u})
    assert c.put(url, json={"activo": False}, headers=h).status_code == 204
    assert c.get("/api/envio").json()["guardar_datos"] is False
    assert c.get("/api/cuenta/consentimientos").json() == []
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from datos_envio")).scalar_one() == 0


def test_permiso_de_trabajo_con_consentimiento_y_vaciarlo_lo_borra(app):
    c, h, _ = entrar(app, "ana")
    paises = {"ES": {"puedo": True, "patrocinio": False}}
    assert c.put("/api/envio/permiso", json={"paises": paises}, headers=h).status_code == 409
    assert c.put("/api/envio/permiso", json={"paises": paises, "version": V}, headers=h).status_code == 204
    assert c.get("/api/envio").json()["permiso_trabajo"] == paises
    assert c.put("/api/envio/permiso", json={"paises": {}}, headers=h).status_code == 204
    assert c.get("/api/envio").json()["permiso_trabajo"] == {}
    assert c.get("/api/cuenta/consentimientos").json() == []


def test_retirar_el_consentimiento_apaga_el_envio(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _activar(c, h)
    [dado] = c.get("/api/cuenta/consentimientos").json()
    assert c.post(f"/api/cuenta/consentimientos/{dado['id']}/retirar", headers=h).status_code == 204
    e = c.get("/api/envio").json()
    assert not e["activo"] and not e["consentido"]


def test_una_usuaria_no_ve_la_regla_ni_los_puestos_de_otra(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _activar(c, h)
    _, _, otra = entrar(app, "bea")
    with sesion_de(motor_app, otra) as s:
        for tabla in ("envio_usuaria", "puestos_envio", "envios", "datos_envio"):
            assert s.execute(text(f"select count(*) from {tabla}")).scalar_one() == 0


def _catalogo(motor, titulo, empresa, url, nota, u, **extra):
    """Una oferta del catálogo con su nota para `u`."""
    with sesion_sistema(motor) as s:
        i = s.execute(text(
            "insert into ofertas (texto_crudo, estado, titulo, titulo_norm, empresa, url, fantasma, fraude) "
            "values ('t', 'procesada', :t, :n, :e, :url, false, false) returning id"),
            {"t": titulo, "n": normalizar_titulo(titulo), "e": empresa, "url": url}).scalar_one()
    with sesion_de(motor, u) as s:
        s.execute(text("insert into matches (usuaria_id, oferta_id, perfil_version, nota, condiciones) "
                       "values (:u, :o, 1, :n, 'alto')"), {"u": u, "o": i, "n": nota})
    return i


def test_que_entraria_hoy(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    _perfil(motor_app, u)
    _preferencias(c, h, puestos=["Camarera"])
    portal = "https://bar.teamtailor.com/jobs/"
    si = _catalogo(motor_app, "Camarera de sala", "Bar Uno", portal + "1", 90, u)
    _catalogo(motor_app, "Camarera de barra", "Bar Dos", portal + "2", 60, u)          # nota baja
    _catalogo(motor_app, "Camarera de eventos", "Bar Tres", "https://example.com/3", 90, u)   # sin canal
    ya = _catalogo(motor_app, "Camarera de noche", "Bar Cuatro", portal + "4", 90, u)
    _candidatura(motor_app, u, ya)                                                     # ya tiene candidatura

    assert c.get("/api/envio/entran").json()["ofertas"] == []   # sin puestos de envío activos
    _activar(c, h, puestos=["Camarera"])
    assert [o["id"] for o in c.get("/api/envio/entran").json()["ofertas"]] == [si]
    assert len(c.get("/api/envio/entran", params={"minimo": 50}).json()["ofertas"]) == 2


def test_enviala_por_mi_deja_el_envio_preparando_y_parar_todo_lo_cancela(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    cid = _candidatura(motor_app, u, _oferta(motor_app))
    _activar(c, h, encender=False)
    url = f"/api/envio/candidaturas/{cid}"
    assert c.post(url, headers=h).status_code == 204
    assert c.post(url, headers=h).status_code == 204   # no duplica
    assert c.post("/api/envio/candidaturas/999999", headers=h).status_code == 404

    def estados():
        with sesion_de(motor_app, u) as s:
            return list(s.execute(text("select estado from envios")).scalars())

    assert estados() == ["preparando"]
    assert c.post("/api/envio/parar", headers=h).status_code == 204
    assert estados() == ["cancelada"]


def test_descargar_mis_datos_con_ajustes_de_envio(app, motor_app):
    c, h, u = entrar(app, "ana")
    _con_correo(motor_app, u)
    assert _activar(c, h).status_code == 204
    assert c.get("/api/cuenta/descarga").status_code == 200   # la hora del envío no es una fecha
