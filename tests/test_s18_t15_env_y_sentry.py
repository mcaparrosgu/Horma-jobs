"""018, T15 (RF-18.18, RF-18.20): `.env.produccion.example` pide la clave de los datos y el DSN de Sentry,
y Sentry solo arranca con DSN, sin datos personales. Sin red ni Docker."""
import re
import sys
import types
from pathlib import Path

import pytest

from horma import config
from horma.logs import iniciar_sentry, sin_datos_personales

RAIZ = Path(__file__).resolve().parent.parent


def _variables(archivo: str) -> dict[str, str]:
    texto = (RAIZ / archivo).read_text(encoding="utf-8")
    return dict(re.findall(r"^([A-Z][A-Z0-9_]*)=(.*)$", texto, flags=re.M))


def test_el_ejemplo_de_produccion_trae_clave_de_datos_y_dsn_vacios():
    v = _variables(".env.produccion.example")
    assert v["HORMA_CLAVE_DATOS"] == "" and v["SENTRY_DSN"] == ""


def test_el_aviso_de_la_clave_de_datos_dice_que_es_nueva_y_se_guarda_fuera():
    texto = (RAIZ / ".env.produccion.example").read_text(encoding="utf-8")
    bloque = texto[: texto.index("HORMA_CLAVE_DATOS=")].rsplit("\n\n", 1)[-1]
    assert "distinta de la de tu PC" in bloque and "fuera del servidor" in bloque


@pytest.fixture
def sdk_falso(monkeypatch):
    llamadas = []
    modulo = types.ModuleType("sentry_sdk")
    modulo.init = lambda **kw: llamadas.append(kw)
    monkeypatch.setitem(sys.modules, "sentry_sdk", modulo)
    return llamadas


def _con_dsn(monkeypatch, dsn):
    monkeypatch.setenv("SENTRY_DSN", dsn)
    config.ajustes.cache_clear()


def test_sin_dsn_no_arranca_sentry(monkeypatch, sdk_falso):
    _con_dsn(monkeypatch, "")
    assert iniciar_sentry() is False and sdk_falso == []


def test_con_dsn_arranca_sin_datos_personales_ni_trazas(monkeypatch, sdk_falso):
    _con_dsn(monkeypatch, "https://abc@o1.ingest.de.sentry.io/1")
    monkeypatch.setenv("APP_ENV", "produccion")
    config.ajustes.cache_clear()
    assert iniciar_sentry() is True
    (kw,) = sdk_falso
    assert kw["dsn"].endswith("/1") and kw["environment"] == "produccion"
    assert kw["send_default_pii"] is False and kw["include_local_variables"] is False
    assert kw["traces_sample_rate"] == 0 and kw["before_send"] is sin_datos_personales


def test_el_filtro_quita_peticion_usuaria_y_valores_de_las_variables():
    evento = {
        "message": "boom", "level": "error", "request": {"data": {"cv": "texto"}, "cookies": {"s": "x"}},
        "user": {"email": "a@b.c"}, "server_name": "vps",
        "extra": {"cv": "texto"}, "breadcrumbs": {"values": [{"message": "SELECT ... 'a@b.c'"}]},
        "exception": {"values": [{"type": "ValueError", "value": "cv de Lucía", "stacktrace": {
            "frames": [{"filename": "a.py", "lineno": 3, "function": "f", "vars": {"x": "secreto"}}]}}]},
    }
    limpio = sin_datos_personales(evento, {})
    assert not {"request", "user", "server_name", "extra", "breadcrumbs"} & limpio.keys()
    exc = limpio["exception"]["values"][0]
    assert exc["type"] == "ValueError" and "value" not in exc
    marco = exc["stacktrace"]["frames"][0]
    assert marco["function"] == "f" and "vars" not in marco
