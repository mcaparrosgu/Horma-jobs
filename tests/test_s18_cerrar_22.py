"""Spec 018 · T16 (RF-18.17b, D-328): `cerrar-22.sh` solo cierra el 22 si se entra por WireGuard
y el túnel está vivo. Sin servidor: `wg` y `ufw` son guiones simulados en el PATH."""
import os
import subprocess
import time
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
GUION = RAIZ / "deploy" / "cerrar-22.sh"


def _bash() -> str:
    for c in (r"C:\Program Files\Git\bin\bash.exe", "/usr/bin/bash", "/bin/bash"):
        if Path(c).exists():
            return c
    pytest.skip("No hay bash")


def _falso(carpeta: Path, nombre: str, cuerpo: str) -> None:
    ruta = carpeta / nombre
    ruta.write_text("#!/usr/bin/env bash\n" + cuerpo, encoding="utf-8", newline="\n")
    ruta.chmod(0o755)


def _correr(tmp_path: Path, origen: str = "10.77.0.2 5555 10.77.0.1 22", apreton: int | None = 10):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    reglas = tmp_path / "ufw.txt"
    marca = int(time.time()) - apreton if apreton is not None else 0
    _falso(bin_, "wg", f'echo "CLAVE {marca}"\n')
    _falso(bin_, "ufw", f'echo "ufw $*" >> "{reglas.as_posix()}"\n')
    ruta = f"{bin_.as_posix()}:{os.environ['PATH']}"
    e = {**os.environ, "PATH": ruta, "HORMA_SUDO": "", "HORMA_SSH_ORIGEN": origen}
    r = subprocess.run([_bash(), GUION.as_posix()], capture_output=True, text=True, encoding="utf-8", env=e)
    return r, reglas.read_text(encoding="utf-8").splitlines() if reglas.exists() else []


def test_con_tunel_vivo_abre_lo_nuevo_antes_de_cerrar_el_22(tmp_path):
    r, reglas = _correr(tmp_path)
    assert r.returncode == 0, r.stderr
    assert reglas[:2] == ["ufw allow 51820/udp", "ufw allow in on wg0 to any port 22 proto tcp"]
    assert "ufw delete allow 22/tcp" in reglas
    assert reglas.index("ufw delete allow 22/tcp") > 1


def test_si_la_sesion_no_viene_de_wireguard_no_toca_nada(tmp_path):
    r, reglas = _correr(tmp_path, origen="62.83.1.1 5555 62.83.186.175 22")
    assert r.returncode == 1 and "red privada" in r.stderr
    assert reglas == []


def test_sin_sesion_ssh_no_toca_nada(tmp_path):
    r, reglas = _correr(tmp_path, origen="")
    assert r.returncode == 1 and reglas == []


@pytest.mark.parametrize("apreton", [None, 3600])
def test_sin_apreton_reciente_no_toca_nada(tmp_path, apreton):
    r, reglas = _correr(tmp_path, apreton=apreton)
    assert r.returncode == 1 and "apretón" in r.stderr
    assert reglas == []
