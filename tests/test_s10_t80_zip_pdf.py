"""010, T80 (RF-10.19e): «Descargar mis datos» lleva el CV y la carta en PDF de toda candidatura aprobada,
aunque no haya PDF guardado."""
import io
import zipfile

import pytest
from pypdf import PdfReader
from test_f3_t14_t17_api import IdentidadFalsa, _candidatura, _cv_base, _oferta, _perfil, archivos, entrar  # noqa: F401

from horma.web.main import crear_app

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _texto(pdf: bytes) -> str:
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)


def _pdfs(c, cid) -> dict[str, str]:
    r = c.get("/api/cuenta/descarga")
    assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content))
    prefijo = f"candidaturas/{cid}/"
    return {n.removeprefix(prefijo): _texto(z.read(n)) for n in z.namelist() if n.startswith(prefijo)}


def _escenario(app, motor, **extra):
    c, h, u = entrar(app, "google-A")
    assert c.put("/api/perfil/contacto", json={"nombre": "Lucía Ferrer"}, headers=h).status_code == 200
    _perfil(motor, u)
    cid = _candidatura(motor, u, _oferta(motor), _cv_base(motor, u), **extra)
    return c, cid


def test_una_aprobada_sin_pdf_guardado_da_los_dos_con_su_nombre(app, motor_app):
    c, cid = _escenario(app, motor_app, estado="aprobada")
    pdfs = _pdfs(c, cid)
    assert sorted(pdfs) == ["carta.pdf", "cv.pdf"]
    assert all("Lucía Ferrer" in t for t in pdfs.values())


def test_sin_carta_solo_el_cv(app, motor_app):
    c, cid = _escenario(app, motor_app, estado="aprobada", carta_contenido="", carta_traza=[])
    assert sorted(_pdfs(c, cid)) == ["cv.pdf"]


def test_una_sin_aprobar_no_lleva_ninguno(app, motor_app):
    c, cid = _escenario(app, motor_app, estado="borrador")
    assert _pdfs(c, cid) == {}
