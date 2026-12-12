"""Spec 015 · T35 (RF-15.42): la purga de los originales y de las líneas quitadas de antes. No se deshace:
sin `--borrar` no toca nada."""
import hashlib

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import MD, _propietario, admin, app, archivos, entrar, guardar, subir  # noqa: F401
from typer.testing import CliRunner

from horma import config
from horma.cli import app as consola
from horma.web.services import cv as servicio_cv

pytestmark = pytest.mark.bd

VIEJO = b"Ana Perez\nEstado civil: soltera\n"


def _de_antes(u: int) -> None:
    """Como quedaba antes del bloque: archivo en claro, líneas quitadas guardadas y sin huella."""
    servicio_cv.carpeta().mkdir(parents=True, exist_ok=True)
    (servicio_cv.carpeta() / "viejo.md").write_bytes(VIEJO)
    with admin() as s:
        s.execute(text(
            "insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, tamano, texto, "
            "lineas_quitadas) values (:u, 'viejo', 'viejo.md', 'viejo.md', 'md', 'fuente', 10, 'Ana Perez', "
            """'["Estado civil: soltera"]')"""), {"u": u})
        s.commit()


def _fila():
    with admin() as s:
        return s.execute(text("select id, huella, lineas_quitadas from cv_archivos "
                              "where nombre = 'viejo'")).one()


def test_antes_de_la_purga_el_original_de_antes_cuenta_como_sin_original(app):  # noqa: F811
    c, h, _ = entrar(app)
    u = c.get("/api/yo").json().get("usuaria_id") or _primera()
    _de_antes(u)
    cv_id = _fila().id
    assert c.get(f"/api/cv/{cv_id}/archivo").status_code == 404
    assert c.get("/api/cv").json()[0]["tiene_original"] is False


def _primera() -> int:
    with admin() as s:
        return s.execute(text("select id from usuarias order by id limit 1")).scalar_one()


def test_la_purga_anota_la_huella_borra_el_archivo_y_vacia_las_lineas(app, motor_migrador):  # noqa: F811
    c, h, _ = entrar(app)
    guardado = subir(c, h).json()["id"]
    assert guardar(c, h, guardado).status_code == 200      # el que ella sí pidió guardar, no se toca
    _de_antes(_primera())
    (servicio_cv.carpeta() / "suelto.pdf").write_bytes(b"sin fila")

    ensayo = servicio_cv.purgar_originales(motor_migrador)
    assert ensayo == {"archivos": 1, "con_lineas": 1, "sin_archivo": 0, "sueltos": 1}
    assert (servicio_cv.carpeta() / "viejo.md").is_file() and _fila().huella is None

    assert servicio_cv.purgar_originales(motor_migrador, borrar=True) == ensayo
    assert not (servicio_cv.carpeta() / "viejo.md").exists()
    fila = _fila()
    assert fila.huella == hashlib.sha256(VIEJO).hexdigest() and fila.lineas_quitadas == []
    assert c.get(f"/api/cv/{guardado}/archivo").content == MD
    assert (servicio_cv.carpeta() / "suelto.pdf").is_file()

    repetida = servicio_cv.purgar_originales(motor_migrador, borrar=True)
    assert repetida == {"archivos": 0, "con_lineas": 0, "sin_archivo": 0, "sueltos": 1}
    assert _fila().huella == hashlib.sha256(VIEJO).hexdigest()


def test_el_comando_sin_borrar_no_toca_nada(app, monkeypatch, motor_migrador):  # noqa: F811
    entrar(app)
    _de_antes(_primera())
    monkeypatch.setenv("DATABASE_URL_MIGRACIONES", motor_migrador.url.render_as_string(hide_password=False))
    config.ajustes.cache_clear()
    r = CliRunner().invoke(consola, ["cv", "purgar-originales"])
    assert r.exit_code == 0, r.output
    assert "Originales que se borrarían: 1" in r.output
    assert (servicio_cv.carpeta() / "viejo.md").is_file()
