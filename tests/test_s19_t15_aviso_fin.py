"""Spec 019, T15 (RF-19.12): el aviso de tres días antes de acabar un pase comprado, y su baja."""
import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    archivos,  # noqa: F401
    entrar,
)
from test_s19_t10_comprar import (
    ajuste,  # noqa: F401
    app,  # noqa: F401
    compras,
)
from test_s19_t11_confirmar import filas
from test_s19_t12_correo import ANA, con_correo, correos, pagar  # noqa: F401

from horma.web import correo_cobro
from horma.web.queue import worker
from horma.web.services import cobro

pytestmark = [pytest.mark.bd, pytest.mark.usefixtures("sin_pase_de_prueba")]

TRES_DIAS = timedelta(days=3)
MINUTO = timedelta(minutes=1)


@pytest.fixture(autouse=True)
def _clave_de_los_enlaces(ajuste):  # noqa: F811
    """La que firma la baja; en la CI no hay `.env`."""
    ajuste(HORMA_CLAVE_DATOS="x7Gq0mA2y1v0cJ4n9rVdQeSg6mYtB3uKzXpLw8aHf5E=")


def revisar(motor_app, momento):
    worker.comprobar("cobro", motor_app, None, 0.0, reloj=lambda: momento)


def avisos(correos) -> list:  # noqa: F811
    return [c for c in correos if c[1].startswith("Tu pase de Horma acaba")]


def fin_del_pase(motor_migrador):
    return filas(motor_migrador, "select hasta from pases order by hasta desc")[0]["hasta"]


def comprado(app, correos, motor_app, motor_migrador, nombre="ana"):  # noqa: F811
    """Entra, compra un pase y devuelve su sesión y cuándo acaba."""
    c, h, u = entrar(app, nombre)
    con_correo(motor_app, u)
    pagar(app, c, h)
    return c, h, u, fin_del_pase(motor_migrador)


def ruta_de_baja(cuerpo: str) -> str:
    (ficha,) = re.findall(r"https://horma\.ejemplo\.test/aviso#fin-pase=([\w=-]+)", cuerpo)
    return f"/api/avisos/fin-pase/baja?t={ficha}"


def test_sale_una_vez_tres_dias_antes(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    _, _, _, hasta = comprado(app, correos, motor_app, motor_migrador)
    revisar(motor_app, hasta - TRES_DIAS - MINUTO)
    assert avisos(correos) == []
    revisar(motor_app, hasta - TRES_DIAS)
    revisar(motor_app, hasta - timedelta(days=1))
    ((destino, asunto, cuerpo),) = avisos(correos)
    dia = hasta.astimezone(correo_cobro.ZONA)
    meses = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
             "octubre", "noviembre", "diciembre")
    fecha = f"{dia.day} de {meses[dia.month - 1]}"
    baja = cuerpo.split("No quiero estos avisos: ")[1].split("\n")[0]
    assert (destino, asunto) == (ANA, f"Tu pase de Horma acaba el {fecha}")
    assert cuerpo == (
        "Hola:\n\n"
        f"Tu pase acaba el {fecha}. No te cobramos nada más. Si quieres seguir, puedes comprar otro.\n\n"
        "Comprar otro pase: https://horma.ejemplo.test/comprar/pase\n"
        f"No quiero estos avisos: {baja}\n\n"
        "Si tienes dudas, escribe a legal@cobro.test.\n\nHorma\n")
    assert baja.startswith("https://horma.ejemplo.test/aviso#fin-pase=")
    for dato in ("Responsable de Prueba", "00000000T", "Calle Inventada 1"):
        assert dato not in cuerpo
    assert compras(motor_migrador)[0]["aviso_fin_en"]


