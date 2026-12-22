"""D-260: varios entornos de Horma a la vez (main y los carriles). Solo lee la configuración."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="Docker no está instalado")


def _config(**entorno):
    r = subprocess.run(["docker", "compose", "config", "--format", "json"], cwd=RAIZ,
                       capture_output=True, text=True, env={**os.environ, **entorno})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _puerto_api(config):
    (p,) = config["services"]["api"]["ports"]
    return p["published"], p["target"], p["host_ip"]


def test_el_puerto_de_la_api_por_defecto_sigue_siendo_el_8000(tmp_path):
    # Un `--env-file` vacío anula el `API_PORT` del `.env` de cada carril: se prueba el valor por defecto.
    vacio = tmp_path / "vacio.env"
    vacio.write_text("", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("API_PORT", "COMPOSE_PROJECT_NAME")}
    orden = ["docker", "compose", "--env-file", str(vacio), "config", "--format", "json"]
    r = subprocess.run(orden, cwd=RAIZ, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert _puerto_api(json.loads(r.stdout)) == ("8000", 8000, "127.0.0.1")


def test_el_puerto_de_la_api_es_un_ajuste():
    assert _puerto_api(_config(API_PORT="8101")) == ("8101", 8000, "127.0.0.1")


def test_cada_carril_puede_tener_su_proyecto_de_compose():
    assert _config(COMPOSE_PROJECT_NAME="horma-carril-b")["name"] == "horma-carril-b"


def test_el_ejemplo_de_entorno_documenta_los_ajustes_de_carril():
    t = (RAIZ / ".env.example").read_text(encoding="utf-8")
    assert "API_PORT=" in t and "COMPOSE_PROJECT_NAME=" in t


def test_las_capturas_no_dan_por_hecho_el_8010_ni_un_nombre_fijo():
    t = (RAIZ / "tests" / "capturas.js").read_text(encoding="utf-8")
    assert "CAPTURAS_PUERTO" in t
    assert "'127.0.0.1:8010:8000'" not in t and "const COPIA = 'horma-capturas'" not in t


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_las_capturas_toman_el_puerto_del_env_del_worktree(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("API_PORT=8101\n# CAPTURAS_PUERTO=9999\nCAPTURAS_PUERTO=8111\n", encoding="utf-8")

    def puerto(entorno, fichero):
        js = "console.log(require('./tests/capturas_puerto')(JSON.parse(process.argv[1]), process.argv[2]))"
        r = subprocess.run(["node", "-e", js, json.dumps(entorno), str(fichero)], cwd=RAIZ,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    assert puerto({}, env_file) == "8111"
    assert puerto({"CAPTURAS_PUERTO": "8222"}, env_file) == "8222"
    assert puerto({}, tmp_path / "no-existe") == "8010"
