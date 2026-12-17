"""Spec 018 · T15: la copia diaria (systemd, sin entorno) y la restauración ven las claves del almacén
(`RCLONE_CONFIG_*`) del `.env.produccion`, leídas igual que el resto de guiones,
sin interpretarlas como shell."""
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
DEPLOY = RAIZ / "deploy"


def _bash() -> str:
    for c in (r"C:\Program Files\Git\bin\bash.exe", "/usr/bin/bash", "/bin/bash"):
        if Path(c).exists():
            return c
    pytest.skip("No hay bash")


def _correr(env: Path, extra: str = "", entorno: dict | None = None) -> str:
    import os

    lib = (DEPLOY / "lib.sh").as_posix()
    orden = f'. "{lib}"; cargar_rclone; {extra} env | grep "^RCLONE_CONFIG_" | sort'
    e = {**os.environ, "HORMA_ENV": env.as_posix(), **(entorno or {})}
    e.pop("RCLONE_CONFIG_ALMACEN_SECRET_ACCESS_KEY", None) if entorno is None else None
    r = subprocess.run([_bash(), "-c", orden], capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_exporta_las_rclone_del_env_sin_interpretar_el_valor(tmp_path):
    env = tmp_path / ".env.produccion"
    env.write_text(
        "HORMA_ALMACEN=almacen:horma-copias-2026\n"
        "RCLONE_CONFIG_ALMACEN_TYPE=s3\n"
        "RCLONE_CONFIG_ALMACEN_ENDPOINT=https://s3.eu-west-par.io.cloud.ovh.net\n"
        "RCLONE_CONFIG_ALMACEN_SECRET_ACCESS_KEY=ab+c/d_e-f=gh==\n"
        "OTRA=no\n",
        encoding="utf-8",
    )
    salida = _correr(env)
    assert "RCLONE_CONFIG_ALMACEN_TYPE=s3" in salida
    assert "RCLONE_CONFIG_ALMACEN_ENDPOINT=https://s3.eu-west-par.io.cloud.ovh.net" in salida
    assert "RCLONE_CONFIG_ALMACEN_SECRET_ACCESS_KEY=ab+c/d_e-f=gh==" in salida
    assert "OTRA" not in salida and "HORMA_ALMACEN" not in salida


def test_lo_ya_definido_en_el_entorno_gana(tmp_path):
    env = tmp_path / ".env.produccion"
    env.write_text("RCLONE_CONFIG_ALMACEN_TYPE=s3\n", encoding="utf-8")
    salida = _correr(env, entorno={"RCLONE_CONFIG_ALMACEN_TYPE": "local"})
    assert "RCLONE_CONFIG_ALMACEN_TYPE=local" in salida


def test_sin_archivo_no_falla(tmp_path):
    assert _correr(tmp_path / "no-existe") == ""


@pytest.mark.parametrize("guion", ["copia.sh", "restaurar.sh"])
def test_los_guiones_que_usan_rclone_cargan_su_configuracion(guion):
    texto = (DEPLOY / guion).read_text(encoding="utf-8")
    assert "\ncargar_rclone\n" in texto
