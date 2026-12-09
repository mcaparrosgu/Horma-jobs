"""Spec 011, bloque C, T23: «Pendientes de ti» (RF-11.3c, 11.8b, 11.9 y 11.10)."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, _con_correo, app  # noqa: F401
from test_s11_envio_c_datos import _envio, clave  # noqa: F401

from horma.schemas.envio import Pausa, Respuesta
from horma.web.db import sesion_de
from horma.web.services import envios

pytestmark = pytest.mark.bd


def _fila(motor, u):
    with sesion_de(motor, u) as s:
        consulta = text("select estado, origen, pendientes, respuestas from envios")
        return dict(s.execute(consulta).mappings().one())


def _guardadas(motor, u):
    with sesion_de(motor, u) as s:
        return list(s.execute(text("select pregunta, respuesta from respuestas order by id")).tuples())


def _parar(app_, motor, *pausas):
    c, h, u = entrar(app_, "ana")
    _con_correo(motor, u)
    _activar(c, h)
    envio = _envio(c, h, motor, u, "Camarera")
    envios.pausar(motor, u, envio, list(pausas), [Respuesta(campo="n", valor="Lucía", origen="contacto")])
    return c, h, u, f"/api/envio/pendientes/{envio}"


def test_respondida_se_guarda_solo_con_su_ok_y_el_envio_sigue(app, motor_app, clave):  # noqa: F811
    c, h, u, ruta = _parar(
        app, motor_app, Pausa(campo="a", etiqueta="¿Tienes coche?", motivo="pregunta"),
        Pausa(campo="b", etiqueta="¿Turno?", motivo="pregunta", tipo="seleccion",
              opciones=["Mañana", "Tarde"]),
        Pausa(campo="c", etiqueta="Consiento el boletín", motivo="consentimiento", tipo="casilla"),
        Pausa(campo="d", etiqueta="Nacionalidad", motivo="dato"))
    [parado] = c.get("/api/envio/pendientes").json()
    assert parado["titulo"] == "Camarera" and len(parado["pendientes"]) == 4

    assert c.post(ruta, json={"campo": "a", "valor": "Sí", "guardar": True}, headers=h).status_code == 204
    assert c.post(ruta, json={"campo": "b", "valor": "Noche"}, headers=h).status_code == 422
    assert c.post(ruta, json={"campo": "b", "valor": "Tarde"}, headers=h).status_code == 204
    assert _guardadas(motor_app, u) == [("¿Tienes coche?", "Sí")]   # la otra, sin su OK, no
    assert _fila(motor_app, u)["estado"] == "pendiente_de_ti"
    assert c.post(ruta, json={"campo": "c", "valor": "x"}, headers=h).status_code == 204
    assert c.post(ruta, json={"campo": "d", "valor": "española"}, headers=h).status_code == 204

    fila = _fila(motor_app, u)
    assert (fila["estado"], fila["pendientes"]) == ("preparando", [])
    assert [(r["campo"], r["valor"]) for r in fila["respuestas"]] == [
        ("n", "Lucía"), ("a", "Sí"), ("b", "Tarde"), ("c", "marcada")]   # el dato, solo cifrado
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from datos_envio")).scalar_one() == 1
    assert c.get("/api/envio/pendientes").json() == []


def test_enviala_igual_y_descartala(app, motor_app):  # noqa: F811
    eliminatorio = Pausa(campo="e", etiqueta="Carné de conducir", motivo="eliminatorio")
    c, h, u, ruta = _parar(app, motor_app, eliminatorio)
    assert c.post(ruta, json={"campo": "e", "valor": "Sí"}, headers=h).status_code == 422
    assert c.post(f"{ruta}/decidir", json={"accion": "igual"}, headers=h).status_code == 204
    fila = _fila(motor_app, u)
    assert (fila["estado"], fila["origen"], fila["pendientes"]) == ("en_tanda", "igual", [])
    assert c.post(f"{ruta}/decidir", json={"accion": "descartar"}, headers=h).status_code == 404

    delicada = Pausa(campo="x", etiqueta="x", motivo="delicada")
    envios.pausar(motor_app, u, int(ruta.rsplit("/", 1)[1]), [delicada], [])
    assert c.post(f"{ruta}/decidir", json={"accion": "igual"}, headers=h).status_code == 422
    assert c.post(f"{ruta}/decidir", json={"accion": "descartar"}, headers=h).status_code == 204
    assert _fila(motor_app, u)["estado"] == "cancelada"


def test_otra_usuaria_no_ve_ni_resuelve(app, motor_app):  # noqa: F811
    _, _, _, ruta = _parar(app, motor_app, Pausa(campo="a", etiqueta="¿Coche?", motivo="pregunta"))
    otra, h, _ = entrar(app, "bea")
    assert otra.get("/api/envio/pendientes").json() == []
    assert otra.post(ruta, json={"campo": "a", "valor": "Sí"}, headers=h).status_code == 404
