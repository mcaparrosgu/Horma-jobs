"""021, T10: «Avísame cuando se pueda comprar», la parte del servidor (RF-21.48, 21.49, 21.51 a 21.53 y
21.55 a 21.57). SES con un doble y solo direcciones `.test`: no sale ningún correo."""
import logging
import re
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from horma import config
from horma.web import correo_usuaria
from horma.web.buzon.ses import Ses
from horma.web.canales.guardia import EnvioBloqueado, exigir_correo
from horma.web.db import sesion_de, sesion_sistema
from horma.web.routers import correo as ruta_correo
from horma.web.services import avisame

pytestmark = pytest.mark.bd

ORIGEN = {"Origin": "http://testserver"}
CORREO = "ana@ejemplo.test"
SIN_SITIO = "Ahora mismo no podemos apuntarte. Prueba mañana."
BORRADO = "Hecho. Hemos borrado tu correo y no te escribiremos."


class SesDoble:
    def __init__(self):
        self.enviados = []
        self.falla = False

    def send_email(self, **k):
        if self.falla:
            raise RuntimeError("sin red")
        self.enviados.append(message_from_bytes(k["Content"]["Raw"]["Data"], policy=policy.default))


@pytest.fixture
def ajuste(monkeypatch):
    def poner(**variables):
        for k, v in variables.items():
            monkeypatch.setenv(k, v)
        config.ajustes.cache_clear()

    poner(HORMA_AVISAME="true", HORMA_ENVIO_MODO="prueba", HORMA_CORREOS_PRUEBA="", HORMA_BUZON="ses",
          SMTP_HOST="", HORMA_DOMINIO="", HORMA_CLAVE_DATOS="x7Gq0mA2y1v0cJ4n9rVdQeSg6mYtB3uKzXpLw8aHf5E=")
    yield poner
    config.ajustes.cache_clear()


@pytest.fixture
def salida(monkeypatch):
    doble = SesDoble()
    monkeypatch.setattr(Ses, "de_ajustes", classmethod(lambda cls, a: cls(None, doble, "cubo")))
    return doble


@pytest.fixture
def tablas(motor_migrador):
    with motor_migrador.begin() as c:
        c.execute(text("TRUNCATE avisos_venta, avisos_venta_dias, alertas RESTART IDENTITY"))
    return motor_migrador


@pytest.fixture
def web(ajuste, salida, tablas, motor_app):
    from horma.web.main import crear_app

    with TestClient(crear_app(engine=motor_app), headers=ORIGEN) as c:
        yield c


def _pedir(web, correo=CORREO, plan="pase", **mas):
    return web.post("/api/avisame", json={"correo": correo, "plan": plan, "consentimiento": True} | mas)


def _fichas(mensaje) -> dict:
    """Los dos enlaces del correo: {«confirmar»: ficha, «borrar»: ficha}."""
    return dict(re.findall(r"/aviso#(confirmar|borrar)=([\w=-]+)", mensaje.get_content()))


def _filas(motor) -> list:
    with motor.connect() as c:
        return c.execute(text("select * from avisos_venta order by id")).mappings().all()


def _cuenta(motor, plan="pase") -> tuple:
    with motor.connect() as c:
        r = c.execute(text("select coalesce(sum(clics),0), coalesce(sum(correos),0), "
                           "coalesce(sum(confirmados),0) from avisos_venta_dias where plan=:p"),
                      {"p": plan}).one()
    return tuple(int(x) for x in r)


def _alta(web, salida, correo=CORREO, plan="pase") -> str:
    assert _pedir(web, correo, plan).status_code == 200
    ficha = _fichas(salida.enviados[-1])["confirmar"]
    assert web.post("/api/avisame/confirmar", json={"token": ficha}).status_code == 200
    return ficha


# --- Interruptor y origen ----------------------------------------------------------------------------------
def test_apagado_de_fabrica_y_las_rutas_responden_404(web, ajuste):
    assert config.Ajustes.model_fields["horma_avisame"].default is False
    ajuste(HORMA_AVISAME="false")
    assert web.get("/api/avisame").status_code == 404
    for ruta in ("/api/avisame", "/api/avisame/clic", "/api/avisame/confirmar"):
        assert web.post(ruta, json={}).status_code == 404


def test_encendido_da_el_consentimiento_y_su_version(web):
    r = web.get("/api/avisame").json()
    assert r["texto"].startswith("Quiero que Horma me escriba una vez") and r["version"]


@pytest.mark.parametrize("cabeceras", [{"Origin": "https://otra.test"}, {"Origin": "null"}, {"Origin": ""},
                                       {"Origin": "http://testserver", "Sec-Fetch-Site": "cross-site"}])
