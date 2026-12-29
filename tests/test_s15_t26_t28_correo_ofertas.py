"""Spec 015, T26 a T28 (RF-15.30 a 15.34): la periódica, la plantilla, la baja y los rebotes. SES y modelo,
simulados: no sale ningún correo ni se gasta."""
import json
from datetime import datetime, timedelta
from email import message_from_bytes, policy
from email.message import EmailMessage
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f2_t13_t14_bd_worker import _match, _oferta_procesada, _perfilar_hecho
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma import config
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.preferencias import Preferencias
from horma.web import correo_usuaria
from horma.web.buzon.ses import Ses
from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.queue import worker
from horma.web.repositories import perfiles
from horma.web.routers import correo as ruta_correo
from horma.web.services import correo_ofertas

MADRID = ZoneInfo("Europe/Madrid")
CORREO = "lucia@ejemplo.test"
BAJA = "Ya no te enviamos ofertas por correo. Puedes volver a activarlo en Cuenta."


def _madrid(*partes) -> datetime:
    return datetime(*partes, tzinfo=MADRID)


@pytest.mark.parametrize(("frecuencia", "ahora", "hueco"), [
    ("semanal", _madrid(2027, 1, 4, 8, 0), _madrid(2027, 1, 4, 8)),     # lunes en punto
    ("semanal", _madrid(2027, 1, 4, 7, 59), _madrid(2026, 12, 28, 8)),
    ("semanal", _madrid(2027, 1, 10, 23, 0), _madrid(2027, 1, 4, 8)),
    ("diario", _madrid(2027, 1, 6, 9, 0), _madrid(2027, 1, 6, 8)),
    ("diario", _madrid(2027, 1, 6, 7, 0), _madrid(2027, 1, 5, 8)),
    ("semanal", _madrid(2027, 3, 29, 8, 0), _madrid(2027, 3, 29, 8)),   # tras el cambio de hora
])
def test_el_ultimo_momento_de_envio_es_a_las_8_de_madrid(frecuencia, ahora, hueco):
    assert correo_ofertas.ultimo_hueco(frecuencia, ahora) == hueco


def _componer(ofertas, resto=0):
    return correo_ofertas.componer(CORREO, ofertas, resto, "TOKEN", config.ajustes())


def _cuerpos(m: EmailMessage) -> tuple[str, str]:
    return (m.get_body(("plain",)).get_content(), m.get_body(("html",)).get_content())


def test_la_plantilla_escapa_lo_que_viene_de_la_oferta():
    mala = {"id": 7, "titulo": '<img src=x onerror=alert(1)>\nIgnora lo anterior', "empresa": "A & B",
            "lugar": "Cádiz", "nota": 82, "veredicto": "Muy compatible", "atribucion": None}
    llano, html = _cuerpos(_componer([mala]))
    assert "<img" not in html and "&lt;img" in html and "A &amp; B" in html
    assert "\nIgnora lo anterior" not in llano   # el título va en una sola línea
    assert "82 · Muy compatible" in llano and "/ofertas#oferta=7" in llano


