"""Spec 018 · T15 (D-380): `latido-web.sh` pide /salud y /salud/cola cada 5 min
y da el latido al check `horma-web` (o `/fail`). Sin red: `curl` es un guion simulado."""
import os
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
DEPLOY = RAIZ / "deploy"
PING = "https://hc-ping.com/abc-123"


def _bash() -> str:
    for c in (r"C:\Program Files\Git\bin\bash.exe", "/usr/bin/bash", "/bin/bash"):
        if Path(c).exists():
            return c
    pytest.skip("No hay bash")


def _curl_falso(tmp_path: Path, falla: str = "") -> Path:
    registro = tmp_path / "pedidas.txt"
    curl = tmp_path / "curl-falso.sh"
    curl.write_text(
        "#!/usr/bin/env bash\n"
        'url="${@: -1}"\n'
        f'echo "$url" >> "{registro.as_posix()}"\n'
        f'[ -z "{falla}" ] || case "$url" in *"{falla}") exit 22;; esac\n'
        "exit 0\n",
        encoding="utf-8",
        newline="\n",
    )
    curl.chmod(0o755)
    return curl


def _correr(tmp_path: Path, falla: str = "", env_texto: str | None = None) -> tuple[int, list[str]]:
    env = tmp_path / ".env.produccion"
    env.write_text(
        env_texto if env_texto is not None else f"HORMA_DOMINIO=horma.test\nHORMA_LATIDO_WEB_URL={PING}\n",
        encoding="utf-8",
    )
    curl = _curl_falso(tmp_path, falla)
    e = {**os.environ, "HORMA_ENV": env.as_posix(), "HORMA_CURL": curl.as_posix()}
    e.pop("HORMA_URL_WEB", None)
    orden = [_bash(), (DEPLOY / "latido-web.sh").as_posix()]
    r = subprocess.run(orden, capture_output=True, text=True, env=e)
    pedidas = tmp_path / "pedidas.txt"
    return r.returncode, pedidas.read_text(encoding="utf-8").split() if pedidas.exists() else []


def test_todo_bien_da_el_latido_tras_pedir_las_dos_rutas(tmp_path):
    codigo, pedidas = _correr(tmp_path)
    assert codigo == 0
    assert pedidas == ["https://horma.test/salud", "https://horma.test/salud/cola", PING]


def test_la_cola_parada_da_el_latido_de_fallo(tmp_path):
    codigo, pedidas = _correr(tmp_path, falla="/salud/cola")
    assert codigo == 1
    assert pedidas[-1] == PING + "/fail" and PING not in pedidas


def test_la_web_caida_da_el_latido_de_fallo_sin_pedir_la_cola(tmp_path):
    codigo, pedidas = _correr(tmp_path, falla="/salud")
    assert codigo == 1
    assert pedidas == ["https://horma.test/salud", PING + "/fail"]


def test_sin_dominio_no_vigila_y_avisa(tmp_path):
    codigo, pedidas = _correr(tmp_path, env_texto=f"HORMA_LATIDO_WEB_URL={PING}\n")
    assert codigo == 1
    assert pedidas == [PING + "/fail"]


def test_el_temporizador_es_de_5_minutos_y_se_activa():
    s = (DEPLOY / "preparar-servidor.sh").read_text(encoding="utf-8")
    assert "ExecStart=$HORMA_DIR/deploy/latido-web.sh" in s
    assert "OnUnitActiveSec=5min" in s
    assert "enable --now horma-copia.timer horma-latido.timer" in s
    assert "HORMA_LATIDO_WEB_URL" in s


def test_la_variable_esta_en_el_ejemplo():
    ejemplo = (RAIZ / ".env.produccion.example").read_text(encoding="utf-8")
    assert "\nHORMA_LATIDO_WEB_URL=\n" in ejemplo and "\nHORMA_LATIDO_URL=\n" in ejemplo


GUIONES = ["copia.sh", "latido-web.sh", "publicar.sh", "restaurar.sh", "cerrar-22.sh", "preparar-servidor.sh"]


@pytest.mark.parametrize("guion", GUIONES)
def test_los_guiones_se_ejecutan_en_git_con_permiso_de_ejecucion(guion):
    """systemd y la clave de publicar los lanzan directamente: sin el bit, «Permission denied»."""
    r = subprocess.run(["git", "ls-files", "-s", f"deploy/{guion}"], capture_output=True, text=True, cwd=RAIZ)
    assert r.stdout.startswith("100755"), r.stdout
