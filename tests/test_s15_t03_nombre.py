# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T03 (RF-15.3): el nombre sale del perfil y vive en el contacto; el modelo no lo recibe."""
import importlib

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, _usuaria_id, admin, app, archivos, entrar  # noqa: F401

from horma.agents.extractor_perfil.agent import ExtractorPerfil
from horma.schemas.contacto import Contacto
from horma.schemas.perfil import Perfil
from horma.tools.componer_cv_maestro import componer_cv_maestro

ORIGEN = {"fuente": "cv", "cv_id": 1, "fragmento": "Camarera"}
PERFIL = {"experiencias": [{"puesto": "Camarera", "empresa": "Bar Sol", "origen": ORIGEN}]}


def test_el_perfil_ya_no_tiene_nombre_y_descarta_el_heredado():
    assert "nombre" not in Perfil.model_fields
    assert "nombre" not in Perfil.model_json_schema()["properties"]
    perfil = Perfil.model_validate({**PERFIL, "nombre": "Lucía Ferrer"})  # versiones viejas en la base
    assert "nombre" not in perfil.model_dump()


def test_el_extractor_ya_no_pide_el_nombre():
    assert "`nombre`: el nombre y los apellidos" not in ExtractorPerfil.prompt()


def test_el_contacto_gana_el_nombre_y_lo_limpia():
    assert Contacto(nombre="  Lucía   Ferrer ").nombre == "Lucía Ferrer"
    assert Contacto(nombre="  ").nombre is None
    assert Contacto().nombre is None
    with pytest.raises(ValueError):
        Contacto(nombre="x" * 121)


def test_el_cv_maestro_no_lleva_el_nombre():
    maestro = componer_cv_maestro(Perfil.model_validate({**PERFIL, "nombre": "Lucía Ferrer"}))
    assert "Lucía" not in maestro and not maestro.startswith("# ")


# --- Con base ---
def _migracion():
    return importlib.import_module("horma.web.migrations.versions.0051_s15_nombre")


def test_la_migracion_encadena_con_la_0050():
    assert (_migracion().revision, _migracion().down_revision) == ("0051", "0050")


@pytest.mark.bd
def test_la_migracion_pasa_el_nombre_al_contacto_y_lo_quita_del_perfil(bd_migrada, motor_migrador, bd_limpia):
    from alembic import command
    from alembic.config import Config

    from tests.conftest import RAIZ

    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0050")
    with motor_migrador.begin() as c:
        sin = c.execute(text("insert into usuarias (google_sub) values ('sin') returning id")).scalar_one()
        con = c.execute(text("insert into usuarias (google_sub, contacto) values ('con', '{\"nombre\": \"Ya Escrito\"}') "
                             "returning id")).scalar_one()
        for u, nombre in ((sin, "Lucía Ferrer"), (con, "Otro Nombre")):
            for version in (1, 2):
                c.execute(text("insert into perfiles (usuaria_id, version, estado, datos, cv_maestro) "
                               "values (:u, :v, 'hecha', cast(:d as jsonb), :m)"),
                          {"u": u, "v": version, "d": f'{{"nombre": "{nombre}", "experiencias": []}}',
                           "m": f"# {nombre}\n\nCamarera\n\n## Experiencia\n- Bar Sol\n"})
    command.upgrade(cfg, "head")
    with motor_migrador.begin() as c:
        contactos = dict(c.execute(text("select id, contacto->>'nombre' from usuarias where id in (:a, :b)"),
                                   {"a": sin, "b": con}).all())
        restos = c.execute(text("select count(*) from perfiles where datos ? 'nombre'")).scalar_one()
        maestros = c.execute(text("select cv_maestro from perfiles where usuaria_id = :u"), {"u": sin}).scalars().all()
    assert contactos[sin] == "Lucía Ferrer"
    assert contactos[con] == "Ya Escrito"  # no pisa lo que ya escribió
    assert restos == 0
    assert all(not m.startswith("# ") and "Lucía" not in m for m in maestros)


def _sembrar_perfil(usuaria_id):
    with admin() as s:
        s.execute(text("insert into perfiles (usuaria_id, version, estado, datos, cv_maestro) values "
                       "(:u, 1, 'hecha', cast(:d as jsonb), :m)"),
                  {"u": usuaria_id, "d": '{"nombre": "Viejo Nombre", "experiencias": []}',
                   "m": "Camarera\n\n## Experiencia\n- Bar Sol\n"})
        s.commit()


@pytest.mark.bd
def test_el_contacto_se_guarda_con_nombre_y_los_pdf_lo_toman_de_ahi(app, motor_app):  # noqa: F811
    from horma.web.services import contacto as servicio

    c, h, _ = entrar(app)
    usuaria_id = _usuaria_id(motor_app, "google-A")
    assert c.get("/api/perfil/contacto").json()["nombre"] is None
    assert c.put("/api/perfil/contacto", json={"nombre": "Lucía Ferrer"}, headers=h).json()["nombre"] == "Lucía Ferrer"
    _sembrar_perfil(usuaria_id)
    from horma.web.db import sesion_de

    with sesion_de(motor_app, usuaria_id) as s:
        contacto, nombre = servicio.para_pdf(s)
    assert nombre == "Lucía Ferrer" and contacto.nombre == "Lucía Ferrer"
    vista = c.get("/api/perfil").json()
    assert vista["cv_maestro"].startswith("# Lucía Ferrer\n")  # «Tu CV completo» lo muestra con su nombre
    assert "nombre" not in vista["perfil"]
    assert c.get("/api/perfil/cv.pdf").status_code == 200


@pytest.mark.bd
def test_el_nombre_ya_no_se_edita_como_dato_del_perfil(app, motor_app):  # noqa: F811
    c, h, _ = entrar(app)
    _sembrar_perfil(_usuaria_id(motor_app, "google-A"))
    r = c.patch("/api/perfil/datos", json={"campo": "nombre", "dato": {"valor": "Lucía"}}, headers=h)
    assert r.status_code in (404, 422)
