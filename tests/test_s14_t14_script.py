"""Spec 014 · T14: el script de la tarea programada de Windows (D-161). Se comprueba lo que declara; que
despierte el PC solo se puede probar registrándolo en el equipo."""
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ingesta-diaria.ps1"


def test_hace_cada_paso():
    s = SCRIPT.read_text(encoding="utf-8")
    for trozo in ("SetThreadExecutionState", "Docker Desktop.exe",
                  "--profile ingesta --profile navegador up -d",
                  "ejecuciones_ingesta", "'pendiente', 'en_curso'", "-WakeToRun", "Register-ScheduledTask"):
        assert trozo in s, trozo


@pytest.mark.skipif(not shutil.which("pwsh"), reason="sin PowerShell")
def test_se_puede_analizar_sin_errores():
    orden = ("$e = $null; [System.Management.Automation.Language.Parser]::ParseFile('"
             f"{SCRIPT}', [ref]$null, [ref]$e) | Out-Null; $e.Count")
    r = subprocess.run(["pwsh", "-NoProfile", "-Command", orden], capture_output=True, text=True)
    assert r.stdout.strip() == "0", r.stdout + r.stderr


def test_espera_tambien_a_los_lotes():
    """Con ofertas en un lote, el PC no se duerme: sin el worker no se recogen ni sale el siguiente."""
    assert "analisis = 'en_lote'" in SCRIPT.read_text(encoding="utf-8")


def test_el_numero_de_pasadas_a_la_vez_se_ajusta_en_env():
    compose = (SCRIPT.parents[1] / "docker-compose.yml").read_text(encoding="utf-8")
    ingestor = compose.split("\n  ingestor:")[1].split("\n  ingestor-navegador:")[0]
    assert "HORMA_INGESTA_MAX_PASADAS: ${HORMA_INGESTA_MAX_PASADAS:-4}" in ingestor


def test_espera_a_las_que_vencen_pronto_y_no_da_por_terminada_una_pasada_incompleta():
    """5b (D-279): sin «Pasada terminada.» falso: cuenta las fuentes por vencer y nombra las sin cerrar."""
    s = SCRIPT.read_text(encoding="utf-8")
    for trozo in ("interval '30 minutes'", "string_agg(f.nombre", "not u.completa",
                  "con fuentes sin cerrar completas"):
        assert trozo in s, trozo


def test_la_tarea_se_registra_con_la_ventana_minimizada():
    s = SCRIPT.read_text(encoding="utf-8")
    assert "-WindowStyle Minimized" in s