def test_un_pase_ya_acabado_no_avisa(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    _, _, _, hasta = comprado(app, correos, motor_app, motor_migrador)
    revisar(motor_app, hasta + MINUTO)
    assert avisos(correos) == []


def test_con_otro_pase_detras_solo_avisa_del_ultimo(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    c, h, _, primero = comprado(app, correos, motor_app, motor_migrador)
    pagar(app, c, h)
    ultimo = fin_del_pase(motor_migrador)
    revisar(motor_app, primero - TRES_DIAS)
    assert avisos(correos) == []
    revisar(motor_app, ultimo - TRES_DIAS)
    revisar(motor_app, ultimo - MINUTO)
    assert len(avisos(correos)) == 1


def test_con_un_codigo_detras_no_avisa_y_el_del_codigo_tampoco(app, ajuste, correos, motor_app,  # noqa: F811
                                                               motor_migrador):
    _, _, u, hasta = comprado(app, correos, motor_app, motor_migrador)
    with motor_migrador.begin() as m:
        m.execute(text("insert into pases (usuaria_id, desde, hasta, origen) values "
                       "(:u, :d, :d + interval '30 days', 'codigo')"), {"u": u, "d": hasta})
    revisar(motor_app, hasta - TRES_DIAS)
    revisar(motor_app, hasta + timedelta(days=30) - TRES_DIAS)
    assert avisos(correos) == []


def test_tras_la_baja_no_sale_y_la_baja_no_pide_sesion(app, ajuste, correos, motor_app,  # noqa: F811
                                                       motor_migrador):
    c, h, _, primero = comprado(app, correos, motor_app, motor_migrador)
    revisar(motor_app, primero - TRES_DIAS)
    ((_, _, cuerpo),) = avisos(correos)
    fuera = TestClient(app)
    assert fuera.post(ruta_de_baja(cuerpo)).json() == {
        "mensaje": "Hecho: no te avisaremos cuando se acabe tu pase."}
    assert fuera.post(ruta_de_baja(cuerpo)).status_code == 200   # repetirla no falla
    assert filas(motor_migrador, "select avisos_fin_pase from usuarias")[0]["avisos_fin_pase"] is False
    pagar(app, c, h)
    revisar(motor_app, fin_del_pase(motor_migrador) - TRES_DIAS)
    assert len(avisos(correos)) == 1


def test_un_enlace_manipulado_no_da_de_baja(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    _, _, _, hasta = comprado(app, correos, motor_app, motor_migrador)
    revisar(motor_app, hasta - TRES_DIAS)
    ((_, _, cuerpo),) = avisos(correos)
    ruta = ruta_de_baja(cuerpo)
    mala = ruta[:-12] + ("A" if ruta[-12] != "A" else "B") + ruta[-11:]
    r = TestClient(app).post(mala)
    assert (r.status_code, r.json()) == (400, {"detail": "Este enlace ya no vale."})
    assert filas(motor_migrador, "select avisos_fin_pase from usuarias")[0]["avisos_fin_pase"] is True


def test_si_no_sale_se_reintenta(app, ajuste, correos, motor_app, motor_migrador):  # noqa: F811
    _, _, _, hasta = comprado(app, correos, motor_app, motor_migrador)
    correos.caida = True
    revisar(motor_app, hasta - TRES_DIAS)
    assert compras(motor_migrador)[0]["aviso_fin_en"] is None
    correos.caida = False
    revisar(motor_app, hasta - TRES_DIAS + MINUTO)
    assert len(avisos(correos)) == 1


@pytest.mark.parametrize("variables", [{"HORMA_COBRO_MODO": "apagado"},
                                       {"HORMA_DOMINIO": "", "HORMA_DOMINIO_CORREO": ""}])
def test_sin_poder_comprar_o_sin_enlace_de_baja_no_sale(app, ajuste, correos, motor_app,  # noqa: F811
                                                        motor_migrador, variables):
    _, _, _, hasta = comprado(app, correos, motor_app, motor_migrador)
    ajuste(**variables)
    revisar(motor_app, hasta - TRES_DIAS)
    assert avisos(correos) == [] and compras(motor_migrador)[0]["aviso_fin_en"] is None


def test_si_el_aviso_falla_las_devoluciones_se_reintentan_igual(app, ajuste, motor_app,  # noqa: F811
                                                                monkeypatch):
    llamadas = []

    def rompe(*_):
        raise RuntimeError("sin clave")

    monkeypatch.setattr(cobro, "avisar_fin_de_pase", rompe)
    monkeypatch.setattr(cobro, "reintentar_devoluciones", lambda *_: llamadas.append(1))
    worker.comprobar("cobro", motor_app, None, 0.0)
    assert llamadas == [1]
