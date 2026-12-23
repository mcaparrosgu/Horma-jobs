"""Spec 015 · T49 (RF-15.48 a 15.50): el nombre real de una entidad solo se guarda con su permiso, cifrado, y
solo sale al componer un PDF."""
import io
import json
import zipfile

import pytest
from cryptography.fernet import Fernet
from pypdf import PdfReader
from sqlalchemy import text
from test_f2_t15_t19_api import app, archivos, entrar  # noqa: F401

from horma import config
from horma.llm.marcadores import tapar
from horma.tools.copia_ciega import copia_ciega
from horma.web.db import sesion_de
from horma.web.repositories import perfiles
from horma.web.services import contacto as servicio_contacto

pytestmark = pytest.mark.bd
NOMBRE = "Parroquia San Juan"


@pytest.fixture
def clave(monkeypatch):
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _con_perfil(app):  # noqa: F811
    c, h, u = entrar(app)
    with sesion_de(app.state.engine, u) as s:
        s.execute(text("insert into perfiles (usuaria_id, version, estado, cv_maestro) "
                       "values (:u, 1, 'hecha', '')"), {"u": u})
    for empresa in ("Una entidad social", "Una entidad social"):
        r = c.patch("/api/perfil/datos", headers=h, json={"campo": "experiencias", "dato": {
            "puesto": "Voluntaria", "empresa": empresa, "inicio": "2019"}})
        assert r.status_code < 300, r.text
    return c, h, u


def _base(motor_migrador, u):
    with motor_migrador.connect() as m:
        contacto = m.execute(text("select contacto from usuarias where id = :u"), {"u": u}).scalar_one()
        sql = "select datos, cv_maestro from perfiles where usuaria_id = :u"
        return str(contacto) + str(m.execute(text(sql), {"u": u}).fetchall())


def _pdf(c):
    r = c.get("/api/perfil/cv.pdf")
    assert r.status_code == 200, r.text
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)


def _poner(c, h, indice=0, nombre=NOMBRE):
    return c.put(f"/api/perfil/experiencias/{indice}/entidad", headers=h, json={"nombre": nombre})


def test_sin_clave_no_se_guarda_nada_y_el_pdf_sale_neutro(app, motor_migrador, monkeypatch):  # noqa: F811
    monkeypatch.setenv("HORMA_CLAVE_DATOS", "")
    config.ajustes.cache_clear()
    c, h, u = _con_perfil(app)
    assert _poner(c, h).status_code == 503
    assert "San Juan" not in _base(motor_migrador, u) and "(1)" not in _base(motor_migrador, u)
    assert "entidad social" in _pdf(c)
    config.ajustes.cache_clear()


def test_con_permiso_se_guarda_cifrado_y_sale_solo_en_el_pdf(app, motor_migrador, clave):  # noqa: F811
    c, h, u = _con_perfil(app)
    with motor_migrador.connect() as m:
        cuenta = text("select count(*) from tareas where usuaria_id = :u")
        antes = m.execute(cuenta, {"u": u}).scalar_one()
    assert _poner(c, h).status_code == 200
    base = _base(motor_migrador, u)
    assert "San Juan" not in base and "entidad social (1)" in base
    with motor_migrador.connect() as m:
        assert m.execute(cuenta, {"u": u}).scalar_one() == antes
        tipo, texto = m.execute(text("select tipo, texto from consentimientos where usuaria_id = :u"),
                                {"u": u}).one()
    assert tipo == "nombre_entidad" and "Que salga el nombre" in texto
    pdf = _pdf(c)
    assert "San Juan" in pdf and "(1)" not in pdf and "entidad social" in pdf   # el otro sigue neutro
    perfil = c.get("/api/perfil").json()
    assert perfil["entidades"] == {"1": NOMBRE}
    assert "San Juan" not in json.dumps(perfil["perfil"]) and "San Juan" not in perfil["cv_maestro"]
    assert "San Juan" not in c.get("/api/perfil/contacto").text
    with sesion_de(app.state.engine, u) as s:
        ciego = copia_ciega(perfiles.perfil_modelo(perfiles.vigente(s))).model_dump_json()
        para_modelo = servicio_contacto.para_el_modelo(s)
    assert "(1)" not in ciego and "San Juan" not in ciego
    assert "San Juan" not in tapar(f"Voluntaria en la {NOMBRE}", para_modelo)[0]


