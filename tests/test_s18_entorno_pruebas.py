"""Spec 018 · T20 (D-435): el entorno de pruebas, en el mismo servidor y sin poder tocar la Horma real.
Sin Docker ni red: se leen los archivos y `docker` es un guion simulado en el PATH."""
# ruff: noqa: E501
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from test_s18_publicar import BASH, _p

RAIZ = Path(__file__).resolve().parent.parent


class _Compose(yaml.SafeLoader):
    """Las marcas `!reset` y `!override` de Compose."""


_Compose.add_multi_constructor("!", lambda cargador, _marca, nodo: None)


def _compose(nombre: str) -> dict:
    return yaml.load((RAIZ / nombre).read_text(encoding="utf-8"), Loader=_Compose)  # noqa: S506


def test_es_otro_proyecto_con_sus_servicios_su_base_y_sus_limites():
    c = _compose("docker-compose.pruebas.yml")
    assert c["name"] == "horma-pruebas"
    assert set(c["services"]) == {"pruebas-postgres", "pruebas-api", "pruebas-worker"}
    for nombre, s in c["services"].items():
        assert "ports" not in s, nombre
        assert s["mem_limit"] and s["restart"] == "unless-stopped", nombre
        assert s["oom_score_adj"] > 0, nombre   # sin memoria, cae antes que la Horma real


def test_no_alcanza_la_red_de_la_horma_real_y_no_se_llama_como_ella():
    """En la red compartida con Caddy, un servicio `api` de más haría que el tráfico real pudiera acabar aquí."""
    c = _compose("docker-compose.pruebas.yml")
    en_el_borde = [n for n, s in c["services"].items() if "borde" in s.get("networks", [])]
    assert en_el_borde == ["pruebas-api"]
    assert c["networks"]["borde"] == {"external": True, "name": "horma-borde"}
    prod = _compose("docker-compose.prod.yml")
    assert prod["networks"]["borde"]["name"] == "horma-borde"
    assert [n for n, s in prod["services"].items() if "borde" in (s.get("networks") or {})] == ["caddy"]


def test_el_entorno_de_ejemplo_no_puede_gastar_ni_enviar():
    lineas = (RAIZ / ".env.pruebas.example").read_text(encoding="utf-8").splitlines()
    env = dict(x.split("=", 1) for x in lineas if "=" in x and not x.startswith("#"))
    assert env["ANTHROPIC_API_KEY"] == "" and env["HORMA_ENTRADA"] == "cerrada"
    for clave in env:
        assert not clave.startswith(("APIFY", "SMTP", "AWS_", "SENTRY", "HORMA_BUZON", "ADZUNA")), clave


def _rutas_admin(bloque: str) -> list[str]:
    cuerpo = re.search(r"@admin \{\n(.*?)\n\t\}", bloque, re.S)[1]
    return sorted(r for linea in cuerpo.splitlines() for r in linea.split()[1:])


def test_caddy_sirve_las_pruebas_en_su_subdominio_con_la_trastienda_igual_de_cerrada():
    caddy = (RAIZ / "Caddyfile").read_text(encoding="utf-8")
    real, pruebas = caddy.split("\n# Entorno de pruebas")
    assert "{$HORMA_DOMINIO_PRUEBAS:pruebas.localhost} {" in pruebas   # sin DNS, no pide certificado fuera
    assert _rutas_admin(pruebas) == _rutas_admin(real)
    assert "not remote_ip 10.77.0.0/24" in pruebas and "reverse_proxy pruebas-api:8000" in pruebas
    assert "reverse_proxy api:8000" not in pruebas and "noindex" in pruebas
    assert _compose("docker-compose.prod.yml")["services"]["caddy"]["environment"]["HORMA_DOMINIO_PRUEBAS"]


STUB = '#!/usr/bin/env bash\necho "${HORMA_VERSION:-} | $*" >> "$STUB_LOG"\ncase "$*" in *"network inspect"*) exit "${STUB_SIN_RED:-0}" ;; esac\n'


@pytest.fixture
def servidor(tmp_path):
    horma = tmp_path / "horma"
    shutil.copytree(RAIZ / "deploy", horma / "deploy")
    shutil.copy(RAIZ / ".env.pruebas.example", horma / ".env.pruebas.example")
    (horma / "version").write_text("a" * 40 + "\n", newline="\n")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for n, c in (("docker", STUB), ("df", '#!/usr/bin/env bash\necho "Use%"; echo " ${STUB_DISCO:-40}%"\n')):
        (bin_ / n).write_text(c, newline="\n")
        (bin_ / n).chmod(0o755)
    log = tmp_path / "log.txt"
    log.write_text("")
    env = {**os.environ, "PATH": _p(bin_) + os.pathsep + os.environ["PATH"], "HORMA_DIR": _p(horma), "STUB_LOG": _p(log)}

    def pruebas(*args, **extra):
        return subprocess.run([BASH, _p(horma / "deploy/pruebas.sh"), *args], env={**env, **extra},
                              capture_output=True, text=True, encoding="utf-8")

    return pruebas, horma, log


