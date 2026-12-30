"""Spec 017, bloque Y, T29 (RF-17.53 y 17.55): la puerta única entrega, solo si se piden, el texto que recibió
el modelo y el que devolvió, tapados como viajan. Proveedor simulado, 0 USD."""
import json

import pytest
from pydantic import BaseModel

from horma.llm import contexto, gateway, metricas
from horma.llm.simulado import ProveedorSimulado

NOMBRE = "Lucía Fernández Gómez"
CV = f"{NOMBRE}\nCamarera en el Bar Sol\nlucia.f@correo.es · +34 612 34 56 78"


class Entrada(BaseModel):
    cv: str


class Salida(BaseModel):
    resumen: str
    cita: str


def _llamar(respuestas, con_textos: bool, **kw):
    prov = ProveedorSimulado(respuestas)
    with metricas.capturar(con_textos=con_textos) as recogidas, contexto.de_usuaria({"nombre": NOMBRE}):
        try:
            gateway.completar(agente="prueba", prompt="Eres un agente.", entrada=Entrada(cv=CV),
                              esquema_salida=Salida, proveedor=prov, **kw)
        except Exception:  # noqa: BLE001 - los tests de fallo miran lo recogido
            pass
    return recogidas, prov


def test_sin_pedirlos_la_llamada_no_lleva_textos():
    [ll], _ = _llamar([{"resumen": "x", "cita": "y"}], con_textos=False)
    assert ll.textos is None


def test_pedidos_lleva_la_entrada_y_la_salida_tapadas():
    [ll], prov = _llamar([{"resumen": "[NOMBRE_1] es camarera", "cita": "[CORREO_1]"}], con_textos=True)
    entrada, salida = ll.textos
    assert entrada == prov.llamadas[0]["usuario"]       # lo que recibió el modelo, tal cual
    assert json.loads(salida)["resumen"] == "[NOMBRE_1] es camarera"    # sin reponer (RF-17.55)
    for fuera in (NOMBRE, "lucia.f@correo.es", "612"):
        assert fuera not in entrada and fuera not in salida


def test_los_textos_no_salen_en_el_repr_ni_en_el_registro_en_memoria():
    metricas.vaciar()
    [ll], _ = _llamar([{"resumen": "x", "cita": "y"}], con_textos=True)
    assert ll.textos is not None and "textos" not in repr(ll)
    assert all(r.textos is None for r in metricas.registradas())   # RT-06: el registro, sin texto


def test_una_llamada_que_falla_deja_la_entrada_y_la_salida_nula():
    [ll], _ = _llamar([ConnectionError("sin red")] * 3, con_textos=True, dormir=lambda _s: None)
    assert ll.resultado == "error"
    entrada, salida = ll.textos
    assert CV.split("\n")[1] in entrada and salida is None


def test_con_un_reintento_guarda_la_ultima_respuesta():
    [ll], _ = _llamar([{"resumen": "solo uno"}, {"resumen": "dos", "cita": "bien"}], con_textos=True)
    assert ll.resultado == "ok"
    assert json.loads(ll.textos[1]) == {"resumen": "dos", "cita": "bien"}


def test_los_textos_se_piden_por_bloque_y_no_se_heredan():
    with metricas.capturar(con_textos=True):
        with metricas.capturar() as dentro:
            gateway.completar(agente="p", prompt="x", entrada=Entrada(cv="a"), esquema_salida=Salida,
                              proveedor=ProveedorSimulado([{"resumen": "x", "cita": "y"}]))
    assert dentro[0].textos is not None     # alguien, en algún bloque abierto, los pide
    [ll], _ = _llamar([{"resumen": "x", "cita": "y"}], con_textos=False)
    assert ll.textos is None                # cerrado el bloque, la puerta vuelve a no darlos


@pytest.mark.parametrize("pide", [True, False])
def test_la_llamada_es_la_misma_con_o_sin_textos(pide):
    [ll], _ = _llamar([{"resumen": "x", "cita": "y"}], con_textos=pide)
    assert (ll.agente, ll.resultado, ll.tokens_salida > 0) == ("prueba", "ok", True)
