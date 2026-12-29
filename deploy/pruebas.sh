#!/usr/bin/env bash
# Entorno de pruebas en el mismo servidor (spec 018, T20; D-435). Solo datos inventados.
#   deploy/pruebas.sh subir [sha]   arranca (o actualiza) con el SHA publicado, u otro ya construido; migra su base
#   deploy/pruebas.sh parar         lo para y libera memoria; conserva sus datos
#   deploy/pruebas.sh borrar        lo para y borra su base y sus archivos
set -euo pipefail

HORMA_DIR="${HORMA_DIR:-/srv/horma}"
# shellcheck source=lib.sh
. "$HORMA_DIR/deploy/lib.sh"
ENV_PRUEBAS="$HORMA_DIR/.env.pruebas"

dcp() {
  HORMA_VERSION="${HORMA_VERSION:-$(version_actual)}" docker compose -p horma-pruebas \
    --project-directory "$HORMA_DIR" --env-file "$ENV_PRUEBAS" -f "$HORMA_DIR/docker-compose.pruebas.yml" "$@"
}

secreto() { head -c 48 /dev/urandom | base64 | tr -d '/+=\n' | head -c 40; }

# Pone el valor solo si la línea está vacía: repetir no cambia ningún secreto.
poner() { sed -i "s|^$1=$|$1=$2|" "$ENV_PRUEBAS"; }

# Sin imprimir ningún valor.
crear_env() {
  [ -f "$ENV_PRUEBAS" ] || install -m 600 "$HORMA_DIR/.env.pruebas.example" "$ENV_PRUEBAS"
  local v
  for v in POSTGRES_PASSWORD HORMA_APP_PASSWORD HORMA_MIGRADOR_PASSWORD SESSION_SECRET; do poner "$v" "$(secreto)"; done
  poner HORMA_CLAVE_DATOS "$(head -c 32 /dev/urandom | base64 | tr '+/' '-_')"  # clave Fernet
  v="$(HORMA_ENV="$ENV_PRUEBAS" leer_env HORMA_MIGRADOR_PASSWORD)"
  poner DATABASE_URL_MIGRACIONES "postgresql+psycopg://horma_migrador:${v}@pruebas-postgres:5432/horma"
}

subir() {
  local usado falta=() v
  usado="$(df --output=pcent "$HORMA_DIR" | tail -n 1 | tr -dc '0-9')"
  [ "$usado" -lt 85 ] || { registrar "disco al ${usado} %: no se arranca el entorno de pruebas"; return 3; }
  docker network inspect horma-borde >/dev/null 2>&1 \
    || { registrar "no existe la red horma-borde: publica antes la Horma real (deploy/publicar.sh)"; return 4; }
  crear_env
  for v in GOOGLE_CLIENT_ID GOOGLE_CLIENT_SECRET HORMA_CUENTAS_PRUEBA; do
    [ -n "$(HORMA_ENV="$ENV_PRUEBAS" leer_env "$v")" ] || falta+=("$v")
  done
  [ "${#falta[@]}" -eq 0 ] || { registrar "completa en $ENV_PRUEBAS: ${falta[*]}"; return 2; }
  export HORMA_VERSION="${1:-$(version_actual)}"
  dcp up -d --wait pruebas-postgres
  dcp run --rm --no-deps -T pruebas-api alembic upgrade head
  dcp up -d --remove-orphans
  registrar "entorno de pruebas en marcha con $HORMA_VERSION"
}

case "${1:-}" in
  subir) subir "${2:-}" ;;
  parar) dcp stop ;;
  borrar) dcp down -v ;;
  *) echo "Uso: pruebas.sh subir [sha] | parar | borrar" >&2; exit 2 ;;
esac
