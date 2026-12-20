"""015, T15 (RF-15.8, RF-15.12): «Descargar mis datos». El ZIP de una usuaria lleva una entrada por tabla del
registro con sus filas y sus CV, y nada de otra; sin claves ni rutas internas."""
import io
import json
import zipfile

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    _candidatura,
    _cv_base,
    _oferta,
    _perfil,
    archivos,  # noqa: F401
    entrar,
)

from horma import config
from horma.web import cifrado
from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.privacidad.registro import TABLAS

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos, monkeypatch):  # noqa: F811
    monkeypatch.setenv("HORMA_CLAVE_DATOS", Fernet.generate_key().decode())
    config.ajustes.cache_clear()
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _cv_subido(motor, u, destino, nombre, contenido: bytes):
    destino.mkdir(parents=True, exist_ok=True)
    ruta = f"{nombre}-secreto.pdf"
    cifrado_, envuelta = cifrado.cifrar_archivo(contenido)  # el original que ella pidió guardar
    (destino / ruta).write_bytes(cifrado_)
    with sesion_de(motor, u) as s:
        s.execute(text("insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, "
                       "tamano, clave_envuelta) values (:u, :n, :n, :r, 'pdf', 'fuente', :t, :k)"),
                  {"u": u, "n": nombre, "r": ruta, "t": len(contenido), "k": envuelta})


def _zip(c):
    r = c.get("/api/cuenta/descarga")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    return zipfile.ZipFile(io.BytesIO(r.content))


def test_el_zip_lleva_lo_suyo_y_nada_de_otra(app, motor_app, archivos):  # noqa: F811
    ca, _, ua = entrar(app, "google-A")
    cb, _, ub = entrar(app, "google-B")
    for u, titulo, cv in ((ua, "Camarera", b"%PDF-1 de ana"), (ub, "Cocinero", b"%PDF-1 de berta")):
        _perfil(motor_app, u)
        base = _cv_base(motor_app, u)
        oferta = _oferta(motor_app, titulo)
        _candidatura(motor_app, u, oferta, base, cv_pdf=b"%PDF-pdf-" + titulo.encode())
        _cv_subido(motor_app, u, archivos, f"cv-{u}", cv)
    z = _zip(ca)
    nombres = set(z.namelist())
    assert {f"datos/{t.nombre}.json" for t in TABLAS} <= nombres
    assert {"LEEME.txt", "cuenta.json"} <= nombres
    assert any(n.startswith("cv/") for n in nombres)
    assert any(n.startswith("candidaturas/") and n.endswith("/cv.pdf") for n in nombres)
    candidaturas = json.loads(z.read("datos/candidaturas.json"))
    assert [c["usuaria_id"] for c in candidaturas] == [ua]
    todo = b"".join(z.read(n) for n in z.namelist())
    assert b"de berta" not in todo and b"Cocinero" not in todo and b"cv-%d" % ub not in todo
    assert b"de ana" in todo and b"Camarera" in todo and b"pdf-Camarera" in todo
    assert b"-secreto" not in todo and b"google-B" not in todo   # sin rutas ni nada de otra
    cuenta = json.loads(z.read("cuenta.json"))   # F27 H2 y D-368: su contacto y su identificador de Google
    assert "contacto" in cuenta and cuenta["google_sub"] == "google-A"


def test_sin_sesion_no_hay_descarga(app):
    assert TestClient(app).get("/api/cuenta/descarga").status_code == 401


def test_el_zip_lleva_lo_aprobado_en_el_ultimo_diseno_y_no_toca_lo_guardado(app, motor_app, monkeypatch):
    # S11: el .zip lleva el último diseño elegido; lo guardado al aprobar sigue intacto en la fila
    import horma.web.services.candidaturas as servicio

    usadas = []

    def falso(texto, titulo, tipo, **kw):
        usadas.append(kw["diseno"])
        return b"%PDF-en-" + kw["diseno"].encode()

    monkeypatch.setattr(servicio, "generar_pdf", falso)
    c, h, u = entrar(app, "google-A")
    _perfil(motor_app, u)
    cid = _candidatura(motor_app, u, _oferta(motor_app), _cv_base(motor_app, u), estado="aprobada",
                       cv_pdf=b"%PDF-guardado-al-aprobar", carta_pdf=b"%PDF-guardado-al-aprobar")
    from horma.web.repositories import perfiles as repo_perfiles
    with sesion_de(motor_app, u) as s:
        repo_perfiles.fijar_diseno(s, u, "2:granate")
    z = _zip(c)
    cv = z.read(f"candidaturas/{cid}/cv.pdf")
    assert cv == b"%PDF-en-2:granate" and b"guardado" not in cv and "2:granate" in usadas
    with sesion_de(motor_app, u) as s:   # la fila no cambia
        assert bytes(s.execute(text("select cv_pdf from candidaturas where id = :i"), {"i": cid}).scalar_one()
                     ) == b"%PDF-guardado-al-aprobar"
