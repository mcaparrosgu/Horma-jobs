"""018 T16 (D-328): las pantallas y la API de administración solo se sirven por la red privada WireGuard (10.77.0.0/24);
desde fuera, 404. Las rutas son las que llevan `exigir_admin` en `horma/web/routers/`."""
# ruff: noqa: E501
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
CADDYFILE_COMPLETO = (RAIZ / "Caddyfile").read_text(encoding="utf-8")
CADDYFILE = CADDYFILE_COMPLETO.split("\n# `www.`")[0]  # el bloque principal; el de `www.` se prueba aparte
ADMIN = ["/costes", "/envios", "/ingesta", "/catalogo", "/api/costes", "/api/costes/codigos", "/api/admin/envios/estado",
         "/api/ingesta/resumen", "/api/fuentes", "/api/claves", "/api/catalogo", "/api/ofertas", "/api/ofertas/total",
         "/api/matches/7/exportar"]
USUARIA = ["/", "/salud", "/static/app.js", "/api/envio", "/api/envio/registro", "/api/ofertas/propias",
           "/api/ofertas/7/original", "/api/recomendaciones", "/api/matches/7/puntuar", "/ofertas", "/perfil"]


def test_www_redirige_al_dominio_sin_www_conservando_la_ruta():
    """Supuesto técnico (D-262): redirección permanente (301) con la ruta y la consulta; el certificado de `www.` lo pide Caddy."""
    assert re.search(r"^www\.\{\$HORMA_DOMINIO:localhost\} \{\n\tredir https://\{\$HORMA_DOMINIO:localhost\}\{uri\} permanent\n\}", CADDYFILE_COMPLETO, re.M)


def test_la_red_privada_es_la_del_tunel():
    assert re.search(r"not remote_ip 10\.77\.0\.0/24", CADDYFILE)


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker no está instalado")
def test_desde_fuera_del_tunel_la_trastienda_da_404_y_lo_de_la_usuaria_sigue_igual():
    """Caddy real con la imagen de producción y un servidor de pega en lugar de la API. Quien pregunta desde dentro del
    contenedor viene de 127.0.0.1 (no del túnel)."""
    imagen = re.search(r"image:\s*(caddy:\S+)", (RAIZ / "docker-compose.prod.yml").read_text(encoding="utf-8"))[1]
    prueba = CADDYFILE.replace("reverse_proxy api:8000", 'respond "api" 200').replace(
        "{$HORMA_DOMINIO:localhost}", "http://:8099").replace("\tencode gzip\n", "")
    prueba = re.sub(r"\tlog \{.*?\n\t\}\n", "", prueba, flags=re.S)
    rutas = ADMIN + USUARIA
    orden = ("cp /tmp/c /etc/caddy/Caddyfile; caddy start --config /etc/caddy/Caddyfile >/dev/null 2>&1; sleep 2; "
             + "; ".join(f"echo {r} $(wget -q -S -O /dev/null http://127.0.0.1:8099{r} 2>&1 | head -1)" for r in rutas))
    r = subprocess.run(["docker", "run", "--rm", "--user", "root", "-v", "{}:/tmp/c:ro".format(_guardar(prueba)), imagen, "sh", "-c", orden],
                       capture_output=True, text=True, env={**__import__("os").environ, "MSYS_NO_PATHCONV": "1"})
    estados = {}
    for linea in r.stdout.splitlines():
        ruta, _, resto = linea.partition(" ")
        estados[ruta] = resto
    for ruta in ADMIN:
        assert "404" in estados.get(ruta, ""), f"{ruta} debería dar 404 fuera del túnel: {estados.get(ruta)!r} {r.stderr}"
    for ruta in USUARIA:
        assert "200" in estados.get(ruta, ""), f"{ruta} debería responder: {estados.get(ruta)!r} {r.stderr}"


def _guardar(texto: str) -> str:
    import tempfile
    f = tempfile.NamedTemporaryFile("w", suffix=".caddy", delete=False, encoding="utf-8", newline="\n")
    f.write(texto)
    f.close()
    return f.name
