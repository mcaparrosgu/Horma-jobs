"""Spec 011, T55 (RF-11.36h): una alerta reconocida de la que no sale ninguna oferta avisa a la
administradora sin datos personales, y pasadas las ofertas de alerta de un día, las demás se descartan y se
avisa."""
# ruff: noqa: F811 - fixtures importadas
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste, eml  # noqa: F401
from test_s11_envio_g_procesar import _copias, escenario  # noqa: F401
from test_s11_t50_reconocer import ses
from test_s11_t51_alertas_guardar import llega

from horma.config import ajustes
from horma.tools.alertas.base import OfertaAlerta
from horma.web import alertas as avisos
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import alertas

pytestmark = pytest.mark.bd


def _avisos(motor, tipo):
    with sesion_sistema(motor) as s:
        return s.execute(text("select valor, umbral, detalle from alertas where tipo = :t"),
                         {"t": tipo}).all()


def _de_alertas(motor, u):
    with sesion_de(motor, u) as s:
        return s.execute(text("select titulo from ofertas where alerta_portal is not null order by id")
                         ).scalars().all()


def _oferta(n):
    return OfertaAlerta("indeed", f"Puesto {n}", "Gestiones Ficticias", "Zaragoza", id_externo=f"{n:016x}")


def test_una_alerta_sin_ofertas_avisa_sin_datos_personales(escenario):
    motor, u, _, direccion, buzon = escenario
    extra = f"Authentication-Results: {ses('indeed.com')}\r\n"
    llega(motor, buzon, "vacia", eml(de="alerta@indeed.com", para=direccion, asunto="Aviso",
                                     cuerpo="Sin ofertas hoy.", extra=extra))
    ((valor, _, detalle),) = _avisos(motor, "alerta_sin_ofertas")
    assert detalle == "indeed" and valor > 0 and len(_copias(buzon)) == 1
    enviados = []
    a = ajustes().model_copy(update={"smtp_host": "h", "alertas_correo": "admin@example.org"})
    avisos.comprobar(motor, a, enviar=lambda asunto, cuerpo, _a: enviados.append(asunto + cuerpo))
    (correo,) = [c for c in enviados if "sin ofertas" in c]
    assert "indeed" in correo and direccion not in correo and "Sin ofertas hoy" not in correo


def test_una_alerta_con_ofertas_no_avisa(escenario):
    motor, u, _, _, _ = escenario
    alertas.guardar(motor, u, [_oferta(1)])
    assert not _avisos(motor, "alerta_sin_ofertas") and not _avisos(motor, "alerta_tope")


def test_pasado_el_tope_del_dia_las_nuevas_se_descartan_y_se_avisa(escenario):
    motor, u, _, _, _ = escenario
    alertas.guardar(motor, u, [_oferta(1), _oferta(2), _oferta(3)], tope=2)
    assert _de_alertas(motor, u) == ["Puesto 1", "Puesto 2"]
    assert _avisos(motor, "alerta_tope") == [(1, 2, "indeed")]
    with sesion_sistema(motor) as s:
        s.execute(text("update ofertas set cerrada_en = now() where alerta_portal is not null"))
    alertas.guardar(motor, u, [_oferta(2), _oferta(4)], tope=2)   # la que ya tenía se renueva
    assert _de_alertas(motor, u) == ["Puesto 1", "Puesto 2"]
    with sesion_de(motor, u) as s:
        cerrada = s.execute(text("select cerrada_en from ofertas where titulo = 'Puesto 2'")).scalar_one()
    assert cerrada is None
    assert len(_avisos(motor, "alerta_tope")) == 1   # uno por portal y día


def test_el_tope_es_de_cada_dia(escenario):
    motor, u, _, _, _ = escenario
    alertas.guardar(motor, u, [_oferta(1)], tope=1)
    with sesion_sistema(motor) as s:
        s.execute(text("update ofertas set creada_en = now() - interval '2 days' "
                       "where alerta_portal is not null"))
    alertas.guardar(motor, u, [_oferta(2)], tope=1)
    assert _de_alertas(motor, u) == ["Puesto 1", "Puesto 2"] and not _avisos(motor, "alerta_tope")


def test_el_tope_de_fabrica_es_200():
    assert ajustes().limite_alertas_dia == 200
