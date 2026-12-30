"""Spec 011, T50 y T51: la alerta que llega al buzón deja sus ofertas, privadas y sin repetir (RF-11.36,
11.36b, 11.36d), y solo se le copia si no saca ninguna (D-308). Con correos inventados en una carpeta."""
import socket
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste, eml  # noqa: F401
from test_s11_envio_g_procesar import _copias, _cuantos, escenario  # noqa: F401
from test_s11_t50_reconocer import ses

from horma.llm import gateway
from horma.web.db import sesion_de
from horma.web.repositories import perfiles
from horma.web.services import correo

pytestmark = pytest.mark.bd

FIXTURE = (Path(__file__).parent / "fixtures" / "alertas" / "indeed.eml").read_bytes()
CON_ID = "0123456789abcdef"


def alerta(direccion: str, dmarc: str = "pass") -> bytes:
    cabecera = f"Authentication-Results: {ses('jobalert.indeed.com', dmarc)}\n".encode()
    return cabecera + FIXTURE.replace(b"prueba@horma.example", direccion.encode())


def llega(motor, buzon, nombre: str, crudo: bytes) -> None:
    (buzon.carpeta / f"{nombre}.eml").write_bytes(crudo)
    correo.recoger(motor, buzon)


def _ofertas(motor, u):
    with sesion_de(motor, u) as s:
        consulta = text("select * from ofertas where alerta_portal is not null order by id")
        return s.execute(consulta).mappings().all()


def test_las_ofertas_quedan_privadas_y_la_alerta_no_se_copia(escenario, monkeypatch):  # noqa: F811
    motor, u, _, direccion, buzon = escenario

    conectar = socket.socket.connect

    def sin_modelo(*a, **k):
        raise AssertionError("una alerta no llama al modelo")

    def solo_local(s, destino):
        assert destino[0] in ("127.0.0.1", "::1", "localhost"), "una alerta no sale a la red"
        return conectar(s, destino)

    monkeypatch.setattr(gateway, "_proveedor_por_defecto", sin_modelo)
    monkeypatch.setattr(socket.socket, "connect", solo_local)
    with sesion_de(motor, u) as s:
        antes = perfiles.preferencias(s)
        tareas = s.execute(text("select count(*) from tareas")).scalar_one()
    llega(motor, buzon, "alerta", alerta(direccion))

    primera, segunda, tercera = _ofertas(motor, u)
    assert {o["usuaria_id"] for o in (primera, segunda, tercera)} == {u}
    assert (primera["alerta_portal"], primera["id_externo"]) == ("indeed", CON_ID)
    assert (primera["titulo"], primera["empresa"]) == ("Auxiliar administrativa", "Gestiones Ficticias")
    assert primera["ubicacion"] == "Zaragoza, Zaragoza provincia"
    assert (primera["municipio_ine"], primera["provincia_ine"], primera["pais"]) == ("50297", "50", "ES")
    assert primera["url"] == f"https://es.indeed.com/viewjob?jk={CON_ID}"
    assert (primera["salario_anual_eur_min"], primera["salario_anual_eur_max"]) == (18000, 20000)
    assert (primera["estado"], primera["analisis"]) == ("procesada", "hecho")
    assert primera["sin_texto_completo"] and primera["recomendable"]
    assert (primera["sector"], primera["familia"], primera["nivel"]) == (None, None, None)
    assert primera["texto_crudo"].startswith("Auxiliar administrativa\nEmpresa: Gestiones Ficticias\n")
    assert (segunda["url"], segunda["modalidad"], segunda["remoto"]) == (None, "remoto", True)
    assert segunda["salario_anual_eur_min"] is None and segunda["salario_publicado"] is None
    assert not _copias(buzon) and _cuantos(motor, u, "correos_entrantes") == 0
    with sesion_de(motor, u + 1000) as s:   # otra cuenta no las ve
        de_alertas = text("select count(*) from ofertas where alerta_portal is not null")
        assert s.execute(de_alertas).scalar_one() == 0
    with sesion_de(motor, u) as s:
        assert perfiles.preferencias(s) == antes
        assert s.execute(text("select count(*) from tareas")).scalar_one() == tareas
        campos = s.execute(text("select campo from origen where entidad = 'oferta' and entidad_id = :i"),
                           {"i": primera["id"]}).scalars().all()
    assert {"titulo", "empresa", "ubicacion", "salario"} <= set(campos)


def test_la_misma_alerta_otra_vez_no_duplica_con_id_ni_sin_el(escenario):  # noqa: F811
    motor, u, _, direccion, buzon = escenario
    llega(motor, buzon, "una", alerta(direccion))
    ids = [o["id"] for o in _ofertas(motor, u)]
    llega(motor, buzon, "otra", alerta(direccion))
    assert [o["id"] for o in _ofertas(motor, u)] == ids and len(ids) == 3
    assert not _copias(buzon)


def test_una_falsificada_no_crea_ofertas_y_se_copia(escenario):  # noqa: F811
    motor, u, _, direccion, buzon = escenario
    llega(motor, buzon, "falsa", alerta(direccion, "fail"))
    assert not _ofertas(motor, u) and len(_copias(buzon)) == 1


@pytest.mark.parametrize("cuerpo", ["Sin ofertas hoy.", ""])
def test_una_alerta_reconocida_sin_ofertas_se_copia(escenario, cuerpo):  # noqa: F811
    motor, u, _, direccion, buzon = escenario
    extra = f"Authentication-Results: {ses('indeed.com')}\r\n"
    llega(motor, buzon, "vacia", eml(de="alerta@indeed.com", para=direccion, asunto="Aviso", cuerpo=cuerpo,
                                     extra=extra))
    assert not _ofertas(motor, u) and len(_copias(buzon)) == 1


def test_un_lector_que_falla_no_pierde_el_correo(escenario, monkeypatch):  # noqa: F811
    motor, u, _, direccion, buzon = escenario

    def roto(mensaje):
        raise ValueError("diseño nuevo del portal")

    monkeypatch.setitem(correo.alertas_empleo.LECTORES, "indeed", roto)
    llega(motor, buzon, "alerta", alerta(direccion))
    assert not _ofertas(motor, u) and len(_copias(buzon)) == 1


def test_con_virus_no_se_lee(escenario):  # noqa: F811
    motor, u, _, direccion, buzon = escenario
    llega(motor, buzon, "mala", b"X-SES-Virus-Verdict: FAIL\n" + alerta(direccion))
    assert not _ofertas(motor, u)
