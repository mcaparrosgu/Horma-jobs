"""Spec 018 · T10 y T11 (RF-18.11 a 18.13): guiones del servidor, imágenes en la CI y publicar.
Sin Docker ni red: `docker` y `curl` son simulados con guiones en el PATH; el repositorio de origen es local."""
# ruff: noqa: E501
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
DEPLOY = RAIZ / "deploy"


def _bash() -> str:
    for c in (r"C:\Program Files\Git\bin\bash.exe", "/usr/bin/bash", "/bin/bash"):
        if Path(c).exists():
            return c
    pytest.skip("No hay bash")


BASH = _bash()
GUIONES = sorted(DEPLOY.glob("*.sh"))


def _p(ruta: Path) -> str:
    return ruta.as_posix()


# ---------- T10: los guiones ----------
@pytest.mark.parametrize("guion", GUIONES, ids=lambda g: g.name)
def test_los_guiones_tienen_sintaxis_valida(guion):
    r = subprocess.run([BASH, "-n", _p(guion)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.mark.skipif(shutil.which("shellcheck") is None, reason="shellcheck solo está en la CI")
def test_shellcheck_limpio():
    r = subprocess.run(["shellcheck", "-x", "-P", "SCRIPTDIR", *map(str, GUIONES)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_el_servidor_se_endurece_sin_contrasena_ni_root_y_con_tres_puertos():
    s = (DEPLOY / "preparar-servidor.sh").read_text(encoding="utf-8")
    assert "PasswordAuthentication no" in s and "PermitRootLogin no" in s
    assert "for puerto in 22 80 443; do" in s
    assert "ufw status | grep -qE '^22/tcp on wg0'" in s  # no reabre el 22 si cerrar-22.sh ya lo cerró
    assert s.count("ufw allow") == 1  # solo el bucle de 22, 80 y 443


def test_age_se_instala_oficial_fijado_y_con_su_sha256_no_por_apt():
    """D-371: las copias se cifran con claves poscuánticas (`age1pq…`, age ≥ 1.3); el `age` de Ubuntu 24.04 es el 1.1.1."""
    s = (DEPLOY / "preparar-servidor.sh").read_text(encoding="utf-8")
    version = re.search(r'^AGE_VERSION="(\d+)\.(\d+)\.\d+"', s, re.M)
    assert version and (int(version[1]), int(version[2])) >= (1, 3)
    assert re.search(r'^AGE_SHA256="[0-9a-f]{64}"', s, re.M)
    assert "sha256sum -c" in s and "github.com/FiloSottile/age/releases/download/" in s
    assert re.search(r"^instalar .*\bage\b", s, re.M) is None  # fuera de la lista de paquetes de apt


# ---------- T11: imágenes en la CI ----------
def test_el_flujo_de_desplegar_solo_corre_en_main_y_tras_la_ci():
    f = yaml.safe_load((RAIZ / ".github/workflows/desplegar.yml").read_text(encoding="utf-8"))
    disparo = f.get("on", f.get(True))
    assert set(disparo) == {"workflow_run"}
    assert disparo["workflow_run"]["workflows"] == ["CI"] and disparo["workflow_run"]["branches"] == ["main"]
    assert "success" in f["jobs"]["imagenes"]["if"] and "push" in f["jobs"]["imagenes"]["if"]
    assert f["jobs"]["publicar"]["needs"] == "imagenes"
    assert f["jobs"]["publicar"]["environment"] == "produccion"


def test_sin_servidor_el_paso_de_publicar_se_salta_y_no_falla():
    """8-dic: sin SERVIDOR_HOST (parte 2 sin hacer) el flujo fallaba en cada fusión y mandaba un correo."""
    f = yaml.safe_load((RAIZ / ".github/workflows/desplegar.yml").read_text(encoding="utf-8"))
    publicar = f["jobs"]["publicar"]
    assert publicar["env"]["SERVIDOR_HOST"] == "${{ secrets.SERVIDOR_HOST }}"
    por_nombre = {p["name"]: p for p in publicar["steps"]}
    ssh = next(p for n, p in por_nombre.items() if n.startswith("Publicar por SSH"))
    assert ssh["if"] == "env.SERVIDOR_HOST != ''"


def test_las_imagenes_no_llevan_env_ni_data():
    ignorado = (RAIZ / ".dockerignore").read_text(encoding="utf-8").split()
    assert ".env" in ignorado and ".env.*" in ignorado and "data" in ignorado
    for df in (RAIZ / "Dockerfile", RAIZ / "docker/navegador.Dockerfile"):
        for linea in df.read_text(encoding="utf-8").splitlines():
            if linea.startswith("COPY ") and "--from" not in linea:
                origen = linea.split()[1:-1]
                assert not [o for o in origen if o.startswith((".env", "data", "docs", "."))], linea


def test_el_compose_de_produccion_usa_la_imagen_del_sha_y_no_construye():
    s = (RAIZ / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert s.count("horma:${HORMA_VERSION:?") == 3 and "horma-navegador:${HORMA_VERSION:?" in s


# ---------- T11: publicar.sh con docker simulado ----------
STUB_DOCKER = """#!/usr/bin/env bash
echo "${HORMA_VERSION:-} | $*" >> "$STUB_LOG"
case "$*" in
  *login*) cat > "$STUB_LOGIN"; exit 0 ;;
  *pg_dump*) echo volcado ;;
  *ejecuciones_ingesta*) [ -z "${STUB_BASE_MUDA:-}" ] || exit 1
                         if [ "$(grep -c ejecuciones_ingesta "$STUB_LOG")" -le "${STUB_EN_MARCHA:-0}" ]; then echo "sae, lanbide"; else echo; fi ;;
  *alembic*) exit "${STUB_MIGRA_RC:-0}" ;;
  "image prune"*) exit "${STUB_LIMPIEZA_RC:-0}" ;;
  *sha256sum*) if [ -n "${STUB_CADDY_VIEJO:-}" ] && { [ -n "${STUB_CADDY_ATASCADO:-}" ] || ! grep -q force-recreate "$STUB_LOG"; }; then
                 echo "0000 /etc/caddy/Caddyfile"; else sha256sum "$HORMA_DIR/Caddyfile"; fi ;;
  *urlopen*) grep -qxF "$(cat "$STUB_ESTADO" 2>/dev/null)" <<< "${STUB_ROTAS:-}" && exit 1; exit 0 ;;
  *" up "*) echo "$HORMA_VERSION" > "$STUB_ESTADO" ;;
esac
"""
STUB_CURL = '#!/usr/bin/env bash\necho "curl $*" >> "$STUB_LOG"\n'


def _git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def servidor(tmp_path):
    origen = tmp_path / "origen"
    origen.mkdir()
    _git(origen, "init", "-q", "-b", "main")
    shutil.copytree(DEPLOY, origen / "deploy")
    (origen / "Caddyfile").write_text("localhost {\n}\n", newline="\n")
    shas = {}
    for v in ("A", "B", "C"):  # A y B, de main; C, de otra rama
        if v == "C":
            _git(origen, "switch", "-q", "-c", "otra")
        (origen / "version-codigo").write_text(v)
        _git(origen, "add", "-A")
        _git(origen, "commit", "-q", "-m", v)
        shas[v] = _git(origen, "rev-parse", "HEAD")
    _git(origen, "switch", "-q", "main")
    horma = tmp_path / "horma"
    _git(tmp_path, "clone", "-q", str(origen), str(horma))
    _git(horma, "fetch", "-q", "origin", "otra")  # C existe en el servidor pero no es de main
    _git(horma, "checkout", "-q", "--detach", shas["A"])
    (horma / ".env.produccion").write_text("POSTGRES_USER=horma\nPOSTGRES_DB=horma\nHORMA_LATIDO_URL=http://aviso.test/x\n"
                                          "GHCR_USUARIA=mar\nGHCR_TOKEN=ghp_token_de_prueba\n")
    for f in ("docker-compose.yml", "docker-compose.prod.yml"):
        (horma / f).write_text("")
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for n, c in (("docker", STUB_DOCKER), ("curl", STUB_CURL)):
        (bin_ / n).write_text(c, newline="\n")
        (bin_ / n).chmod(0o755)  # en Linux el simulado ha de ser ejecutable
    log = tmp_path / "log.txt"
    log.write_text("")
    env = {**os.environ, "PATH": _p(bin_) + os.pathsep + os.environ["PATH"], "HORMA_DIR": _p(horma),
           "STUB_LOG": _p(log), "STUB_ESTADO": _p(tmp_path / "estado"), "HORMA_SALUD_ESPERA": "0",
           "HORMA_SALUD_INTENTOS": "2", "HORMA_ESPERA_PAUSA": "0", "HORMA_ESPERA_INTENTOS": "3", "STUB_LOGIN": _p(tmp_path / "login-stdin"), "HORMA_CURL": _p(bin_ / "curl")}

    class S:
        pass
    s = S()
    s.shas, s.horma, s.env, s.log = shas, horma, env, log

    def publicar(sha, **extra):
        return subprocess.run([BASH, _p(horma / "deploy/publicar.sh"), sha], env={**env, **extra},
                              capture_output=True, text=True)
    s.publicar = publicar
    s.version = lambda: (horma / "version").read_text().strip() if (horma / "version").exists() else None
    s.llamadas = lambda: log.read_text()
    return s


def test_publica_la_version_y_la_anota(servidor):
    r = servidor.publicar(servidor.shas["A"])
    assert r.returncode == 0, r.stderr
    assert servidor.version() == servidor.shas["A"]
    ll = servidor.llamadas()
    assert "pg_dump" in ll and "alembic upgrade head" in ll and " up -d" in ll
    assert (servidor.horma / "copias-locales/previa.dump").exists()
    # Primera publicación: Postgres se levanta antes del volcado
    assert ll.index("up -d --wait postgres") < ll.index("pg_dump")


def test_una_b_que_no_responde_deja_a_en_marcha_y_da_el_latido_de_fallo(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    r = servidor.publicar(servidor.shas["B"], STUB_ROTAS=servidor.shas["B"])
    assert r.returncode != 0
    assert servidor.version() == servidor.shas["A"]
    assert (servidor.horma / "version-codigo").read_text() == "A"  # el código del servidor vuelve a A
    assert (servidor.env["STUB_ESTADO"] and Path(servidor.env["STUB_ESTADO"]).read_text().strip() == servidor.shas["A"])
    assert "curl" in servidor.llamadas() and "/fail" in servidor.llamadas()


def test_una_migracion_que_falla_no_publica(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    antes = servidor.llamadas().count(" up -d --remove-orphans")
    r = servidor.publicar(servidor.shas["B"], STUB_MIGRA_RC="1")
    assert r.returncode != 0
    assert servidor.llamadas().count(" up -d --remove-orphans") == antes
    assert servidor.version() == servidor.shas["A"] and "/fail" in servidor.llamadas()


def test_publicar_el_sha_anterior_vuelve_atras_sin_migrar(servidor):
    for v in "AB":
        assert servidor.publicar(servidor.shas[v]).returncode == 0
    migraciones = servidor.llamadas().count("alembic")
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    assert servidor.llamadas().count("alembic") == migraciones
    assert servidor.version() == servidor.shas["A"]


def test_un_sha_que_no_es_de_main_se_niega(servidor):
    r = servidor.publicar(servidor.shas["C"])
    assert r.returncode == 4 and servidor.version() is None
    assert " up -d --remove-orphans" not in servidor.llamadas()


def test_solo_acepta_un_sha_completo_y_lee_el_de_ssh(servidor):
    assert servidor.publicar("main; rm -rf /").returncode == 2
    r = subprocess.run([BASH, _p(servidor.horma / "deploy/publicar.sh")],
                       env={**servidor.env, "SSH_ORIGINAL_COMMAND": servidor.shas["A"]}, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_las_imagenes_privadas_se_bajan_con_login_y_el_token_no_va_en_los_argumentos(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    ll = servidor.llamadas()
    assert "login ghcr.io -u mar --password-stdin" in ll
    assert "ghp_token_de_prueba" not in ll  # el token entra por la entrada estándar, no por la línea de órdenes
    assert (servidor.horma.parent / "login-stdin").read_text() == "ghp_token_de_prueba"
    assert ll.index("login") < ll.index(" pull")


def test_el_flujo_levanta_el_tunel_de_wireguard_antes_del_ssh():
    f = yaml.safe_load((RAIZ / ".github/workflows/desplegar.yml").read_text(encoding="utf-8"))
    pasos = f["jobs"]["publicar"]["steps"]
    nombres = [p["name"] for p in pasos]
    assert nombres.index("Túnel de WireGuard") < next(i for i, n in enumerate(nombres) if n.startswith("Publicar por SSH"))
    assert "WG_CI_CONF" in f["jobs"]["publicar"]["env"]


def test_si_caddy_ve_un_caddyfile_viejo_se_recrea_solo_caddy(servidor):
    """19-dic: tras publicar, Caddy seguía con el Caddyfile anterior y la trastienda quedó abierta."""
    r = servidor.publicar(servidor.shas["A"], STUB_CADDY_VIEJO="1")
    assert r.returncode == 0, r.stderr
    ll = servidor.llamadas()
    assert "up -d --no-deps --force-recreate caddy" in ll and "se recrea" in r.stderr


def test_si_caddy_ya_tiene_el_caddyfile_publicado_no_se_recrea(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    assert "force-recreate" not in servidor.llamadas()


def test_si_caddy_sigue_sin_el_caddyfile_tras_recrearlo_la_publicacion_falla_y_avisa(servidor):
    r = servidor.publicar(servidor.shas["A"], STUB_CADDY_VIEJO="1", STUB_CADDY_ATASCADO="1")
    assert r.returncode == 7
    assert "/fail" in servidor.llamadas()


# ---------- D-418 (P1): no reiniciar con una fuente en marcha ----------
def test_espera_a_que_no_haya_una_fuente_en_marcha_justo_antes_de_reiniciar(servidor):
    r = servidor.publicar(servidor.shas["A"], STUB_EN_MARCHA="2")
    assert r.returncode == 0, r.stderr
    ll = servidor.llamadas()
    assert ll.count("e.estado = 'en_curso'") == 3 and "fuente en marcha" in r.stderr
    assert ll.index("alembic") < ll.index("ejecuciones_ingesta")
    assert ll.rindex("ejecuciones_ingesta") < ll.index("up -d --remove-orphans")


@pytest.mark.parametrize("extra", [{"STUB_EN_MARCHA": "99"}, {"STUB_BASE_MUDA": "1"}], ids=["en-marcha", "sin-respuesta"])
def test_si_se_agota_la_espera_no_reinicia_sigue_la_anterior_y_avisa(servidor, extra):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    reinicios = servidor.llamadas().count("up -d --remove-orphans")
    r = servidor.publicar(servidor.shas["B"], **extra)
    assert r.returncode == 8, r.stderr
    assert servidor.llamadas().count("up -d --remove-orphans") == reinicios
    assert servidor.version() == servidor.shas["A"] and (servidor.horma / "version-codigo").read_text() == "A"
    assert "/fail" in servidor.llamadas() and "no se reinicia" in r.stderr
    assert "basta con relanzar el job" in r.stderr
    assert ("sae, lanbide" if "STUB_EN_MARCHA" in extra else "la base no contesta") in r.stderr.splitlines()[-1]


# ---------- Limpieza de imágenes (29-dic: 91 imágenes viejas, disco al 94 %) ----------
LIMPIEZA = "image prune -a -f --filter until=48h"


def test_tras_publicar_borra_las_imagenes_sin_uso_de_mas_de_48_horas(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    ll = servidor.llamadas()
    assert ll.count(LIMPIEZA) == 1 and ll.index("up -d --remove-orphans") < ll.index(LIMPIEZA)
    assert "--volumes" not in ll and "system prune" not in ll


def test_una_publicacion_que_no_sale_no_borra_imagenes(servidor):
    assert servidor.publicar(servidor.shas["A"]).returncode == 0
    assert servidor.publicar(servidor.shas["B"], STUB_ROTAS=servidor.shas["B"]).returncode != 0
    assert servidor.llamadas().count(LIMPIEZA) == 1  # solo la de A


def test_si_la_limpieza_falla_la_publicacion_vale_igual(servidor):
    r = servidor.publicar(servidor.shas["A"], STUB_LIMPIEZA_RC="1")
    assert r.returncode == 0, r.stderr
    assert servidor.version() == servidor.shas["A"] and "/fail" not in servidor.llamadas()
    assert "no se han podido borrar" in r.stderr
