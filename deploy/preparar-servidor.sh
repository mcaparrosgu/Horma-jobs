#!/usr/bin/env bash
# Deja un servidor Debian/Ubuntu nuevo listo y endurecido (RF-18.11). Se puede repetir: la segunda vez no cambia nada.
# Como root:  HORMA_CLAVE_SSH='ssh-ed25519 AAAA… mar' [HORMA_CLAVE_PUBLICAR='ssh-ed25519 AAAA… ci'] ./preparar-servidor.sh
# HORMA_REPO_URL: de dónde se baja Horma (por defecto, el repositorio público).
set -euo pipefail

HORMA_REPO_URL="${HORMA_REPO_URL:-https://github.com/mcaparrosgu/Horma-jobs.git}"
HORMA_DIR="${HORMA_DIR:-/srv/horma}"
USUARIA="horma"

[ "$(id -u)" -eq 0 ] || { echo "Ejecútalo como root." >&2; exit 1; }
[ -n "${HORMA_CLAVE_SSH:-}" ] || { echo "Falta HORMA_CLAVE_SSH (tu clave pública de SSH)." >&2; exit 1; }

export DEBIAN_FRONTEND=noninteractive
APT_HECHO=0
instalar() {  # instalar <paquete>...: solo lo que falta
  local falta=() p
  for p in "$@"; do dpkg -s "$p" >/dev/null 2>&1 || falta+=("$p"); done
  [ "${#falta[@]}" -eq 0 ] && return 0
  if [ "$APT_HECHO" -eq 0 ]; then apt-get update -qq; APT_HECHO=1; fi
  apt-get install -y -qq --no-install-recommends "${falta[@]}"
}

# Escribe un archivo solo si cambia (así repetir el guion no toca nada).
escribir() {  # escribir <ruta> <modo>  (contenido por la entrada estándar)
  local ruta="$1" modo="$2" tmp
  tmp="$(mktemp)"; cat > "$tmp"
  if [ ! -f "$ruta" ] || ! cmp -s "$tmp" "$ruta"; then install -D -m "$modo" "$tmp" "$ruta"; fi
  rm -f "$tmp"
}

instalar ca-certificates curl gnupg git rclone unattended-upgrades cron sudo

# `age` oficial y fijado (D-371): el de Ubuntu 24.04 es el 1.1.1 y no entiende las claves poscuánticas `age1pq…` de Mar.
# Se baja de la versión oficial y se comprueba su SHA-256 antes de instalar nada. Hoy, solo x86_64 (el VPS de Netcup).
AGE_VERSION="1.4.0"
AGE_SHA256="63d2f666efd5456eff86c956449ecb322f2b6eb6c5a5af4714ebb318650867cd"  # age-v1.4.0-linux-amd64.tar.gz
if [ "$(age --version 2>/dev/null | sed 's/^v//')" != "$AGE_VERSION" ]; then
  [ "$(uname -m)" = "x86_64" ] || { echo "age fijado solo para x86_64; este servidor es $(uname -m)." >&2; exit 1; }
  age_tmp="$(mktemp -d)"
  curl -fsSL -o "$age_tmp/age.tar.gz" "https://github.com/FiloSottile/age/releases/download/v$AGE_VERSION/age-v$AGE_VERSION-linux-amd64.tar.gz"
  printf '%s  %s\n' "$AGE_SHA256" "$age_tmp/age.tar.gz" | sha256sum -c --quiet - \
    || { echo "El SHA-256 de age no coincide: no se instala." >&2; rm -rf "$age_tmp"; exit 1; }
  tar -xzf "$age_tmp/age.tar.gz" -C "$age_tmp"
  install -m 755 "$age_tmp/age/age" "$age_tmp/age/age-keygen" /usr/local/bin/
  rm -rf "$age_tmp"
fi
command -v ufw >/dev/null 2>&1 || instalar ufw

# Usuaria sin contraseña y con tu clave
id "$USUARIA" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$USUARIA"
install -d -m 700 -o "$USUARIA" -g "$USUARIA" "/home/$USUARIA/.ssh"
claves="/home/$USUARIA/.ssh/authorized_keys"
{
  printf '%s\n' "$HORMA_CLAVE_SSH"
  # Clave de publicar: solo puede lanzar publicar.sh con un SHA (RF-18.12)
  if [ -n "${HORMA_CLAVE_PUBLICAR:-}" ]; then
    printf 'command="%s/deploy/publicar.sh",restrict %s\n' "$HORMA_DIR" "$HORMA_CLAVE_PUBLICAR"
  fi
} | escribir "$claves" 600
chown "$USUARIA:$USUARIA" "$claves"

# Administración (D-372): `horma` usa sudo sin contraseña; root no entra por SSH. La clave de publicar (`restrict`) no llega a sudo.
escribir /etc/sudoers.d/horma 440 <<CFG
$USUARIA ALL=(ALL) NOPASSWD:ALL
CFG
visudo -cf /etc/sudoers.d/horma >/dev/null

