"""Spec 018 · T10 y T12 (RF-18.11, 18.14, 18.15): `preparar-servidor.sh`, `copia.sh` y `restaurar.sh` ejecutados de verdad en
contenedores (Debian; Postgres 16 con un almacén S3 de rclone y claves `age` de usar y tirar). Solo con HORMA_PRUEBAS_DOCKER=1 (la CI lo pone)."""
# ruff: noqa: E501
import os
import subprocess
import uuid
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(os.environ.get("HORMA_PRUEBAS_DOCKER") != "1", reason="Pruebas con Docker: HORMA_PRUEBAS_DOCKER=1")


def _docker(*args, entrada=None, check=True, timeout=600):
    r = subprocess.run(["docker", *args], input=entrada.encode() if entrada else None, capture_output=True,
                       timeout=timeout)  # bytes: en Windows el modo texto cambiaría los saltos de línea
    r.stdout, r.stderr = r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    if check and r.returncode != 0:
        raise AssertionError(f"docker {' '.join(args[:3])}…\n{r.stdout}\n{r.stderr}")
    return r


PREPARAR = r"""
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates >/dev/null
mkdir -p /stubs
for c in docker systemctl; do printf '#!/bin/sh\nexit 0\n' > /stubs/$c; done
printf '#!/bin/sh\necho "ufw $*" >> /tmp/ufw.log\n' > /stubs/ufw
chmod +x /stubs/*; export PATH=/stubs:$PATH
git config --system --add safe.directory '*'; git config --system user.email t@t; git config --system user.name t
git init -q /origen && cd /origen && touch a && git add a && git commit -q -m a && cd /
export HORMA_REPO_URL=/origen HORMA_CLAVE_SSH='ssh-ed25519 AAAAmar mar' HORMA_CLAVE_PUBLICAR='ssh-ed25519 AAAAci ci'
snap() { find /etc/ssh /etc/sudoers.d /home/horma /srv/horma /etc/systemd /etc/apt/apt.conf.d -type f -exec sha256sum {} + | sort | sha256sum | cut -c1-16; }
bash /deploy/preparar-servidor.sh >/dev/null; echo "SNAP1 $(snap)"
bash /deploy/preparar-servidor.sh >/dev/null; echo "SNAP2 $(snap)"
echo "SSHD $(tr '\n' ' ' < /etc/ssh/sshd_config.d/00-horma.conf)"
echo "PUERTOS $(grep '^ufw allow' /tmp/ufw.log | sort -u | tr '\n' ',')"
echo "ENV $(stat -c %a /srv/horma/.env.produccion) $(grep -c '^SESSION_SECRET=.\{32,\}' /srv/horma/.env.produccion)"
echo "CLAVES $(cat /home/horma/.ssh/authorized_keys | tr '\n' '|')"
echo "TEMPORIZADOR $(ls /etc/systemd/system | tr '\n' ' ')"
echo "SUDO $(cat /etc/sudoers.d/horma) $(stat -c %a /etc/sudoers.d/horma) $(visudo -c >/dev/null 2>&1 && echo valido)"
echo "AGE $(age --version)"
age-keygen -o /pq1 2>/dev/null; age-keygen -o /pq2 2>/dev/null; echo hola > /pq.txt
age -R <(age-keygen -y /pq1; age-keygen -y /pq2) -o /pq.age /pq.txt
echo "PQ $(age-keygen -y /pq1 | cut -c1-6) $(age -d -i /pq1 /pq.age) $(age -d -i /pq2 /pq.age)"
"""


def test_preparar_servidor_en_un_debian_se_puede_repetir_y_endurece():
    r = _docker("run", "--rm", "-v", f"{RAIZ / 'deploy'}:/deploy:ro", "debian:bookworm", "bash", "-c", PREPARAR)
    s = dict(x.split(" ", 1) for x in r.stdout.splitlines() if " " in x)
    assert s["SNAP1"] == s["SNAP2"], "la segunda ejecución cambió algo"
    assert "PasswordAuthentication no" in s["SSHD"] and "PermitRootLogin no" in s["SSHD"]
    assert s["PUERTOS"].strip() == "ufw allow 22/tcp,ufw allow 443/tcp,ufw allow 80/tcp,"
    assert s["ENV"].strip() == "600 1"
    assert 'command="/srv/horma/deploy/publicar.sh",restrict ssh-ed25519 AAAAci' in s["CLAVES"]
    assert "horma-copia.timer" in s["TEMPORIZADOR"]
    # D-372: horma administra con sudo sin contraseña; root sigue sin entrar por SSH
    assert s["SUDO"].strip() == "horma ALL=(ALL) NOPASSWD:ALL 440 valido"
    # D-371: `age` oficial y fijado; las copias se pueden cifrar a dos claves poscuánticas y abrir con cualquiera
    assert s["AGE"].strip().lstrip("v") == "1.4.0"
    assert s["PQ"].strip() == "age1pq hola hola"


