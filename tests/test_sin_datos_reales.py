"""Spec 015, T12 (RF-15.27): ningún archivo con la marca de «datos reales» entra en el repositorio, y la marca
y la carpeta `.local/` están donde deben."""
import subprocess
from pathlib import Path

from horma import marca

RAIZ = Path(__file__).resolve().parent.parent
# Specs y docs nombran la marca; el código la arma por partes y este test no la lleva entera
EXENTOS = ("specs/", "docs/")


def con_marca(raiz: Path, archivos: list[str]) -> list[str]:
    """Los archivos de la lista (rutas relativas a `raiz`) que contienen la marca."""
    encontrados = []
    for ruta in archivos:
        if ruta.startswith(EXENTOS):
            continue
        try:
            if marca.MARCA in (raiz / ruta).read_text(encoding="utf-8", errors="ignore"):
                encontrados.append(ruta)
        except OSError:
            continue
    return encontrados


def test_ningun_archivo_versionado_lleva_la_marca_de_datos_reales():
    r = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True)
    assert con_marca(RAIZ, r.stdout.splitlines()) == []


def test_el_detector_encuentra_un_archivo_con_la_marca(tmp_path):
    (tmp_path / "caso.json").write_text(f'{{"{marca.CLAVE}": "{marca.MARCA}"}}', encoding="utf-8")
    (tmp_path / "limpio.json").write_text("{}", encoding="utf-8")
    assert con_marca(tmp_path, ["caso.json", "limpio.json"]) == ["caso.json"]


def test_local_esta_ignorado_por_git():
    r = subprocess.run(["git", "check-ignore", "-q", ".local/trazas/01-x.json"], cwd=RAIZ)
    assert r.returncode == 0
