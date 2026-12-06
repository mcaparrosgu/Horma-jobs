"""Spec 014 · huella blanda de repetidas (D-247; RF-14.13): empresa + título + municipio, en 30 días. Modelo y
API de lotes simulados: sin red y sin gasto."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import json

import pytest
from sqlalchemy import text

from horma.llm.proveedor import Respuesta
from horma.llm.simulado import ProveedorSimulado
from horma.web.db import sesion_sistema
from horma.web.queue import lotes as tarea
from horma.web.services import ofertas as servicio

pytestmark = [pytest.mark.bd, pytest.mark.lotes]

ANALISIS = {"oferta": {"titulo": "Dependiente", "empresa": "Acme"}, "generica": False, "fraude": False,
            "taxonomia": {"sector": "tecnologia", "familia": "desarrollo_software", "nivel": "junior"}}
MADRID = {"municipio_ine": "28079"}
# arbeitnow (agregador), infojobs (portal), lidl y grifols (directas, con id de ATS)
FUENTES = ("arbeitnow", "infojobs", "lidl", "grifols")


class Lotes:
    def __init__(self):
        self.enviados = []

    def enviar(self, peticiones):
        self.enviados.append(peticiones)
        return f"lote-{len(self.enviados)}"

    def recoger(self, lote_id):
        return {p["id"]: Respuesta(json.dumps(ANALISIS), 1000, 400)
                for p in self.enviados[int(lote_id.split("-")[1]) - 1]}


@pytest.fixture
def activas(motor_app, bd_limpia):
    with sesion_sistema(motor_app) as s:
        s.execute(text("update fuentes set activa=true where nombre = any(:n)"), {"n": list(FUENTES)})


def _entrar(motor, fuente, id_externo, *, titulo="Dependiente", empresa="Acme", lugar=MADRID):
    cabecera = f"{titulo}\nEmpresa: {empresa}\n" if empresa else f"{titulo}\n"
    return servicio.recibir(motor, f"{cabecera}Ubicación: Madrid\n\nAtender la tienda.", fuente=fuente,
                            id_externo=id_externo, lugar=lugar)["id"]


def _fila(motor, oferta_id):
    with sesion_sistema(motor) as s:
        return dict(s.execute(text("select repetida_de, analisis, estado, titulo from ofertas where id=:i"),
                              {"i": oferta_id}).mappings().one())


def _analizar(motor, api):
    tarea.avanzar(motor, api)
    return tarea.avanzar(motor, api, proveedor=ProveedorSimulado([]))


def test_la_copia_de_un_agregador_hereda_el_analisis_sin_llamar_al_modelo(motor_app, activas):
    api = Lotes()
    directa = _entrar(motor_app, "lidl", "a1")
    _analizar(motor_app, api)
    copia = _entrar(motor_app, "arbeitnow", "x9")
    assert _fila(motor_app, copia) == {"repetida_de": directa, "analisis": "hecho", "estado": "procesada",
                                       "titulo": "Dependiente"}
    assert tarea.avanzar(motor_app, api)["enviadas"] == 0 and len(api.enviados) == 1


def test_si_la_directa_aun_no_esta_analizada_la_copia_espera_y_hereda_despues(motor_app, activas):
    api = Lotes()
    directa = _entrar(motor_app, "lidl", "a1")
    copia = _entrar(motor_app, "arbeitnow", "x9")
    fila = _fila(motor_app, copia)
    assert (fila["repetida_de"], fila["analisis"]) == (directa, "pendiente")
    assert tarea.avanzar(motor_app, api)["enviadas"] == 1  # solo la directa va al modelo
    tarea.avanzar(motor_app, api, proveedor=ProveedorSimulado([]))
    assert _fila(motor_app, copia)["analisis"] == "hecho" and len(api.enviados) == 1


def test_si_llega_antes_el_agregador_se_analiza_la_directa_y_la_otra_pasa_a_repetida(motor_app, activas):
    agregador = _entrar(motor_app, "arbeitnow", "x9")
    directa = _entrar(motor_app, "lidl", "a1")
    assert _fila(motor_app, agregador)["repetida_de"] == directa
    assert _fila(motor_app, directa)["repetida_de"] is None


def test_manda_la_directa_sobre_el_portal_y_el_portal_sobre_el_agregador(motor_app, activas):
    agregador = _entrar(motor_app, "arbeitnow", "x9")
    portal = _entrar(motor_app, "infojobs", "p1")
    assert _fila(motor_app, agregador)["repetida_de"] == portal
    assert _fila(motor_app, portal)["repetida_de"] is None
    directa = _entrar(motor_app, "lidl", "a1")
    assert _fila(motor_app, portal)["repetida_de"] == directa
    assert _fila(motor_app, agregador)["repetida_de"] == directa  # lo ya agrupado pasa a la nueva


def test_dos_ofertas_de_la_misma_fuente_no_se_juntan(motor_app, activas):
    a, b = _entrar(motor_app, "arbeitnow", "1"), _entrar(motor_app, "arbeitnow", "2")
    assert _fila(motor_app, a)["repetida_de"] is None and _fila(motor_app, b)["repetida_de"] is None


def test_dos_ofertas_con_ids_de_ats_distintos_no_se_juntan(motor_app, activas):
    a, b = _entrar(motor_app, "lidl", "1"), _entrar(motor_app, "grifols", "2")
    assert _fila(motor_app, a)["repetida_de"] is None and _fila(motor_app, b)["repetida_de"] is None


def test_sin_empresa_no_se_juntan(motor_app, activas):
    a = _entrar(motor_app, "lidl", "1", empresa=None)
    b = _entrar(motor_app, "arbeitnow", "2", empresa=None)
    assert _fila(motor_app, a)["repetida_de"] is None and _fila(motor_app, b)["repetida_de"] is None


def test_otro_municipio_u_otro_puesto_no_se_juntan(motor_app, activas):
    a = _entrar(motor_app, "lidl", "1")
    b = _entrar(motor_app, "arbeitnow", "2", lugar={"municipio_ine": "08019"})
    c = _entrar(motor_app, "infojobs", "3", titulo="Cajero")
    assert [_fila(motor_app, i)["repetida_de"] for i in (a, b, c)] == [None, None, None]


def test_mayusculas_tildes_y_formas_juridicas_no_cuentan(motor_app, activas):
    a = _entrar(motor_app, "lidl", "1", titulo="Dependiente/a (H/M)", empresa="Acme, S.L.")
    b = _entrar(motor_app, "arbeitnow", "2", titulo="DEPENDIENTE/A", empresa="ACME")
    assert _fila(motor_app, b)["repetida_de"] == a


def test_pasados_30_dias_ya_no_se_juntan(motor_app, motor_migrador, activas):
    a = _entrar(motor_app, "lidl", "1")
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set creada_en = now() - interval '31 days'"))
    b = _entrar(motor_app, "arbeitnow", "2")
    assert _fila(motor_app, a)["repetida_de"] is None and _fila(motor_app, b)["repetida_de"] is None
