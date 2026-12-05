"""T51 (RF-1.7, D-228): el código decide los cuatro resultados: no apta, a permiso, sin copiar y apta."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from test_f1_t10_t15_api_ingesta import ajustes_prueba  # noqa: F401

from horma.flows.calificar_fuente import crear
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.fuente import CalificacionFuente
from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo


def calificar(permite=None, copiar=False, limita=False, condiciones=True, robots=""):
    prov = ProveedorSimulado([{"son_condiciones": condiciones, "permite_uso_automatizado": permite,
                               "prohibe_copiar": copiar, "limita_uso": limita,
                               "requiere_clave": False, "motivos": ["m"]}])
    e = crear(proveedor=prov, descargador=lambda u: pytest.fail(u)).run(
        {"url": "https://portal.test/", "condiciones": "Términos de uso.", "robots": robots})
    return CalificacionFuente.model_validate(e["calificacion"])


@pytest.mark.parametrize("entrada,resultado", [
    ({}, "apta"),
    ({"copiar": True}, "sin_copiar"),                              # solo «prohibido reproducir»
    ({"limita": True}, "a_permiso"),                               # «no comercial»
    ({"limita": True, "copiar": True}, "a_permiso"),
    ({"limita": True, "permite": True}, "a_permiso"),              # API abierta, pero no comercial
    ({"permite": False}, "no_apta"),                               # minería de datos
    ({"permite": False, "limita": True}, "no_apta"),
    ({"limita": True, "robots": "User-agent: *\nDisallow: /"}, "no_apta"),
    ({"limita": True, "condiciones": False}, "pendiente"),         # lo leído no son las condiciones
])
def test_cada_combinacion_da_su_resultado(entrada, resultado):
    c = calificar(**entrada)
    assert c.resultado == resultado
    assert c.apta is (resultado in ("apta", "sin_copiar"))


@pytest.mark.bd
def test_limita_uso_se_guarda(motor_app):
    with sesion_sistema(motor_app) as s:
        cid = repo.crear_calificacion(s, "https://portal.test/", "portal.test")
        repo.guardar_calificacion(s, cid, calificar(limita=True))
        c = repo.calificacion(s, cid)
    assert c["limita_uso"] is True and c["apta"] is False
