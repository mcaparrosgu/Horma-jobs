"""018 + F27 H4 (RF-15.26): el registro de accesos de Caddy no guarda IP más de 30 días. Caddy 2.10 rota por tiempo con
`roll_interval`; antes solo rotaba a los 100 MiB y, con poco tráfico, el archivo activo guardaba IP de hace meses."""
# ruff: noqa: E501
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
CADDYFILE = (RAIZ / "Caddyfile").read_text(encoding="utf-8")


def _horas(valor: str) -> float:
    n, unidad = re.fullmatch(r"(\d+)(h|d)", valor).groups()
    return int(n) * (24 if unidad == "d" else 1)


def _opcion(nombre: str) -> str:
    m = re.search(rf"^\s*{nombre}\s+(\S+)", CADDYFILE, re.M)
    assert m, f"falta {nombre} en el Caddyfile"
    return m[1]


def test_el_archivo_activo_rota_cada_dia_como_mucho():
    assert _horas(_opcion("roll_interval")) <= 24


def test_lo_rotado_se_borra_a_los_30_dias_y_sin_tope_de_archivos():
    assert _horas(_opcion("roll_keep_for")) <= 720
    # `roll_keep` vale 10 de fábrica: con un archivo al día borraría a los 10 días, no a los 30 (no es un fallo,
    # pero RF-15.26 y la copia de seguridad cuentan con 30), así que se fija: sin tope de número, solo de edad.
    assert _opcion("roll_keep") == "-1"


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker no está instalado")
def test_caddy_acepta_el_caddyfile():
    """Con la imagen de producción: `roll_interval` no existe en la 2.10.2 (se comprobó el 15-dic), llega con la 2.11."""
    imagen = re.search(r"image:\s*(caddy:\S+)", (RAIZ / "docker-compose.prod.yml").read_text(encoding="utf-8"))[1]
    r = subprocess.run(
        ["docker", "run", "--rm", "-e", "HORMA_DOMINIO=localhost", "-v", f"{RAIZ / 'Caddyfile'}:/etc/caddy/Caddyfile:ro",
         imagen, "caddy", "adapt", "--config", "/etc/caddy/Caddyfile"],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "roll_interval" in r.stdout


def test_caddy_sin_root_tiene_sus_volumenes_preparados_antes_de_arrancar():
    """Primera publicación (18-dic): el volumen nuevo es de root y Caddy (usuario 1000) no podía abrir su registro."""
    import yaml

    class Lector(yaml.SafeLoader):  # Compose usa etiquetas propias (`!reset`, `!override`)
        pass

    Lector.add_multi_constructor("!", lambda lector, etiqueta, nodo: None)
    c = yaml.load((RAIZ / "docker-compose.prod.yml").read_text(encoding="utf-8"), Lector)["services"]
    assert c["caddy"]["user"] == "1000:1000"
    assert c["caddy"]["depends_on"]["caddy-permisos"]["condition"] == "service_completed_successfully"
    p = c["caddy-permisos"]
    assert p["user"] == "0:0" and "chown -R 1000:1000 /data /config" in p["command"] and p["restart"] == "no"
    assert set(p["volumes"]) == set(c["caddy"]["volumes"][1:])
