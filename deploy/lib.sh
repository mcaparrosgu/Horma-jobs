# Funciones comunes de los guiones de deploy/ (se cargan con `source`, no se ejecutan).
# shellcheck shell=bash

HORMA_DIR="${HORMA_DIR:-/srv/horma}"
HORMA_ENV="${HORMA_ENV:-$HORMA_DIR/.env.produccion}"

registrar() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" >&2; }

# Valor de una variable del archivo de entorno (formato de Compose, sin ejecutarlo como shell).
leer_env() {
  [ -f "$HORMA_ENV" ] || return 0
  local linea
  linea="$(grep -E "^$1=" "$HORMA_ENV" | tail -n 1 || true)"
  linea="${linea#*=}"
  linea="${linea%\"}"; linea="${linea#\"}"
  printf '%s' "$linea"
}

# Exporta las RCLONE_CONFIG_* del archivo de entorno (las claves del almacén). systemd no las trae: la copia diaria
# corre sin entorno. Se leen con `leer_env` (sin ejecutar el archivo); lo ya definido en el entorno manda.
cargar_rclone() {
  [ -f "$HORMA_ENV" ] || return 0
  local nombre
  while IFS= read -r nombre; do
    [ -n "${!nombre+x}" ] || export "$nombre=$(leer_env "$nombre")"
  done < <(grep -oE '^RCLONE_CONFIG_[A-Z0-9_]+' "$HORMA_ENV" | sort -u)
}

# Latido al servicio de aviso (RF-18.20) de la variable $1 (su URL de ping). Con «fallo» como $2: aviso de error.
# Convención de Healthchecks: la URL de fallo es la misma con «/fail». Nunca rompe el guion que lo llama.
latido_a() {
  local var="$1" url
  url="${!var:-$(leer_env "$var")}"
  [ -n "$url" ] || { registrar "sin $var: no se da el latido"; return 0; }
  if [ "${2:-}" = "fallo" ]; then url="${url%/}/fail"; fi
  "${HORMA_CURL:-curl}" -fsS -m 10 --retry 2 -o /dev/null "$url" || registrar "no se pudo dar el latido"
  return 0
}

# Latido de la copia diaria y de la publicación (check `copia-horma`). Sin argumento: bien; con «fallo»: error.
latido() { latido_a HORMA_LATIDO_URL "${1:-}"; }

version_actual() { cat "$HORMA_DIR/version" 2>/dev/null || printf 'local'; }

# Compose de producción con la versión publicada.
dc() {
  HORMA_VERSION="${HORMA_VERSION:-$(version_actual)}" docker compose \
    --project-directory "$HORMA_DIR" --env-file "$HORMA_ENV" \
    -f "$HORMA_DIR/docker-compose.yml" -f "$HORMA_DIR/docker-compose.prod.yml" "$@"
}
