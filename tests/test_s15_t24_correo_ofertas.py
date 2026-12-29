"""Spec 015, T24 (RF-15.29): `correo_ofertas` y su último envío en los ajustes, y el consentimiento."""
import io
import json
import zipfile

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from horma.web import legal
from horma.web.db import sesion_de, sesion_sin_usuaria
from horma.web.privacidad import registro
from horma.web.repositories import perfiles
from horma.web.services import cuenta


def _usuaria(motor_app) -> int:
    with sesion_sin_usuaria(motor_app) as s:
        return s.execute(text("select obtener_o_crear_usuaria('google-correo')")).scalar_one()


@pytest.mark.parametrize(("frecuencia", "cada"), [("semanal", "cada semana"), ("diario", "cada día")])
def test_el_consentimiento_dice_la_frecuencia_con_el_texto_de_la_spec(frecuencia, cada):
    assert legal.texto_correo_ofertas(frecuencia) == (
        f'Te enviamos por correo tus ofertas nuevas que cumplen «Qué buscas», {cada}, a tu correo de '
        "contacto. Puedes darte de baja en un toque desde cada correo o aquí.")


def test_no_se_da_desde_la_ruta_general_de_consentimientos():
    assert "correo_ofertas" not in legal.CONSENTIMIENTOS   # solo al encenderlo en «Cuenta», con su frecuencia


@pytest.mark.bd
def test_nunca_de_fabrica_con_fila_y_sin_ella(motor_app, bd_limpia):
    u = _usuaria(motor_app)
    with sesion_de(motor_app, u) as s:
        assert perfiles.correo_ofertas(s) == ("nunca", None)
        perfiles.fijar_longitud(s, u, "mantener")
        assert perfiles.correo_ofertas(s) == ("nunca", None)


@pytest.mark.bd
def test_solo_admite_sus_tres_valores(motor_app, bd_limpia):
    u = _usuaria(motor_app)
    for valor in ("semanal", "diario", "nunca"):
        with sesion_de(motor_app, u) as s:
            perfiles.fijar_correo_ofertas(s, u, valor)
            assert perfiles.correo_ofertas(s)[0] == valor
    with pytest.raises(IntegrityError), sesion_de(motor_app, u) as s:
        perfiles.fijar_correo_ofertas(s, u, "cada hora")


@pytest.mark.bd
def test_esta_en_el_registro_y_en_la_descarga(motor_app, bd_limpia):
    assert "ajustes_perfil" in registro.NOMBRES
    u = _usuaria(motor_app)
    with sesion_de(motor_app, u) as s:
        perfiles.fijar_correo_ofertas(s, u, "semanal")
    z = zipfile.ZipFile(io.BytesIO(cuenta.descargar(motor_app, u)))
    fila = json.loads(z.read("datos/ajustes_perfil.json"))[0]
    assert fila["correo_ofertas"] == "semanal"
    assert fila["correo_ofertas_ultimo"] is None