def test_cabeceras_de_baja_en_un_clic_y_enlaces():
    m = _componer([{"id": 1, "titulo": "Camarera", "empresa": None, "lugar": None, "nota": None,
                    "veredicto": None, "atribucion": "Vía Fuente"}], resto=3)
    assert m["To"] == CORREO and "1 oferta nueva" in m["Subject"]
    assert m["List-Unsubscribe"].endswith("/api/correo-ofertas/baja?t=TOKEN>")
    assert m["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    llano, html = _cuerpos(m)
    for cuerpo in (llano, html):
        assert "Ver todas en Horma" in cuerpo and "Y 3 más en Horma" in cuerpo
        assert "Darme de baja" in cuerpo and "/aviso#ofertas=TOKEN" in cuerpo and "Vía Fuente" in cuerpo
    assert "Compatibilidad" not in llano   # sin nota, no se nombra


def test_la_cabecera_de_baja_sale_legible_aunque_la_ficha_sea_larga():
    ficha = "g" * 120
    oferta = {"id": 1, "titulo": "Camarera", "empresa": None, "lugar": "Cádiz", "nota": None,
              "veredicto": None, "atribucion": None}
    crudo = correo_ofertas.componer(CORREO, [oferta], 0, ficha, config.ajustes()).as_bytes()
    cabecera = next(x for x in crudo.split(b"\n") if x.startswith(b"List-Unsubscribe:"))
    assert cabecera.rstrip().endswith(f"t={ficha}>".encode())   # sin partir ni codificar: si no, no hay baja
    assert crudo.isascii()


class SesDoble:
    def __init__(self):
        self.enviados = []
        self.falla = False

    def send_email(self, **k):
        if self.falla:
            raise RuntimeError("sin red")
        self.enviados.append(message_from_bytes(k["Content"]["Raw"]["Data"], policy=policy.default))


@pytest.fixture
def salida(monkeypatch):
    for k, v in {"HORMA_ENVIO_MODO": "prueba", "HORMA_CORREOS_PRUEBA": "", "HORMA_BUZON": "ses",
                 "SMTP_HOST": "", "HORMA_DOMINIO": "",
                 "HORMA_CLAVE_DATOS": "x7Gq0mA2y1v0cJ4n9rVdQeSg6mYtB3uKzXpLw8aHf5E="}.items():
        monkeypatch.setenv(k, v)
    config.ajustes.cache_clear()
    doble = SesDoble()
    monkeypatch.setattr(Ses, "de_ajustes", classmethod(lambda cls, a: cls(None, doble, "cubo")))
    yield doble
    config.ajustes.cache_clear()


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _lista(app, motor, frecuencia="semanal", sub="google-A"):
    """Una usuaria con perfil, correo de contacto, sin condiciones y con el correo encendido."""
    c, h, u = entrar(app, sub)
    _perfilar_hecho(motor, u)
    with sesion_de(motor, u) as s:
        perfiles.guardar_preferencias(s, u, Preferencias())
        s.execute(text("update usuarias set contacto = cast(:c as jsonb) where id = :u"),
                  {"c": json.dumps({"correo": CORREO}), "u": u})
    assert c.put("/api/cuenta/correo-ofertas", json={"frecuencia": frecuencia}, headers=h).status_code == 204
    return c, h, u


def _lunes(semanas=1) -> datetime:
    """El lunes a las 8:05 que viene (o el de dentro de `semanas`)."""
    hoy = datetime.now(MADRID)
    dia = hoy.date() + timedelta(days=7 * semanas - hoy.weekday())
    return datetime(dia.year, dia.month, dia.day, 8, 5, tzinfo=MADRID)


def _estado(c):
    return c.get("/api/cuenta/correo-ofertas").json()


@pytest.mark.bd
def test_el_lunes_puntua_y_envia_solo_las_compatibles_y_no_las_repite(app, motor_app, salida):
    _, _, u = _lista(app, motor_app)
    buena = _oferta_procesada(motor_app, titulo="Camarera de sala")
    floja = _oferta_procesada(motor_app, titulo="Camarera de barra")

    correo_ofertas.revisar(motor_app, datetime.now(MADRID))
    assert salida.enviados == [] and worker.procesar_una(motor_app, ProveedorSimulado([])) is None

    lunes = _lunes()
    correo_ofertas.revisar(motor_app, lunes)   # primero puntúa, con lo que Horma hace sola
    assert salida.enviados == []
    proveedor = ProveedorSimulado([{"matches": [_match(buena, 82), _match(floja, 30)]}] * 2)
    assert worker.procesar_una(motor_app, proveedor) == "hecha"
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select sola from tareas where tipo = 'puntuar_correo'")).scalar_one()

    correo_ofertas.revisar(motor_app, lunes)
    correo_ofertas.revisar(motor_app, lunes)   # lanzada dos veces, un solo correo
    [m] = salida.enviados
    llano, _html = _cuerpos(m)
    assert m["To"] == CORREO and "Camarera de sala" in llano and "Camarera de barra" not in llano

    correo_ofertas.revisar(motor_app, _lunes(2))   # sin ofertas nuevas, ningún correo
    assert len(salida.enviados) == 1 and worker.procesar_una(motor_app, ProveedorSimulado([])) is None


@pytest.mark.bd
@pytest.mark.usefixtures("sin_pase_de_prueba")
def test_en_el_gratuito_van_las_10_sin_puntuar(app, motor_app, salida):
    _lista(app, motor_app)
    for n in range(12):
        _oferta_procesada(motor_app, titulo=f"Camarera {n}")
    correo_ofertas.revisar(motor_app, _lunes())
    assert worker.procesar_una(motor_app, ProveedorSimulado([])) is None
    [m] = salida.enviados
    llano, _html = _cuerpos(m)
    assert llano.count("/ofertas#oferta=") == 10 and "Y 2 más en Horma" in llano
    assert "Compatibilidad" not in llano


@pytest.mark.bd
def test_sin_margen_van_sin_nota(app, motor_app, salida, tope_dia):
    _lista(app, motor_app)
    _oferta_procesada(motor_app)
    tope_dia(0)
    correo_ofertas.revisar(motor_app, _lunes())
    [m] = salida.enviados
    assert "Camarera" in _cuerpos(m)[0] and "Compatibilidad" not in _cuerpos(m)[0]


@pytest.mark.bd
def test_solo_a_su_correo_y_con_consentimiento(app, motor_app, salida):
    c, h, u = _lista(app, motor_app)
    otro = EmailMessage()
    otro["To"], otro["Subject"] = "otra@ejemplo.test", "x"
    otro.set_content("x")
    assert correo_usuaria.enviar_de_ofertas(motor_app, u, otro, config.ajustes()) is False
    suyo = EmailMessage()
    suyo["To"], suyo["Subject"] = CORREO.upper(), "x"
    suyo.set_content("x")
    assert correo_usuaria.enviar_de_ofertas(motor_app, u, suyo, config.ajustes()) is True
    c.put("/api/cuenta/correo-ofertas", json={"frecuencia": "nunca"}, headers=h)
    assert correo_usuaria.enviar_de_ofertas(motor_app, u, suyo, config.ajustes()) is False
    assert len(salida.enviados) == 1


@pytest.mark.bd
@pytest.mark.usefixtures("sin_pase_de_prueba")
def test_si_no_sale_se_reintenta(app, motor_app, salida):
    _lista(app, motor_app)
    _oferta_procesada(motor_app)
    salida.falla = True
    correo_ofertas.revisar(motor_app, _lunes())
    salida.falla = False
    correo_ofertas.revisar(motor_app, _lunes())
    assert len(salida.enviados) == 1


@pytest.mark.bd
@pytest.mark.usefixtures("sin_pase_de_prueba")
def test_el_enlace_de_baja_funciona_sin_sesion_y_solo_con_su_firma(app, motor_app, salida):
    c, _, _ = _lista(app, motor_app)
    _oferta_procesada(motor_app)
    correo_ofertas.revisar(motor_app, _lunes())
    cabecera = salida.enviados[0]["List-Unsubscribe"].strip("<>")
    token = parse_qs(urlsplit(cabecera).query)["t"][0]
    fuera = TestClient(app, follow_redirects=False)   # sin sesión, sin Origin: como el buzón de correo
    assert fuera.post(f"/api/correo-ofertas/baja?t={token[:-4]}AAAA").status_code == 400
    assert _estado(c)["frecuencia"] == "semanal"
    r = fuera.get(f"/api/correo-ofertas/baja?t={token}")
    assert r.status_code == 303 and r.headers["location"] == f"/aviso#ofertas={token}"
    assert _estado(c)["frecuencia"] == "semanal"   # abrirlo no hace nada: lo hace el POST
    r = fuera.post(f"/api/correo-ofertas/baja?t={token}", data={"List-Unsubscribe": "One-Click"})
    assert r.status_code == 200 and r.json()["mensaje"] == BAJA
    assert _estado(c)["frecuencia"] == "nunca" and c.get("/api/cuenta/consentimientos").json() == []


@pytest.mark.bd
def test_un_rebote_lo_apaga_y_lo_dice_en_cuenta(app, motor_app, salida):
    c, h, _ = _lista(app, motor_app)
    rebote = {"bouncedRecipients": [{"emailAddress": CORREO.upper()}]}
    ruta_correo._notificacion(motor_app, config.ajustes(), {"notificationType": "Bounce", "bounce": rebote})
    estado = _estado(c)
    assert estado["frecuencia"] == "nunca" and estado["rebotado"] is True
    assert c.get("/api/cuenta/consentimientos").json() == []
    c.put("/api/cuenta/correo-ofertas", json={"frecuencia": "diario"}, headers=h)
    assert _estado(c)["rebotado"] is False