def test_otro_origen_se_rechaza(web, salida, tablas, cabeceras):
    for ruta, cuerpo in (("/api/avisame", {"correo": CORREO, "plan": "pase", "consentimiento": True}),
                         ("/api/avisame/clic", {"plan": "pase"}), ("/api/avisame/confirmar", {"token": "x"}),
                         ("/api/avisame/baja", {"token": "x"})):
        assert web.post(ruta, json=cuerpo, headers=cabeceras).status_code == 403
    assert salida.enviados == [] and _cuenta(tablas) == (0, 0, 0)


# --- Clics y petición --------------------------------------------------------------------------------------
def test_cada_clic_suma_uno_por_plan_y_dia(web, tablas):
    for plan in ("pase", "pase", "paquete"):
        assert web.post("/api/avisame/clic", json={"plan": plan}).status_code == 204
    assert (_cuenta(tablas, "pase")[0], _cuenta(tablas, "paquete")[0]) == (2, 1)
    assert web.post("/api/avisame/clic", json={"plan": "otro"}).status_code == 422


@pytest.mark.parametrize("cuerpo", [{"consentimiento": False}, {"correo": "sin-arroba"},
                                    {"correo": "a@b.test\nBcc: c@d.test"}, {"plan": "otro"}])
def test_sin_casilla_o_con_datos_malos_no_se_envia_nada(web, salida, cuerpo):
    assert _pedir(web, **cuerpo).status_code == 422
    assert salida.enviados == []


def test_pedir_manda_la_confirmacion_y_no_guarda_la_direccion(web, salida, tablas, caplog):
    caplog.set_level(logging.DEBUG)
    r = _pedir(web)
    assert r.json()["mensaje"] == "Te hemos enviado un correo. Ábrelo y confirma para que te avisemos."
    (m,) = salida.enviados
    assert m["To"] == CORREO and m["Subject"] == "Confirma que quieres que te avisemos"
    assert m["From"].addresses[0].addr_spec == "avisos@hormajobs.com"
    cuerpo = m.get_content()
    assert "el pase de 30 días" in cuerpo and "https://hormajobs.com/privacidad" in cuerpo
    assert set(_fichas(m)) == {"confirmar", "borrar"} and CORREO not in cuerpo
    assert _filas(tablas) == [] and _cuenta(tablas) == (0, 1, 0)
    with tablas.connect() as c:
        for t in c.execute(text("select tablename from pg_tables where schemaname='public'")).scalars():
            assert not c.execute(text(f'select count(*) from "{t}" x where x::text like :c'),
                                 {"c": f"%{CORREO}%"}).scalar_one(), t
    assert CORREO not in caplog.text


def test_si_no_sale_el_correo_no_se_cuenta_y_se_puede_reintentar(web, salida, tablas):
    salida.falla = True
    r = _pedir(web)
    assert (r.status_code, r.json()["detail"]) == (503, SIN_SITIO)
    assert _cuenta(tablas) == (0, 0, 0)
    salida.falla = False
    assert _pedir(web).status_code == 200 and len(salida.enviados) == 1


# --- Alta --------------------------------------------------------------------------------------------------
def test_confirmar_guarda_cifrado_una_fila_por_correo(web, salida, tablas):
    ficha = _alta(web, salida)
    assert web.post("/api/avisame/confirmar", json={"token": ficha}).status_code == 200
    (fila,) = _filas(tablas)
    assert CORREO.encode() not in bytes(fila["correo_cifrado"]) and CORREO not in fila["correo_huella"]
    version = web.get("/api/avisame").json()["version"]
    assert (fila["plan"], fila["version_consentimiento"]) == ("pase", version)
    assert fila["confirmado_en"] and _cuenta(tablas) == (0, 1, 1)
    # La misma dirección, con mayúsculas y para el otro plan: se pone al día, no se repite.
    otra = avisame.crear_ficha("confirmar", CORREO.upper(), "paquete")
    assert web.post("/api/avisame/confirmar", json={"token": otra}).status_code == 200
    (fila,) = _filas(tablas)
    assert fila["plan"] == "paquete"


def test_una_ficha_caducada_manipulada_o_de_otro_uso_se_rechaza(web, salida, tablas):
    hace = datetime.now(UTC) - timedelta(hours=48, minutes=1)
    caducada = avisame.crear_ficha("confirmar", CORREO, "pase", ahora=hace)
    buena = avisame.crear_ficha("confirmar", CORREO, "pase")
    manipulada = buena[:20] + ("A" if buena[20] != "A" else "B") + buena[21:]
    de_baja = avisame.crear_ficha("borrar", CORREO, "pase")
    for ficha in (caducada, manipulada, de_baja, "basura", ""):
        assert web.post("/api/avisame/confirmar", json={"token": ficha}).status_code == 400, ficha
    assert web.post("/api/avisame/baja", json={"token": buena}).status_code == 400
    assert _filas(tablas) == []


