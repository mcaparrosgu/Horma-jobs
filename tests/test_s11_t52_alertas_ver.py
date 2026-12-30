"""Spec 011, T52: las ofertas de alertas pasan los filtros como las del catálogo, no la regla de las añadidas
(RF-11.36e), no se envían solas (RF-11.36f) y se cierran a los 30 días sin volver a llegar."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste  # noqa: F401
from test_s11_envio_g_procesar import escenario  # noqa: F401

from horma.schemas.preferencias import LugarPreferido, Preferencias
from horma.tools.alertas.base import OfertaAlerta
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import matches as repo_matches
from horma.web.repositories import ofertas as repo
from horma.web.repositories import vigencia
from horma.web.services import alertas

pytestmark = pytest.mark.bd

ALERTA = OfertaAlerta("indeed", "Auxiliar administrativa", "Gestiones Ficticias", "Zaragoza",
                      id_externo="0123456789abcdef")
MADRID = LugarPreferido(texto="Madrid", tipo="municipio", codigo="28079")
ZARAGOZA = LugarPreferido(texto="Zaragoza", tipo="municipio", codigo="50297")


@pytest.fixture
def con_alerta(escenario):  # noqa: F811
    motor, u, *_ = escenario
    alertas.guardar(motor, u, [ALERTA])
    with sesion_de(motor, u) as s:
        oferta = s.execute(text("select id from ofertas where alerta_portal is not null")).scalar_one()
    return motor, u, oferta


def candidatas(motor, u, *, con_alertas=True, **prefs) -> list[int]:
    with sesion_de(motor, u) as s:
        consulta = buscar_ofertas(Preferencias(**prefs), alertas=con_alertas)
        return repo_matches.ids_candidatas(s, consulta)


def test_pasa_los_filtros_como_las_del_catalogo(con_alerta):
    motor, u, oferta = con_alerta
    assert oferta in candidatas(motor, u)
    assert oferta in candidatas(motor, u, lugares=[ZARAGOZA], incluir_propias=False)
    assert oferta not in candidatas(motor, u, lugares=[MADRID], incluir_propias=True)
    # sin sector, familia ni nivel, pasa
    assert oferta in candidatas(motor, u, familias=["datos_ia"], sectores=["sanidad"], niveles=["senior"])


def test_no_entra_en_el_envio_ni_en_las_propias(con_alerta):
    motor, u, oferta = con_alerta
    assert oferta not in candidatas(motor, u, con_alertas=False)
    with sesion_de(motor, u) as s:
        assert not repo.hay_propias(s)
        assert repo.propias_sin_nota(s, u, "huella", 30) == []
        assert repo.propias(s, u) == []


def test_la_repetida_del_catalogo_abierta_no_se_ve(con_alerta):
    motor, u, oferta = con_alerta
    with sesion_sistema(motor) as s:
        otra = s.execute(text(
            "insert into ofertas (texto_crudo, estado, analisis, fantasma, fraude) "
            "values ('Oferta', 'procesada', 'hecho', false, false) returning id")).scalar_one()
        s.execute(text("update ofertas set repetida_de = :o where id = :i"), {"o": otra, "i": oferta})
    assert oferta not in candidatas(motor, u) and otra in candidatas(motor, u)
    with sesion_sistema(motor) as s:
        s.execute(text("update ofertas set cerrada_en = now() where id = :i"), {"i": otra})
    assert oferta in candidatas(motor, u)   # al cerrarse la del catálogo, vuelve la suya


def test_a_los_30_dias_se_cierra_y_30_despues_se_borra(con_alerta):
    motor, u, oferta = con_alerta

    def poner(sql: str) -> None:
        with sesion_sistema(motor) as s:
            s.execute(text(f"update ofertas set {sql} where id = :i"), {"i": oferta})

    def pasar() -> None:
        with sesion_sistema(motor) as s:
            vigencia.cerrar_alertas(s)
            vigencia.borrar_cerradas(s)

    pasar()
    with sesion_de(motor, u) as s:
        assert repo.vigencia_para_redactar(s, oferta)["cerrada"] is False
    poner("vigente_hasta = now() - interval '1 hour'")
    with sesion_de(motor, u) as s:
        assert repo.vigencia_para_redactar(s, oferta)["cerrada"] is True
        assert repo.para_original(s, oferta)["cerrada"] is True
    assert oferta not in candidatas(motor, u)
    pasar()
    with sesion_de(motor, u) as s:
        assert s.execute(text("select cerrada_en from ofertas where id = :i"), {"i": oferta}).scalar_one()
    alertas.guardar(motor, u, [ALERTA])   # vuelve a llegar: abierta otra vez
    assert oferta in candidatas(motor, u)
    poner("cerrada_en = now() - interval '31 days'")
    pasar()
    with sesion_de(motor, u) as s:
        assert s.execute(text("select 1 from ofertas where id = :i"), {"i": oferta}).first() is None


def test_con_candidatura_no_se_borra(con_alerta):
    motor, u, oferta = con_alerta
    with sesion_de(motor, u) as s:
        s.execute(text("insert into candidaturas (usuaria_id, oferta_id) values (:u, :o)"),
                  {"u": u, "o": oferta})
    with sesion_sistema(motor) as s:
        s.execute(text("update ofertas set cerrada_en = now() - interval '31 days' where id = :i"),
                  {"i": oferta})
        vigencia.borrar_cerradas(s)
    with sesion_de(motor, u) as s:
        assert s.execute(text("select 1 from ofertas where id = :i"), {"i": oferta}).first()