# sshd: sin contraseña ni root. El 00- gana a lo que venga después.
escribir /etc/ssh/sshd_config.d/00-horma.conf 644 <<'CFG'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
CFG
if command -v sshd >/dev/null 2>&1; then
  sshd -t
  if command -v systemctl >/dev/null 2>&1; then systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true; fi
fi

# Cortafuegos: solo 22, 80 y 443
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
# Si `cerrar-22.sh` ya dejó el 22 solo por wg0, repetir este guion no lo reabre.
for puerto in 22 80 443; do
  if [ "$puerto" = 22 ] && ufw status | grep -qE '^22/tcp on wg0'; then continue; fi
  ufw allow "$puerto/tcp" >/dev/null
done
ufw --force enable >/dev/null

# Actualizaciones automáticas solo de seguridad (Debian y Ubuntu: es lo que trae por defecto)
escribir /etc/apt/apt.conf.d/20auto-upgrades 644 <<'CFG'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
CFG

# Docker y su plugin de Compose, del repositorio oficial
if ! command -v docker >/dev/null 2>&1; then
  # shellcheck source=/dev/null
  . /etc/os-release
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$ID $VERSION_CODENAME stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -qq; APT_HECHO=1
  instalar docker-ce docker-ce-cli containerd.io docker-compose-plugin
fi
getent group docker >/dev/null 2>&1 && usermod -aG docker "$USUARIA"

# Carpeta de Horma: el repositorio público (el Compose y los guiones llegan con cada publicación)
if [ ! -d "$HORMA_DIR/.git" ]; then
  install -d -o "$USUARIA" -g "$USUARIA" "$HORMA_DIR"
  su "$USUARIA" -c "git clone --quiet '$HORMA_REPO_URL' '$HORMA_DIR'"
fi

# Secretos: el archivo existe con permisos 600; los internos se generan aquí y no se imprimen.
env_prod="$HORMA_DIR/.env.produccion"
if [ ! -f "$env_prod" ]; then
  install -m 600 -o "$USUARIA" -g "$USUARIA" /dev/null "$env_prod"
  secreto() { head -c 48 /dev/urandom | base64 | tr -d '/+=\n' | head -c 40; }
  {
    echo "POSTGRES_USER=horma"
    echo "POSTGRES_DB=horma"
    echo "POSTGRES_PASSWORD=$(secreto)"
    echo "HORMA_APP_PASSWORD=$(secreto)"
    echo "HORMA_MIGRADOR_PASSWORD=$(secreto)"
    echo "SESSION_SECRET=$(secreto)"
  } >> "$env_prod"
fi
chmod 600 "$env_prod"; chown "$USUARIA:$USUARIA" "$env_prod"
# DATABASE_URL_MIGRACIONES se completa con la contraseña generada
if ! grep -q '^DATABASE_URL_MIGRACIONES=' "$env_prod"; then
  mig="$(grep '^HORMA_MIGRADOR_PASSWORD=' "$env_prod" | cut -d= -f2-)"
  echo "DATABASE_URL_MIGRACIONES=postgresql+psycopg://horma_migrador:${mig}@postgres:5432/horma" >> "$env_prod"
fi

# Imágenes privadas de GHCR (D-269): usuaria y token de solo lectura (`read:packages`), que pones tú en este archivo
for v in GHCR_USUARIA GHCR_TOKEN HORMA_LATIDO_URL HORMA_LATIDO_WEB_URL HORMA_ALMACEN; do
  grep -q "^$v=" "$env_prod" || echo "$v=" >> "$env_prod"
done

# Copia diaria a las 04:00 (RF-18.14): temporizador de systemd
escribir /etc/systemd/system/horma-copia.service 644 <<CFG
[Unit]
Description=Copia diaria cifrada de Horma
[Service]
Type=oneshot
User=$USUARIA
ExecStart=$HORMA_DIR/deploy/copia.sh
CFG
escribir /etc/systemd/system/horma-copia.timer 644 <<'CFG'
[Unit]
Description=Copia diaria de Horma a las 04:00
[Timer]
OnCalendar=*-*-* 04:00:00
Persistent=true
[Install]
WantedBy=timers.target
CFG

# Vigilancia de la web cada 5 min (D-380): latido al check `horma-web`
escribir /etc/systemd/system/horma-latido.service 644 <<CFG
[Unit]
Description=Vigilancia de la web de Horma
[Service]
Type=oneshot
User=$USUARIA
ExecStart=$HORMA_DIR/deploy/latido-web.sh
CFG
escribir /etc/systemd/system/horma-latido.timer 644 <<'CFG'
[Unit]
Description=Vigilancia de la web de Horma cada 5 minutos
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
CFG
if command -v systemctl >/dev/null 2>&1; then
  systemctl daemon-reload
  systemctl enable --now horma-copia.timer horma-latido.timer
fi

echo "Servidor listo. Siguiente: copia tu .env.produccion completo a $env_prod (sin pasarlo por el chat), con GHCR_USUARIA y GHCR_TOKEN."