# --- Baja, rebote y plazo ----------------------------------------------------------------------------------
def test_la_baja_no_caduca_borra_y_responde_igual_si_no_estaba(web, salida, tablas):
    _alta(web, salida)
    vieja = avisame.crear_ficha("borrar", CORREO, "pase", ahora=datetime.now(UTC) - timedelta(days=400))
    primera = web.post("/api/avisame/baja", json={"token": vieja})
    assert primera.json()["mensaje"] == BORRADO
    assert _filas(tablas) == []
    segunda = web.post("/api/avisame/baja", json={"token": _fichas(salida.enviados[0])["borrar"]})
    assert (segunda.status_code, segunda.json()) == (200, primera.json())


@pytest.mark.parametrize("aviso", [
    {"notificationType": "Bounce", "bounce": {"bouncedRecipients": [{"emailAddress": "ANA@ejemplo.test"}]}},
    {"eventType": "Complaint", "complaint": {"complainedRecipients": [{"emailAddress": "ana@ejemplo.test"}]}},
])
def test_un_rebote_o_una_queja_borran(web, salida, tablas, motor_app, aviso):
    _alta(web, salida)
    _alta(web, salida, "bea@ejemplo.test")
    ruta_correo._notificacion(motor_app, config.ajustes(), aviso)
    assert len(_filas(tablas)) == 1


def test_a_los_seis_meses_y_un_dia_no_queda(web, salida, tablas, motor_app):
    _alta(web, salida)
    with tablas.begin() as c:
        c.execute(text("update avisos_venta set confirmado_en = '2027-01-10 12:00+00'"))
    avisame.borrar_vencidos(motor_app, datetime(2027, 7, 9, tzinfo=UTC))
    assert len(_filas(tablas)) == 1
    avisame.borrar_vencidos(motor_app, datetime(2027, 7, 11, 12, 1, tzinfo=UTC))
    assert _filas(tablas) == [] and _cuenta(tablas) == (0, 1, 1)   # los números se quedan


def test_la_tarea_diaria_de_plazos_borra_los_vencidos(web, salida, tablas, motor_app):
    from horma.web.queue import worker

    _alta(web, salida)
    worker._plazos(motor_app, lambda: datetime.now(UTC) + timedelta(days=200))
    assert _filas(tablas) == []


def test_apagado_la_baja_sigue_y_tambien_el_borrado_por_rebote_y_por_plazo(web, salida, tablas, motor_app,
                                                                        ajuste):
    for correo in (CORREO, "bea@ejemplo.test", "eva@ejemplo.test"):
        _alta(web, salida, correo)
    ficha = _fichas(salida.enviados[0])["borrar"]
    ajuste(HORMA_AVISAME="false")
    r = web.post("/api/avisame/baja", json={"token": ficha})
    assert (r.status_code, r.json()["mensaje"]) == (200, BORRADO)
    assert web.post("/api/avisame/baja", json={"token": "basura"}).status_code == 400
    assert web.post("/api/avisame/baja", json={"token": ficha},
                    headers={"Origin": "https://otra.test"}).status_code == 403
    assert len(_filas(tablas)) == 2
    rebote = {"bouncedRecipients": [{"emailAddress": "bea@ejemplo.test"}]}
    ruta_correo._notificacion(motor_app, config.ajustes(), {"notificationType": "Bounce", "bounce": rebote})
    assert len(_filas(tablas)) == 1
    avisame.borrar_vencidos(motor_app, datetime.now(UTC) + timedelta(days=200))
    assert _filas(tablas) == []


# --- Topes -------------------------------------------------------------------------------------------------
def test_cinco_peticiones_por_hora_y_por_ip(web, salida):
    for n in range(5):
        assert _pedir(web, f"a{n}@ejemplo.test").status_code == 200
    assert _pedir(web, "a9@ejemplo.test").status_code == 429
    assert len(salida.enviados) == 5


def test_una_direccion_recibe_uno_al_dia_sin_decirlo(web, salida, tablas):
    primera, segunda = _pedir(web), _pedir(web, CORREO.upper(), "paquete")
    assert (segunda.status_code, segunda.json()) == (200, primera.json())
    assert len(salida.enviados) == 1 and _cuenta(tablas, "paquete")[1] == 0