def _env(horma) -> dict:
    return dict(x.split("=", 1) for x in (horma / ".env.pruebas").read_text(encoding="utf-8").splitlines()
                if "=" in x and not x.startswith("#"))


def test_la_primera_vez_genera_secretos_propios_sin_enseñarlos_y_no_arranca(servidor):
    pruebas, horma, log = servidor
    r = pruebas("subir")
    assert r.returncode == 2 and "GOOGLE_CLIENT_ID" in r.stderr
    env = _env(horma)
    secretos = [env[k] for k in ("POSTGRES_PASSWORD", "HORMA_APP_PASSWORD", "HORMA_MIGRADOR_PASSWORD",
                                 "SESSION_SECRET", "HORMA_CLAVE_DATOS")]
    assert len(set(secretos)) == 5 and all(len(x) >= 32 for x in secretos)
    assert not any(x in r.stdout + r.stderr for x in secretos)
    assert env["HORMA_APP_PASSWORD"] not in env["DATABASE_URL_MIGRACIONES"]
    assert env["HORMA_MIGRADOR_PASSWORD"] + "@pruebas-postgres:5432" in env["DATABASE_URL_MIGRACIONES"]
    assert "compose" not in log.read_text()


def test_repetir_no_cambia_los_secretos_y_con_google_migra_y_arranca_solo_las_pruebas(servidor):
    pruebas, horma, log = servidor
    pruebas("subir")
    ruta = horma / ".env.pruebas"
    antes = ruta.read_text(encoding="utf-8")
    ruta.write_text(antes.replace("GOOGLE_CLIENT_ID=\n", "GOOGLE_CLIENT_ID=id\n")
                    .replace("GOOGLE_CLIENT_SECRET=\n", "GOOGLE_CLIENT_SECRET=secreto\n")
                    .replace("HORMA_CUENTAS_PRUEBA=\n", "HORMA_CUENTAS_PRUEBA=alguien@ejemplo.test\n"),
                    encoding="utf-8", newline="\n")
    r = pruebas("subir")
    assert r.returncode == 0, r.stderr
    assert _env(horma)["SESSION_SECRET"] == dict(x.split("=", 1) for x in antes.splitlines() if "=" in x)["SESSION_SECRET"]
    compose = [x for x in log.read_text().splitlines() if "| compose" in x]
    assert compose and all("-p horma-pruebas" in x and "docker-compose.pruebas.yml" in x for x in compose)
    assert not any("docker-compose.prod.yml" in x or ".env.produccion" in x for x in compose)
    assert all(x.startswith("a" * 40) for x in compose)
    migra = next(i for i, x in enumerate(compose) if "alembic upgrade head" in x)
    assert any("up -d" in x for x in compose[migra + 1:])


@pytest.mark.parametrize(("extra", "motivo"), [({"STUB_DISCO": "91"}, "disco"), ({"STUB_SIN_RED": "1"}, "horma-borde")])
def test_con_el_disco_lleno_o_sin_la_red_no_toca_nada(servidor, extra, motivo):
    pruebas, _, log = servidor
    r = pruebas("subir", **extra)
    assert r.returncode != 0 and motivo in r.stderr
    assert "compose" not in log.read_text()


def test_parar_y_borrar_solo_tocan_el_proyecto_de_pruebas(servidor):
    pruebas, horma, log = servidor
    pruebas("subir")
    assert pruebas("parar").returncode == 0 and pruebas("borrar").returncode == 0
    ordenes = [x for x in log.read_text().splitlines() if "| compose" in x]
    assert all("-p horma-pruebas" in x for x in ordenes)
    assert any(x.endswith(" stop") for x in ordenes) and any(x.endswith(" down -v") for x in ordenes)


def test_el_compose_de_pruebas_es_valido():
    if shutil.which("docker") is None:
        pytest.skip("Docker no está instalado")
    r = subprocess.run(["docker", "compose", "-p", "horma-pruebas", "--env-file", ".env.pruebas.example", "-f",
                        "docker-compose.pruebas.yml", "config", "--quiet"], cwd=RAIZ, capture_output=True, text=True,
                       env={**os.environ, "HORMA_VERSION": "a" * 40})
    assert r.returncode == 0, r.stderr
