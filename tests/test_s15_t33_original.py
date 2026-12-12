"""Spec 015 · T33 (RF-15.8, RF-15.39 a 15.41): «Ver», «Descargar», «Borrar el original», la retirada y el ZIP
con el original cifrado."""
import io
import json
import zipfile

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import text
from test_f2_t02_convertir_cv import _pdf
from test_f2_t15_t19_api import MD, _propietario, admin, app, archivos, entrar, guardar, subir  # noqa: F401

from horma import config
from horma.web.services import cuenta as servicio_cuenta
from horma.web.services import cv as servicio_cv

pytestmark = pytest.mark.bd

SIN_ORIGINAL = "Esto es el texto que Horma ha leído; no guardamos tu archivo."


def _en_disco():
    return list(servicio_cv.carpeta().iterdir()) if servicio_cv.carpeta().is_dir() else []


def _con_original(c, h, contenido=MD, nombre="cv.md", **datos):
    cv_id = subir(c, h, contenido, nombre, **datos).json()["id"]
    assert guardar(c, h, cv_id, contenido).status_code == 200
    return cv_id


def _zip(c):
    return zipfile.ZipFile(io.BytesIO(c.get("/api/cuenta/descarga").content))


def test_sin_original_no_hay_archivo_y_ver_da_el_texto(app):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = subir(c, h).json()["id"]
    for ruta in ("archivo", "ver", "paginas"):
        assert c.get(f"/api/cv/{cv_id}/{ruta}").status_code == 404, ruta
    d = c.get(f"/api/cv/{cv_id}/texto").json()
    assert d["aviso"] == SIN_ORIGINAL and "Camarera" in d["texto"]
    (fila,) = c.get("/api/cv").json()
    assert fila["tiene_original"] is False and fila["original_legible"] is False
    assert "clave_envuelta" not in fila


def test_con_original_sale_descifrado_y_sin_cache(app):  # noqa: F811
    c, h, _ = entrar(app)
    pdf = _pdf("Ana Perez camarera en Bar Sol")
    cv_id = _con_original(c, h, pdf, "Currículum de Ana.pdf")
    for ruta in ("archivo", "ver"):
        r = c.get(f"/api/cv/{cv_id}/{ruta}")
        assert r.status_code == 200 and r.content == pdf, ruta
        assert r.headers["cache-control"] == "private, no-store", ruta
    assert "Curr%C3%ADculum" in c.get(f"/api/cv/{cv_id}/archivo").headers["content-disposition"]
    assert c.get(f"/api/cv/{cv_id}/paginas").json() == {"paginas": 1}
    assert c.get("/api/cv").json()[0]["original_legible"] is True


def test_borrar_el_original_deja_el_texto_y_el_consentimiento(app):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _con_original(c, h)
    otra, ho, _ = entrar(app, "google-B")
    assert otra.delete(f"/api/cv/{cv_id}/original", headers=ho).status_code == 404
    assert c.delete(f"/api/cv/{cv_id}/original").status_code == 403
    assert len(_en_disco()) == 1
    assert c.delete(f"/api/cv/{cv_id}/original", headers=h).status_code == 200
    assert _en_disco() == [] and c.get(f"/api/cv/{cv_id}/archivo").status_code == 404
    assert "Camarera" in c.get(f"/api/cv/{cv_id}/texto").json()["texto"]
    assert [x["tipo"] for x in c.get("/api/cuenta/consentimientos").json()] == ["cv_original"]
    assert c.delete(f"/api/cv/{cv_id}/original", headers=h).status_code == 200


def test_retirar_el_consentimiento_borra_todos_sus_originales_y_solo_los_suyos(app):  # noqa: F811
    c, h, _ = entrar(app)
    uno = _con_original(c, h, MD, "uno.md")
    dos = _con_original(c, h, MD + b"otra\n", "dos.md")
    otra, ho, _ = entrar(app, "google-B")
    suyo = _con_original(otra, ho)
    (consentimiento,) = c.get("/api/cuenta/consentimientos").json()
    r = c.post(f"/api/cuenta/consentimientos/{consentimiento['id']}/retirar", headers=h)
    assert r.status_code == 204, r.text
    for cv_id in (uno, dos):
        assert c.get(f"/api/cv/{cv_id}/archivo").status_code == 404
    assert otra.get(f"/api/cv/{suyo}/archivo").content == MD and len(_en_disco()) == 1
    assert c.get("/api/cuenta/consentimientos").json() == []


def test_sin_la_clave_maestra_ver_cae_al_texto(app, monkeypatch):  # noqa: F811
    c, h, _ = entrar(app)
    cv_id = _con_original(c, h)
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    assert c.get(f"/api/cv/{cv_id}/archivo").status_code == 404
    assert c.get(f"/api/cv/{cv_id}/texto").json()["aviso"] == "Esto es el texto que Horma ha leído."
    (fila,) = c.get("/api/cv").json()
    assert fila["tiene_original"] is True and fila["original_legible"] is False
    assert not [n for n in _zip(c).namelist() if n.startswith("cv/")]


def test_el_zip_lleva_solo_los_guardados_y_ninguna_clave(app):  # noqa: F811
    c, h, _ = entrar(app)
    con = _con_original(c, h, MD, "uno.md")
    subir(c, h, MD + b"otra\n", "dos.md")
    z = _zip(c)
    assert [n for n in z.namelist() if n.startswith("cv/")] == [f"cv/{con}-uno.md"]
    assert z.read(f"cv/{con}-uno.md") == MD
    filas = json.loads(z.read("datos/cv_archivos.json"))
    assert len(filas) == 2 and all("clave_envuelta" not in f and "ruta" not in f for f in filas)
    assert all(f["huella"] for f in filas)


def test_borrar_el_documento_o_la_cuenta_no_deja_archivos(app, motor_app):  # noqa: F811
    c, h, _ = entrar(app)
    uno = _con_original(c, h, MD, "uno.md")
    _con_original(c, h, MD + b"otra\n", "dos.md")
    assert c.delete(f"/api/cv/{uno}", headers=h).status_code == 200
    assert len(_en_disco()) == 1
    with admin() as s:
        usuaria = s.execute(text("select id from usuarias")).scalar_one()
    servicio_cuenta.borrar(motor_app, usuaria)
    assert _en_disco() == []
