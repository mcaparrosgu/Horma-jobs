"""Spec 014 · T14: el script de la tarea programada de Windows (D-161). Se comprueba lo que declara; que
despierte el PC solo se puede probar registrándolo en el equipo."""
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ingesta-diaria.ps1"


def test_hace_cada_paso():
    s = SCRIPT.read_text(encoding="utf-8")
    for trozo in ("SetThreadExecutionState", "Docker Desktop.exe", "--profile ingesta up -d",
                  "ejecuciones_ingesta", "'pendiente', 'en_curso'", "-WakeToRun", "Register-ScheduledTask"):
        assert trozo in s, trozo


@pytest.mark.skipif(not shutil.which("pwsh"), reason="sin PowerShell")
def test_se_puede_analizar_sin_errores():
    orden = ("$e = $null; [System.Management.Automation.Language.Parser]::ParseFile('"
             f"{SCRIPT}', [ref]$null, [ref]$e) | Out-Null; $e.Count")
    r = subprocess.run(["pwsh", "-NoProfile", "-Command", orden], capture_output=True, text=True)
    assert r.stdout.strip() == "0", r.stdout + r.stderr