def test_con_cien_en_el_dia_deja_de_enviar_y_avisa(web, salida, tablas):
    with tablas.begin() as c:
        c.execute(text("insert into avisos_venta_dias (dia, plan, correos) values "
                       "((now() at time zone 'Europe/Madrid')::date, 'paquete', 100)"))
    for correo in (CORREO, "bea@ejemplo.test"):
        r = _pedir(web, correo)
        assert (r.status_code, r.json()["detail"]) == (503, SIN_SITIO)
    assert salida.enviados == []
    with tablas.connect() as c:
        assert c.execute(text("select tipo from alertas")).scalars().all() == ["envio_avisame"]


# --- RT-20 -------------------------------------------------------------------------------------------------
def test_en_modo_prueba_salen_estos_dos_correos_y_ningun_otro(web, salida, tablas, motor_app, ajuste):
    _alta(web, salida)
    ajuste(HORMA_COBRO_MODO="real")
    (fila,) = _filas(tablas)
    assert avisame.escribir_al_confirmado(motor_app, fila["id"])
    aviso = salida.enviados[-1]
    assert aviso["To"] == CORREO and aviso["Subject"] == "Ya se puede comprar en Horma"
    assert "12,99 €" in aviso.get_content() and set(_fichas(aviso)) == {"borrar"}
    assert not avisame.escribir_al_confirmado(motor_app, fila["id"] + 1)   # solo a confirmados
    with pytest.raises(EnvioBloqueado):
        exigir_correo(CORREO)
    assert not correo_usuaria.enviar(CORREO, "Otro", "Otro texto")
    assert len(salida.enviados) == 2


def test_apagado_no_sale_ningun_correo_de_la_excepcion(web, salida, tablas, motor_app, ajuste):
    """La confirmación, solo con «Avísame» encendido; el aviso de venta, solo con el cobro en real."""
    _alta(web, salida)
    for modo in ("apagado", "prueba"):
        ajuste(HORMA_COBRO_MODO=modo)
        assert not avisame.escribir_al_confirmado(motor_app, _filas(tablas)[0]["id"])
    ajuste(HORMA_AVISAME="false")
    assert not correo_usuaria.enviar_de_avisame("bea@ejemplo.test", "a", "b", config.ajustes())
    assert len(salida.enviados) == 1


# --- Avisar a quien lo pidió (T12, RF-21.54) ---------------------------------------------------------------
@pytest.fixture
def admin(ajuste, salida, tablas, motor_app):
    from test_f1_t10_t15_api_ingesta import ADMIN, IdentidadFalsa

    from horma.web.main import crear_app

    ajuste(HORMA_ADMINS=ADMIN)
    with TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), headers=ORIGEN,
                    follow_redirects=False) as c:
        yield c


def _abrir_venta(admin, salida, ajuste, *correos) -> dict:
    """Deja confirmados esos correos, apaga «Avísame» y enciende el cobro real. Devuelve la cabecera CSRF."""
    from test_f1_t10_t15_api_ingesta import entrar

    for correo in correos:
        _alta(admin, salida, correo)
    salida.enviados.clear()
    ajuste(HORMA_AVISAME="false", HORMA_COBRO_MODO="real")
    return entrar(admin)


def _avisados(salida) -> list:
    assert {m["Subject"] for m in salida.enviados} <= {"Ya se puede comprar en Horma"}
    return [m["To"] for m in salida.enviados]


def _venta(admin) -> dict:
    return admin.get("/api/costes").json()["avisame_venta"]


@pytest.mark.parametrize("modo", ["apagado", "prueba"])
def test_sin_la_venta_abierta_no_se_avisa(admin, salida, tablas, ajuste, modo):
    cabeceras = _abrir_venta(admin, salida, ajuste, CORREO)
    ajuste(HORMA_COBRO_MODO=modo)
    r = admin.post("/api/costes/avisar-venta", headers=cabeceras)
    assert r.status_code == 409 and r.json()["detail"].startswith("Todavía no se vende")
    assert salida.enviados == [] and len(_filas(tablas)) == 1
    assert _venta(admin) == {"abierta": False, "por_avisar": 1, "sin_salir": 0}


