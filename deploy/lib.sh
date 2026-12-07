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

# Latido al servicio de aviso (RF-18.20). Sin argumento: copia buena; con «fallo»: aviso de error.
# Convención de Healthchecks: la URL de fallo es la misma con «/fail». Nunca rompe el guion que lo llama.
latido() {
  local url
  url="${HORMA_LATIDO_URL:-$(leer_env HORMA_LATIDO_URL)}"
  [ -n "$url" ] || { registrar "sin HORMA_LATIDO_URL: no se da el latido"; return 0; }
  if [ "${1:-}" = "fallo" ]; then url="${url%/}/fail"; fi
  "${HORMA_CURL:-curl}" -fsS -m 10 --retry 2 -o /dev/null "$url" || registrar "no se pudo dar el latido"
  return 0
}

version_actual() { cat "$HORMA_DIR/version" 2>/dev/null || printf 'local'; }

# Compose de producción con la versión publicada.
dc() {
  HORMA_VERSION="${HORMA_VERSION:-$(version_actual)}" docker compose \
    --project-directory "$HORMA_DIR" --env-file "$HORMA_ENV" \
    -f "$HORMA_DIR/docker-compose.yml" -f "$HORMA_DIR/docker-compose.prod.yml" "$@"
}
