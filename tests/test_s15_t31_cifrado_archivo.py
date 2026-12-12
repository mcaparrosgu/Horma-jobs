"""Spec 015 · T31: migración del archivo original del CV y cifrado con una clave por archivo (RF-15.38)."""
import importlib

import pytest
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import text

from horma import config
from horma.web import cifrado
from horma.web.db import sesion_de, sesion_sin_usuaria

ARCHIVO = b"%PDF-1.7 un archivo inventado \x00\x01\x02"


@pytest.fixture
def maestra(monkeypatch):
    clave = Fernet.generate_key().decode()
    monkeypatch.setenv("HORMA_CLAVE_DATOS", clave)
    config.ajustes.cache_clear()
    yield clave
    config.ajustes.cache_clear()


def _poner_maestra(monkeypatch, valor: str) -> None:
    monkeypatch.setenv("HORMA_CLAVE_DATOS", valor)
    config.ajustes.cache_clear()


def test_cifrar_y_descifrar_devuelve_los_mismos_bytes(maestra):
    cifrado_, envuelta = cifrado.cifrar_archivo(ARCHIVO)
    assert ARCHIVO not in cifrado_
    assert cifrado.descifrar_archivo(cifrado_, envuelta) == ARCHIVO


def test_dos_archivos_iguales_dan_claves_y_cifrados_distintos(maestra):
    uno, clave_uno = cifrado.cifrar_archivo(ARCHIVO)
    dos, clave_dos = cifrado.cifrar_archivo(ARCHIVO)
    assert uno != dos
    assert Fernet(maestra).decrypt(clave_uno) != Fernet(maestra).decrypt(clave_dos)


def test_sin_la_clave_maestra_o_con_otra_no_abre(maestra, monkeypatch):
    cifrado_, envuelta = cifrado.cifrar_archivo(ARCHIVO)
    _poner_maestra(monkeypatch, "")
    with pytest.raises(cifrado.SinClave):
        cifrado.descifrar_archivo(cifrado_, envuelta)
    with pytest.raises(cifrado.SinClave):
        cifrado.cifrar_archivo(ARCHIVO)
    _poner_maestra(monkeypatch, Fernet.generate_key().decode())
    with pytest.raises(InvalidToken):
        cifrado.descifrar_archivo(cifrado_, envuelta)


def test_la_migracion_0063_encadena_con_la_0062():
    m = importlib.import_module("horma.web.migrations.versions.0063_s15_cv_original")
    assert (m.revision, m.down_revision) == ("0063", "0062")


@pytest.mark.bd
def test_en_la_base_no_queda_ninguna_clave_en_claro(maestra, motor_app, motor_migrador, bd_limpia):
    with sesion_sin_usuaria(motor_app) as s:
        usuaria = s.execute(text("select obtener_o_crear_usuaria('google-O')")).scalar_one()
    _, envuelta = cifrado.cifrar_archivo(ARCHIVO)
    with sesion_de(motor_app, usuaria) as s:
        s.execute(text(
            "insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, tamano, "
            "texto, huella, clave_envuelta) values (:u, 'CV', 'cv.pdf', 'x.pdf', 'pdf', 'fuente', 1, 't', "
            "'abc', :k)"), {"u": usuaria, "k": envuelta})
    with motor_migrador.connect() as c:
        fila = c.execute(text("select cast(cv_archivos as text) from cv_archivos")).scalar_one()
    en_claro = Fernet(maestra).decrypt(envuelta)
    for clave in (maestra.encode(), en_claro):
        assert clave.decode() not in fila and clave.hex() not in fila