def test_avisa_una_vez_a_cada_uno_borra_la_fila_y_deja_los_numeros(admin, salida, tablas, ajuste):
    cabeceras = _abrir_venta(admin, salida, ajuste, CORREO, "bea@ejemplo.test")
    assert _venta(admin) == {"abierta": True, "por_avisar": 2, "sin_salir": 0}
    r = admin.post("/api/costes/avisar-venta", headers=cabeceras)
    assert (r.status_code, r.json()) == (202, {"a_enviar": 2})
    assert sorted(_avisados(salida)) == [CORREO, "bea@ejemplo.test"]
    assert _filas(tablas) == [] and _cuenta(tablas) == (0, 2, 2)
    assert admin.post("/api/costes/avisar-venta", headers=cabeceras).json() == {"a_enviar": 0}
    assert len(salida.enviados) == 2


def test_dos_pulsaciones_a_la_vez_un_correo_por_persona(admin, salida, tablas, ajuste, motor_app,
                                                        monkeypatch):
    _abrir_venta(admin, salida, ajuste, CORREO, "bea@ejemplo.test", "eva@ejemplo.test")
    enviar, dentro = salida.send_email, []

    def con_otra_pulsacion(**k):
        if not dentro:            # con el primer correo a medio salir, llega la segunda pulsación
            dentro.append(True)
            avisame.avisar_venta(motor_app)
        enviar(**k)

    monkeypatch.setattr(salida, "send_email", con_otra_pulsacion)
    avisame.avisar_venta(motor_app)
    assert sorted(_avisados(salida)) == [CORREO, "bea@ejemplo.test", "eva@ejemplo.test"]
    assert _filas(tablas) == []


@pytest.mark.parametrize("corte", [RuntimeError("sin red"), KeyboardInterrupt()])
def test_un_corte_a_medias_no_repite(admin, salida, tablas, ajuste, motor_app, monkeypatch, corte):
    """Si el envío falla o el proceso muere, esa fila no se reintenta; las demás salen al volver a pulsar."""
    cabeceras = _abrir_venta(admin, salida, ajuste, CORREO, "bea@ejemplo.test", "eva@ejemplo.test")
    enviar = salida.send_email

    def cortado(**k):
        if "bea@" in str(message_from_bytes(k["Content"]["Raw"]["Data"], policy=policy.default)["To"]):
            raise corte
        enviar(**k)

    monkeypatch.setattr(salida, "send_email", cortado)
    if isinstance(corte, KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            avisame.avisar_venta(motor_app)
    else:
        avisame.avisar_venta(motor_app)   # al primer fallo para
    assert _avisados(salida) == [CORREO] and len(_filas(tablas)) == 2
    monkeypatch.setattr(salida, "send_email", enviar)
    assert _venta(admin) == {"abierta": True, "por_avisar": 1, "sin_salir": 1}
    assert admin.post("/api/costes/avisar-venta", headers=cabeceras).json() == {"a_enviar": 1}
    assert _avisados(salida) == [CORREO, "eva@ejemplo.test"]
    (fila,) = _filas(tablas)
    assert fila["enviando_en"]   # se borra en su plazo (RF-21.55)


def test_solo_la_administradora_y_con_csrf(admin, salida, tablas, ajuste):
    from test_f1_t10_t15_api_ingesta import entrar

    _abrir_venta(admin, salida, ajuste, CORREO)
    admin.cookies.clear()
    assert admin.post("/api/costes/avisar-venta").status_code == 401
    cabeceras = entrar(admin, "google-normal")
    assert admin.post("/api/costes/avisar-venta", headers=cabeceras).status_code == 403
    admin.cookies.clear()
    entrar(admin)
    assert admin.post("/api/costes/avisar-venta").status_code == 403
    assert salida.enviados == [] and len(_filas(tablas)) == 1


# --- Base de datos -----------------------------------------------------------------------------------------
def test_la_sesion_de_un_usuario_no_llega_a_las_tablas(web, salida, motor_app):
    _alta(web, salida)
    web.post("/api/avisame/clic", json={"plan": "pase"})
    for tabla in ("avisos_venta", "avisos_venta_dias"):
        with sesion_de(motor_app, 1) as s:
            assert s.execute(text(f"select count(*) from {tabla}")).scalar_one() == 0
        with sesion_sistema(motor_app) as s:
            assert s.execute(text(f"select count(*) from {tabla}")).scalar_one() == 1


def test_la_migracion_baja_y_sube(bd_migrada):
    from alembic import command
    from alembic.config import Config
    from conftest import RAIZ
    from sqlalchemy import create_engine

    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    e = create_engine(bd_migrada[1])
    existe = text("select to_regclass('public.avisos_venta') is not null")
    try:
        command.downgrade(cfg, "0069")
        with e.connect() as c:
            assert not c.execute(existe).scalar_one()
    finally:
        command.upgrade(cfg, "head")
    with e.connect() as c:
        assert c.execute(existe).scalar_one()
    e.dispose()
