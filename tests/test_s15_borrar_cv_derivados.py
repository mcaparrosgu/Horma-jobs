"""015, T17 (RF-15.13): borrar un CV borra lo que sale solo de él (versiones del perfil y sus citas de
`origen`); lo que ella escribió sigue y las candidaturas no cambian."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    _candidatura,
    _cv_base,
    _oferta,
    archivos,  # noqa: F401
    entrar,
)

from horma.schemas.perfil import Perfil
from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.repositories import cv as repo_cv
from horma.web.repositories import perfiles
from horma.web.services import cv as servicio

pytestmark = pytest.mark.bd

TAX = {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion", "nivel": "junior", "stack": []}


def _perfil(experiencias: list[tuple[str, dict]]) -> Perfil:
    return Perfil.model_validate({
        "version": 1, "taxonomia": TAX,
        "experiencias": [{"puesto": p, "empresa": "Bar Sol", "origen": o} for p, o in experiencias]})


def _cv(s, u, nombre):
    return repo_cv.crear(s, u, nombre=nombre, nombre_original=f"{nombre}.pdf", ruta=f"{nombre}.pdf",
                         tipo="pdf", clase="fuente", tamano=10, texto=f"texto de {nombre}", huella=nombre,
                         escrito_por_ella=False)


def _version(s, u, perfil):
    pid, version = perfiles.nueva_version(s, u)
    perfiles.guardar_perfil(s, u, pid, perfil, "# maestro")
    return pid, version


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def test_borrar_un_cv_borra_lo_hecho_con_el_y_conserva_lo_que_escribio_ella(app, motor_app, motor_migrador):
    _, _, u = entrar(app)
    with sesion_de(motor_app, u) as s:
        a, b = _cv(s, u, "cv-a"), _cv(s, u, "cv-b")
        de = lambda cv_id, f: {"fuente": "cv", "cv_id": cv_id, "fragmento": f}   # noqa: E731
        ella = {"fuente": "usuaria", "fragmento": "lo escribí yo"}
        v1, _ = _version(s, u, _perfil([("Camarera", de(a, "Camarera en Bar Sol")),
                                         ("Cocinera", de(b, "Cocinera")), ("Guía", ella)]))
        oferta = _oferta(motor_migrador)
    base = _cv_base(motor_app, u)
    cid = _candidatura(motor_app, u, oferta, base)
    assert servicio.eliminar(motor_app, u, a) == {"id": a}
    with sesion_de(motor_app, u) as s:
        # El perfil se rehace con el CV que queda: hasta que esté, la versión vigente se conserva.
        assert s.execute(text("select count(*) from perfiles where id = :i"), {"i": v1}).scalar_one() == 1
        pid, _ = [(f["id"], f["version"]) for f in s.execute(
            text("select id, version from perfiles where estado = 'pendiente'")).mappings()][0]
        perfiles.guardar_perfil(s, u, pid, _perfil([("Cocinera", de(b, "Cocinera")), ("Guía", ella)]),
                                "# maestro")
    with sesion_de(motor_app, u) as s:
        citas = {f["fragmento"] for f in s.execute(text("select fragmento from origen")).mappings()}
        assert s.execute(text("select count(*) from perfiles where id = :i"), {"i": v1}).scalar_one() == 0
        assert "Camarera en Bar Sol" not in citas   # ninguna cita señala el CV borrado
        assert {"Cocinera", "lo escribí yo"} <= citas   # lo suyo y lo de otros CV, sigue
        hay = s.execute(text("select count(*) from candidaturas where id = :i"), {"i": cid}).scalar_one()
        assert hay == 1


def test_sin_ningun_cv_no_queda_ninguna_version_con_su_texto(app, motor_app):
    _, _, u = entrar(app)
    with sesion_de(motor_app, u) as s:
        a = _cv(s, u, "cv-a")
        origen = {"fuente": "cv", "cv_id": a, "fragmento": "Camarera en Bar Sol"}
        _version(s, u, _perfil([("Camarera", origen)]))
    assert servicio.eliminar(motor_app, u, a) == {"id": a}
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from perfiles")).scalar_one() == 0
        assert s.execute(text("select count(*) from origen where entidad = 'perfil'")).scalar_one() == 0