COPIAS = r"""
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq --no-install-recommends age rclone curl unzip ca-certificates >/dev/null
until pg_isready -q; do sleep 1; done
export PGUSER=postgres POSTGRES_USER=postgres POSTGRES_DB=horma HORMA_PG_CMD=env HORMA_DIR=/srv/horma
psql -q -c 'create database horma' ; psql -q -d horma -c "create table cv (id int primary key, nombre text); insert into cv select g, 'cv'||g from generate_series(1,50) g; create table ofertas (id int primary key); insert into ofertas select generate_series(1,200);"
mkdir -p /srv/horma /datos/archivos && cd /datos/archivos && echo uno > 1.pdf && mkdir sub && echo dos > sub/2.pdf
export HORMA_ARCHIVOS_CMD='tar -C /datos/archivos -cf - .'
age-keygen -o /k1 2>/dev/null; age-keygen -o /k2 2>/dev/null; age-keygen -o /k3 2>/dev/null
{ age-keygen -y /k1; age-keygen -y /k2; } > /srv/horma/claves-copia.pub
export RCLONE_CONFIG_ALMACEN_TYPE=s3 RCLONE_CONFIG_ALMACEN_PROVIDER=Minio RCLONE_CONFIG_ALMACEN_ACCESS_KEY_ID=minio RCLONE_CONFIG_ALMACEN_SECRET_ACCESS_KEY=minio12345 RCLONE_CONFIG_ALMACEN_ENDPOINT=http://127.0.0.1:9000
export HORMA_ALMACEN=almacen:copias-prueba HORMA_LATIDO_URL=http://aviso.test/x HORMA_CURL=/stubs/curl
# el rclone de Debian es viejo y no sabe servir S3: uno nuevo, aparte, hace de almacén
curl -fsSL https://downloads.rclone.org/rclone-current-linux-amd64.zip -o /tmp/r.zip && unzip -q -j /tmp/r.zip '*/rclone' -d /opt
mkdir -p /s3data; (/opt/rclone serve s3 /s3data --auth-key minio,minio12345 --addr 127.0.0.1:9000 >/tmp/s3.log 2>&1 &); sleep 3
rclone mkdir almacen:copias-prueba
mkdir -p /stubs; printf '#!/bin/sh\necho "curl $*" >> /tmp/latidos.log\n' > /stubs/curl; chmod +x /stubs/curl
# una copia vieja (20 días) que debe borrarse
echo viejo > /tmp/viejo; touch -d '20 days ago' /tmp/viejo; rclone copyto /tmp/viejo almacen:copias-prueba/copias/horma-viejo.tar.age

echo 'HORMA_CLAVE_DATOS=clave-maestra-de-prueba' > /srv/horma/.env.produccion
bash /deploy/copia.sh 2>/dev/null; echo "COPIA_RC $?"
echo "LATIDOS $(tr '\n' ',' < /tmp/latidos.log)"
echo "LISTA $(rclone lsf almacen:copias-prueba/copias | tr '\n' ' ')"
copia=$(rclone lsf almacen:copias-prueba/copias | grep -v viejo | head -1)
rclone copyto "almacen:copias-prueba/copias/$copia" /tmp/copia.age
for k in k1 k2 k3; do age -d -i /$k -o /dev/null /tmp/copia.age 2>/dev/null && echo "ABRE $k" || echo "NOABRE $k"; done
age -d -o /dev/null /tmp/copia.age </dev/null 2>/dev/null && echo "ABRE sin-clave" || echo "NOABRE sin-clave"
bash /deploy/restaurar.sh --clave /k2 "$copia" restaurada --documentos /tmp/docs-restaurados 2>&1 | sed 's/^/R: /'
echo "RESTAURAR_RC ${PIPESTATUS[0]}"
# la clave maestra del .env.produccion no viaja en la copia (spec 015, RF-15.38)
echo "CLAVE $(age -d -i /k1 /tmp/copia.age | tar -xOf - | grep -ac clave-maestra-de-prueba || true)"
echo "FILAS $(psql -At -d restaurada -c 'select (select count(*) from cv), (select count(*) from ofertas)')"
rc=0; bash /deploy/restaurar.sh --clave /k1 "$copia" horma >/dev/null 2>&1 || rc=$?; echo "PROD_RC $rc"
# disco al 85 %
printf '#!/bin/sh\nprintf "Filesystem 1K-blocks Used Available Use%% Mounted\\n/dev/x 100 85 15 85%% /srv\\n"\n' > /stubs/df; chmod +x /stubs/df
: > /tmp/latidos.log; PATH=/stubs:$PATH bash /deploy/copia.sh 2>/dev/null || true
echo "LATIDOS_DISCO $(tr '\n' ',' < /tmp/latidos.log)"
"""


def test_copia_cifrada_con_dos_claves_restaura_y_se_niega_con_produccion():
    sufijo = uuid.uuid4().hex[:8]
    pg = f"pg-{sufijo}"
    try:  # el almacén S3 es `rclone serve s3` dentro del mismo contenedor (MinIO ya no se publica en los registros)
        _docker("run", "-d", "--rm", "--name", pg, "-e", "POSTGRES_HOST_AUTH_METHOD=trust",
                "-v", f"{RAIZ / 'deploy'}:/deploy:ro", "postgres:16")
        r = _docker("exec", "-i", pg, "bash", "-s", entrada=COPIAS)
    finally:
        _docker("rm", "-f", pg, check=False)
    s = r.stdout
    assert "COPIA_RC 0" in s
    assert "LATIDOS curl -fsS -m 10 --retry 2 -o /dev/null http://aviso.test/x," in s  # latido bueno, no de fallo
    assert "horma-viejo" not in s.split("LISTA ")[1].splitlines()[0], "la de 20 días debía borrarse"
    assert "ABRE k1" in s and "ABRE k2" in s and "NOABRE k3" in s and "NOABRE sin-clave" in s
    assert "CLAVE 0" in s.splitlines()
    assert "RESTAURAR_RC 0" in s and "filas por tabla: iguales" in s and "huellas de documentos: iguales (2 archivos)" in s
    assert "FILAS 50|200" in s
    assert "PROD_RC 3" in s
    assert "http://aviso.test/x/fail" in s.split("LATIDOS_DISCO ")[1]