def test_guardar_el_contacto_no_borra_los_nombres(app, clave):  # noqa: F811
    c, h, _ = _con_perfil(app)
    _poner(c, h)
    assert c.put("/api/perfil/contacto", headers=h, json={"nombre": "Ana Pérez"}).status_code == 200
    assert "San Juan" in _pdf(c)


def test_quitar_y_poner_otro_no_ensena_el_nuevo_en_lo_antiguo(app, clave):  # noqa: F811
    from horma.web import entidades

    c, h, u = _con_perfil(app)
    _poner(c, h)
    assert c.delete("/api/perfil/experiencias/0/entidad", headers=h).status_code == 200
    assert "San Juan" not in _pdf(c)
    _poner(c, h, nombre="Cáritas")
    with sesion_de(app.state.engine, u) as s:
        assert entidades.con_nombres(s, "En una entidad social (1).") == "En una entidad social."
        assert entidades.con_nombres(s, "En una entidad social (2).") == "En Cáritas."


def test_retirar_el_permiso_borra_los_nombres(app, motor_migrador, clave):  # noqa: F811
    c, h, u = _con_perfil(app)
    _poner(c, h)
    cid = c.get("/api/cuenta/consentimientos").json()[0]["id"]
    assert c.post(f"/api/cuenta/consentimientos/{cid}/retirar", headers=h).status_code < 300
    assert "San Juan" not in _pdf(c)
    with motor_migrador.connect() as m:
        consulta = text("select contacto->'entidades' from usuarias where id = :u")
        guardado = m.execute(consulta, {"u": u}).scalar_one()
    assert set(guardado.values()) == {None}


def test_borrar_el_dato_borra_su_nombre(app, motor_migrador, clave):  # noqa: F811
    c, h, u = _con_perfil(app)
    _poner(c, h)
    r = c.patch("/api/perfil/datos", headers=h, json={"campo": "experiencias", "indice": 0, "dato": None})
    assert r.status_code < 300, r.text
    with motor_migrador.connect() as m:
        consulta = text("select contacto->'entidades' from usuarias where id = :u")
        guardado = m.execute(consulta, {"u": u}).scalar_one()
    assert guardado == {"1": None}


def test_descargar_mis_datos_lleva_el_nombre_solo_en_cuenta_json(app, clave):  # noqa: F811
    c, h, _ = _con_perfil(app)
    _poner(c, h)
    z = zipfile.ZipFile(io.BytesIO(c.get("/api/cuenta/descarga").content))
    assert json.loads(z.read("cuenta.json"))["contacto"]["entidades"] == {"1": NOMBRE}
    assert all("San Juan" not in z.read(n).decode() for n in z.namelist() if n.startswith("datos/"))


def test_otra_usuaria_no_llega_a_ellos(app, clave):  # noqa: F811
    c, h, _ = _con_perfil(app)
    _poner(c, h)
    otra, h2, _ = entrar(app, "otra")
    assert otra.delete("/api/perfil/experiencias/0/entidad", headers=h2).status_code in (404, 422)
    assert "San Juan" in _pdf(c)


def test_la_copia_de_lo_enviado_va_cifrada(clave):
    from horma.web import entidades

    cifrada = entidades.proteger(b"%PDF-1.7 con nombre", True)
    assert not cifrada.startswith(b"%PDF") and b"nombre" not in cifrada
    assert entidades.abrir(cifrada) == b"%PDF-1.7 con nombre"
    assert entidades.proteger(b"%PDF-1.7", False) == b"%PDF-1.7" == entidades.abrir(b"%PDF-1.7")


def test_escribir_a_mano_avisa_y_la_candidatura_sabe_que_hay_nombre(app, clave):  # noqa: F811
    from horma.web import entidades

    c, h, u = _con_perfil(app)
    r = c.patch("/api/perfil/datos", headers=h, json={"campo": "actividades", "dato": {
        "descripcion": f"Voluntaria en la {NOMBRE}", "inicio": "2020", "fin": "2021"}})
    assert r.json()["nombre_cambiado"]
    assert c.get("/api/perfil").json()["texto_entidad"].startswith("Este nombre")
    _poner(c, h)
    with sesion_de(app.state.engine, u) as s:
        assert entidades.lleva_nombre(s, "En una entidad social (1)")
        assert not entidades.lleva_nombre(s, "En una entidad social")
