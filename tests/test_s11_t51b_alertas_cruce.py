"""Spec 011, T51b: si la oferta de una alerta está en el catálogo común, la suya queda como repetida de la del
catálogo (RF-11.36e2, D-307). Por SQL, sin modelo."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste  # noqa: F401
from test_s11_envio_g_procesar import escenario  # noqa: F401

from horma.tools import huella_blanda
from horma.tools.alertas.base import OfertaAlerta
from horma.web.db import sesion_sistema
from horma.web.services import alertas

pytestmark = pytest.mark.bd

JK = "0123456789abcdef"
EN_INDEED = OfertaAlerta("indeed", "Auxiliar administrativa", "Gestiones Ficticias", "Zaragoza",
                         id_externo=JK, enlace=f"https://es.indeed.com/viewjob?jk={JK}")
EN_INFOJOBS = OfertaAlerta("infojobs", "Recepcionista", "Hotel Inventado, S.L.", "Jaca")


def del_catalogo(motor, *, id_externo="x1", url="https://empleo.test/1", huella=None, cerrada=False,
                 dias=0) -> int:
    with sesion_sistema(motor) as s:
        return s.execute(text(
            "insert into ofertas (texto_crudo, estado, analisis, fantasma, fraude, id_externo, url, "
            "huella_blanda, cerrada_en, creada_en) values ('Oferta', 'procesada', 'hecho', false, false, :e, "
            ":u, :h, case when :c then now() end, now() - make_interval(days => :d)) returning id"),
            {"e": id_externo, "u": url, "h": huella, "c": cerrada, "d": dias}).scalar_one()


def la_suya(motor) -> int | None:
    with sesion_sistema(motor) as s:
        return s.execute(text("select repetida_de from ofertas where alerta_portal is not null")).scalar_one()


def clave_de(oferta: OfertaAlerta, municipio: str) -> str:
    return huella_blanda.clave(f"{oferta.titulo}\nEmpresa: {oferta.empresa}", municipio)


def test_casa_por_el_id_y_el_dominio_al_llegar(escenario):  # noqa: F811
    motor, u, *_ = escenario
    del_catalogo(motor, id_externo=JK, url="https://otro.test/viewjob")   # mismo id, otro dominio
    buena = del_catalogo(motor, id_externo=JK, url=f"https://es.indeed.com/viewjob?jk={JK}")
    alertas.guardar(motor, u, [EN_INDEED])
    assert la_suya(motor) == buena


def test_casa_por_la_huella_blanda_en_treinta_dias(escenario):  # noqa: F811
    motor, u, *_ = escenario
    clave = clave_de(EN_INFOJOBS, "22130")
    del_catalogo(motor, huella=clave, dias=31)
    del_catalogo(motor, huella=clave, cerrada=True)
    buena = del_catalogo(motor, huella=clave)
    alertas.guardar(motor, u, [EN_INFOJOBS])
    assert la_suya(motor) == buena


@pytest.mark.parametrize("empresa, lugar", [("", "Jaca"), ("Hotel Inventado", "")])
def test_sin_empresa_o_sin_municipio_no_casa(escenario, empresa, lugar):  # noqa: F811
    motor, u, *_ = escenario
    del_catalogo(motor, huella=clave_de(EN_INFOJOBS, "22130"))
    alertas.guardar(motor, u, [OfertaAlerta("infojobs", "Recepcionista", empresa, lugar)])
    assert la_suya(motor) is None


def test_si_el_catalogo_la_trae_despues_la_cruza_la_tarea(escenario):  # noqa: F811
    motor, u, *_ = escenario
    alertas.guardar(motor, u, [EN_INDEED])
    assert la_suya(motor) is None
    buena = del_catalogo(motor, id_externo=JK, url=f"https://es.indeed.com/viewjob?jk={JK}")
    assert alertas.cruzar(motor) == 1
    assert la_suya(motor) == buena
    assert alertas.cruzar(motor) == 0
