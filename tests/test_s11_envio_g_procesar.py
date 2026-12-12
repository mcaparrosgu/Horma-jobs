"""Spec 011, bloque G, T36 y T39: emparejar, guardar lo que casa, limpiar a los 30 días y el buzón callado.
Con correos inventados en una carpeta."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import archivos, entrar  # noqa: F401
from test_s11_envio_b_api import app  # noqa: F401
from test_s11_envio_d_pasos import sin_red, variante  # noqa: F401
from test_s11_envio_g_buzon import ajuste, eml  # noqa: F401
from test_s11_envio_h_tanda import _en_cola

from horma.config import ajustes
from horma.tools.emparejar_correo import Enviado, emparejar
from horma.web.buzon.local import Local
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import correo


def casa(envios, de="rrhh@barluna.test", nombre="", asunto="Tu candidatura", cuerpo=""):
    return emparejar(envios, remitente=de, nombre=nombre, asunto=asunto, cuerpo=cuerpo)


def test_emparejar_por_empresa_puesto_y_remitente():
    luna = [Enviado(2, "Bar Luna S.L.", "Camarera"), Enviado(1, "Bar Luna", "Cocinera")]
    assert casa([luna[0]]) == 2                                          # por el dominio
    assert casa([luna[0]], de="x@gmail.com", nombre="Bar Luna") == 2     # por el nombre
    assert casa(luna) is None                                            # dos y sin puesto: no se adivina
    assert casa(luna, asunto="Puesto de cocinera") == 1
    assert casa(luna, de="boletin@otra.test", asunto="Ofertas", cuerpo="Camarera en Bar Sol") is None
    assert casa([Enviado(3, None, "Camarera")]) is None


@pytest.fixture
def escenario(app, motor_app, variante, ajuste, tmp_path):  # noqa: F811
    """Ana, con un envío ya enviado a «Bar Luna» y su dirección de Horma."""
    c, h, u, [envio] = _en_cola(app, motor_app)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update envios set estado = 'enviada'"))
    direccion = c.get("/api/envio").json()["direccion"]
    return motor_app, u, envio, direccion, Local(str(tmp_path))


def _cuantos(motor, u, tabla):
    with sesion_de(motor, u) as s:
        return s.execute(text(f"select count(*) from {tabla}")).scalar_one()


def _copias(buzon):
    return list((buzon.carpeta / "copias").glob("*.eml"))


@pytest.mark.bd
def test_el_que_casa_se_guarda_con_un_evento_de_correo(escenario):
    motor, u, envio, direccion, buzon = escenario
    (buzon.carpeta / "uno.eml").write_bytes(eml(para=direccion))
    assert correo.recoger(motor, buzon) == 1
    with sesion_de(motor, u) as s:
        guardado = s.execute(text("select envio_id, remitente, etiqueta from correos_entrantes")).one()
        evento = s.execute(text("select tipo, origen, de, a from candidatura_eventos "
                                "where origen = 'correo'")).one()
    assert tuple(guardado) == (envio, "rrhh@barluna.test", None)
    assert evento.tipo == "nota" and evento.de == evento.a   # no cambia el estado
    assert len(_copias(buzon)) == 1


@pytest.mark.bd
def test_el_que_no_casa_no_se_guarda_pero_se_copia(escenario):
    motor, u, _, direccion, buzon = escenario
    (buzon.carpeta / "alerta.eml").write_bytes(
        eml(de="Alertas <alertas@portal.test>", para=direccion, asunto="3 ofertas nuevas", cuerpo="x"))
    correo.recoger(motor, buzon)
    assert _cuantos(motor, u, "correos_entrantes") == 0 and len(_copias(buzon)) == 1


@pytest.mark.bd
def test_el_mismo_correo_por_las_dos_entradas_se_procesa_una_vez(escenario):
    motor, u, _, direccion, buzon = escenario
    crudo = eml(para="nadie@otra.test")
    (buzon.carpeta / "uno.eml").write_bytes(crudo)
    correo.procesar_correo(motor, buzon, "entrada/uno.eml", crudo, destinatarios=(direccion,))  # aviso web
    assert correo.recoger(motor, buzon) == 0
    correo.procesar_correo(motor, buzon, "uno.eml", crudo, destinatarios=(direccion,))
    assert _cuantos(motor, u, "correos_entrantes") == 1 and len(_copias(buzon)) == 1


@pytest.mark.bd
def test_si_la_copia_falla_se_reintenta(escenario, monkeypatch):
    motor, u, _, direccion, buzon = escenario
    (buzon.carpeta / "uno.eml").write_bytes(eml(para=direccion))

    def roto(*a):
        raise OSError("sin red")

    with monkeypatch.context() as m:
        m.setattr(buzon, "copiar", roto)
        assert correo.recoger(motor, buzon) == 0
    assert correo.recoger(motor, buzon) == 1 and len(_copias(buzon)) == 1


@pytest.mark.bd
def test_por_encima_del_limite_se_corta_y_avisa(escenario):
    motor, u, _, direccion, buzon = escenario
    a = ajustes().model_copy(update={"limite_copias_hora": 2})
    for n in range(3):
        (buzon.carpeta / f"{n}.eml").write_bytes(eml(para=direccion, asunto=f"Aviso {n}"))
    correo.recoger(motor, buzon, a=a)
    assert len(_copias(buzon)) == 2
    with sesion_sistema(motor) as s:
        assert s.execute(text("select count(*) from alertas where tipo = 'envio_limite'")).scalar_one() == 1


@pytest.mark.bd
def test_en_modo_prueba_solo_se_copia_a_la_lista_y_una_direccion_ajena_no_hace_nada(escenario, ajuste):  # noqa: F811
    motor, u, _, direccion, buzon = escenario
    ajuste(HORMA_CORREOS_PRUEBA="")
    (buzon.carpeta / "uno.eml").write_bytes(eml(para=direccion))
    (buzon.carpeta / "dos.eml").write_bytes(eml(para="no.existe@hormajobs.com"))
    assert correo.recoger(motor, buzon) == 2
    assert not _copias(buzon) and _cuantos(motor, u, "correos_entrantes") == 1


@pytest.mark.bd
def test_a_los_30_dias_quedan_fecha_y_remitente(escenario):
    motor, u, _, direccion, buzon = escenario
    llegada = datetime.now(UTC)
    (buzon.carpeta / "uno.eml").write_bytes(eml(para=direccion))
    correo.recoger(motor, buzon, ahora=llegada)
    correo.limpiar(motor, llegada + timedelta(days=29))
    consulta = text("select remitente, asunto, cuerpo, recibido_en from correos_entrantes")
    with sesion_de(motor, u) as s:
        assert s.execute(consulta).one().cuerpo
    correo.limpiar(motor, llegada + timedelta(days=31))
    with sesion_de(motor, u) as s:
        f = s.execute(consulta).one()
    assert (f.remitente, f.asunto, f.cuerpo) == ("rrhh@barluna.test", None, None) and f.recibido_en


@pytest.mark.bd
def test_el_buzon_callado_avisa_sin_datos_personales(escenario, ajuste):  # noqa: F811
    motor, _, _, direccion, buzon = escenario
    ahora = datetime.now(UTC)
    consulta = text("select detalle from alertas where tipo = 'envio_buzon'")
    ajuste(HORMA_BUZON="ses")
    correo.limpiar(motor, ahora + timedelta(days=2))
    with sesion_sistema(motor) as s:
        assert s.execute(consulta).all() == []
    correo.limpiar(motor, ahora + timedelta(days=9))
    with sesion_sistema(motor) as s:
        assert [f.detalle for f in s.execute(consulta)] == ["buzón"]
