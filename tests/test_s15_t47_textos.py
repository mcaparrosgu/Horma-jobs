"""Spec 015 · T47 (RF-15.2, 15.20, 15.46): ningún texto promete quitar, no guardar o no enviar todos los
datos delicados; dicen «los que detectamos»."""
import re
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import app, archivos, entrar  # noqa: F401

WEB = Path(__file__).resolve().parents[1] / "horma" / "web"


def _leer(nombre: str) -> str:
    return " ".join((WEB / "static" / nombre).read_text(encoding="utf-8").split())


def test_no_queda_ninguna_promesa_absoluta():
    for ruta in (WEB / "static").glob("*.*"):
        if ruta.suffix not in (".html", ".js"):
            continue
        texto = " ".join(ruta.read_text(encoding="utf-8").split()).lower()
        assert not re.search(r"no guarda(mos)? (los )?datos delicados", texto), ruta.name
        assert not re.search(r"sin guardar datos delicados", texto), ruta.name
        assert not re.search(r"sale en tus cv y cartas; la ia no lo ve", texto) or "nombre completo" in texto


def test_los_textos_son_los_de_la_spec():
    assert "Tu nombre completo (sale en tus CV y cartas; la IA no lo ve)" in _leer("perfil.html")
    assert "las líneas con datos delicados que detectamos" in _leer("perfil.html")
    assert "Puede escaparse alguna: mejor no los incluyas." in _leer("perfil.html")
    assert "quita los datos delicados que detecta." in _leer("index.html")
    politica = _leer("privacidad.html")
    for frase in ("quitamos tu nombre completo, tu contacto y tu dirección", "<h2>Tus voluntariados</h2>",
                  "Si detectamos un dato delicado, no se le envía.", "sin tu nombre completo ni tu contacto",
                  "Las detecta un programa y puede escaparse alguna: mejor no las incluyas."):
        assert frase in politica, frase
    assert "sin tu nombre completo ni tu contacto y sin los datos delicados que detectamos" in _leer(
        "proveedores.html")
    textos = _leer("textos.js")
    assert "Horma quita los datos delicados que detecta, pero puede escaparse alguno." in textos
    assert "Hemos quitado esto porque parece un dato delicado. Si hace falta, escríbelo sin él." in textos
    assert "Si alguna línea hace falta, escríbela en tu perfil sin el dato delicado." in textos


@pytest.mark.bd
def test_el_recuento_no_escribe_nada_y_solo_da_cuentas(app, motor_migrador, monkeypatch):  # noqa: F811
    from horma import recuento_delicados

    _, _, u = entrar(app)
    with motor_migrador.begin() as c:
        sql = ("insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, tamano, "
               "clase, texto) "
               "values (:u, 'CV', 'cv.md', 'cv.md', 'md', 1, 'fuente', :t)")
        c.execute(text(sql),
                  {"u": u, "t": "Voluntaria en la parroquia San Juan, 2019\nSoy celiaca\n"})
    antes = _todo(motor_migrador)
    monkeypatch.setattr(recuento_delicados, "motor", lambda: app.state.engine)
    cuentas = recuento_delicados.recuento(u)
    assert cuentas["documentos"] == {"total": 1, "con_lineas_que_se_quitarian": 1,
                                     "con_nombre_de_entidad_que_cambiaria": 1}
    assert all(isinstance(v, int) for x in cuentas.values()
               for v in (x.values() if isinstance(x, dict) else [x]))
    assert "San Juan" not in str(cuentas) and "celiaca" not in str(cuentas)
    assert _todo(motor_migrador) == antes


def _todo(motor):
    with motor.connect() as c:
        return [str(c.execute(text(f"select * from {t} order by 1")).fetchall())
                for t in ("usuarias", "cv_archivos", "perfiles", "respuestas", "tareas")]
