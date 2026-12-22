"""Spec 015 · T32 (RF-15.6, RF-15.36 a 15.38): al subir no se guarda el archivo ni las líneas quitadas; el
original, cifrado y con consentimiento, solo si ella lo pide."""
import hashlib
import logging

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401

from horma import config
from horma.web import cifrado, legal
from horma.web.services import cv as servicio_cv

pytestmark = pytest.mark.bd

CV = ("Ana Perez\nCamarera en Bar Sol, 2020-2023\nEstado civil: soltera\n"
      "Estuve de baja por ansiedad\nIngles B2\n").encode()
TOCADAS = ["Estado civil: soltera", "Estuve de baja por ansiedad"]


@pytest.fixture(autouse=True)
def maestra(monkeypatch):
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _subir(c, h, contenido=CV, nombre="cv.md"):
    r = c.post("/api/cv", headers=h, files={"archivo": (nombre, contenido)}, data={"clase": "fuente"})
    assert r.status_code == 201, r.text
    return r.json()


def _lote(c, h, *ficheros):
    r = c.post("/api/cv/lote", headers=h, files=[("archivos", f) for f in ficheros],
               data={"clases": ["fuente"] * len(ficheros)})
    assert r.status_code in (200, 201), r.text
    return r.json()


def _guardar(c, h, cv_id, contenido=CV):
    return c.put(f"/api/cv/{cv_id}/original", headers=h, files={"archivo": ("cv.md", contenido)})


def _en_disco():
    return list(servicio_cv.carpeta().iterdir()) if servicio_cv.carpeta().is_dir() else []


def _uno(consulta, **p):
    with admin() as s:
        return s.execute(text(consulta), p).one()


def _consentimientos():
    with admin() as s:
        return s.execute(text("select version, texto from consentimientos where tipo = 'cv_original' "
                              "and retirado_en is null")).all()


def test_tras_subir_no_hay_archivo_y_las_lineas_quitadas_no_se_guardan(app, caplog):  # noqa: F811
    c, h, _ = entrar(app)
    with caplog.at_level(logging.DEBUG):
        r = _subir(c, h)
    assert r["lineas_quitadas"] == TOCADAS
    assert _en_disco() == []
    fila = _uno("select texto, huella, lineas_quitadas, clave_envuelta, cast(cv_archivos as text) "
                "from cv_archivos where id = :i", i=r["id"])
    assert "Camarera" in fila[0] and "Periodo cubierto" in fila[0]
    assert fila[1] == hashlib.sha256(CV).hexdigest()
    assert fila[2] == [] and fila[3] is None
    for linea in ("soltera", "ansiedad"):
        assert linea not in fila[4] and linea not in caplog.text


def test_el_lote_hace_lo_mismo(app):  # noqa: F811
    c, h, _ = entrar(app)
    hecho = _lote(c, h, ("cv.md", CV))
    assert hecho["subidos"][0]["lineas_quitadas"] == TOCADAS
    assert _en_disco() == []
    assert _uno("select lineas_quitadas, huella from cv_archivos")[0] == []


def test_guardar_el_original_lo_cifra_y_anota_el_consentimiento(app):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _subir(c, h)["id"]
    assert _guardar(c, h, cv_id).status_code == 200
    (fichero,) = _en_disco()
    ruta, envuelta = _uno("select ruta, clave_envuelta from cv_archivos where id = :i", i=cv_id)
    assert fichero.name == ruta and CV not in fichero.read_bytes()
    assert cifrado.descifrar_archivo(fichero.read_bytes(), envuelta) == CV
    assert _consentimientos() == [(legal.VERSION_CV_ORIGINAL, legal.TEXTO_CV_ORIGINAL)]
    antes = fichero.read_bytes()
    assert _guardar(c, h, cv_id).status_code == 200          # repetirlo no rehace ni duplica nada
    assert fichero.read_bytes() == antes and len(_consentimientos()) == 1


def test_guardar_rechaza_otro_archivo_otra_usuaria_y_sin_csrf(app, monkeypatch):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _subir(c, h)["id"]
    otra, ho, _ = entrar(app, "google-B")
    assert _guardar(c, h, cv_id, CV + b"x").status_code == 409
    assert _guardar(otra, ho, cv_id).status_code == 404
    assert c.put(f"/api/cv/{cv_id}/original", files={"archivo": ("cv.md", CV)}).status_code == 403
    monkeypatch.setenv("MAX_CV_BYTES", "10")
    config.ajustes.cache_clear()
    assert _guardar(c, h, cv_id).status_code == 413
    assert _en_disco() == [] and _consentimientos() == []


def test_el_repetido_se_detecta_sin_archivo_y_se_le_puede_anadir_el_original(app):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _subir(c, h)["id"]
    hecho = _lote(c, h, ("otra copia.md", CV))
    assert hecho["subidos"] == []
    assert hecho["repetidos"] == [{"nombre": "otra copia.md", "motivo": "ya estaba subido", "id": cv_id,
                                   "tiene_original": False, "indice": 0, "lineas_quitadas": TOCADAS,
                                   "nombres_cambiados": []}]
    assert _guardar(c, h, cv_id).status_code == 200
    assert _lote(c, h, ("otra copia.md", CV))["repetidos"][0]["tiene_original"] is True
    assert _uno("select count(*) from cv_archivos")[0] == 1
    assert _uno("select count(*) from tareas where tipo = 'perfilar'")[0] == 1


def test_sin_clave_maestra_el_documento_queda_leido_y_no_se_guarda_nada(app, monkeypatch):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _subir(c, h)["id"]
    monkeypatch.setenv("HORMA_CLAVE_DATOS", "")
    config.ajustes.cache_clear()
    r = _guardar(c, h, cv_id)
    assert r.status_code == 503
    assert r.json()["detail"] == "No hemos podido guardar el archivo original; tu documento se ha leído bien."
    assert _en_disco() == [] and _consentimientos() == []
    assert _uno("select count(*) from cv_archivos where clave_envuelta is null")[0] == 1
