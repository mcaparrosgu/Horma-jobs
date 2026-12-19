#!/usr/bin/env bash
# Restaura una copia en una base aparte y la comprueba (RF-18.15): filas por tabla y huella de cada documento.
#   deploy/restaurar.sh --clave <privada.age> <copia | nombre en el almacén> <base destino> [--documentos <carpeta>]
# NUNCA restaura encima de la base de producción sin --encima-de-produccion y confirmación escrita.
# Para pruebas: HORMA_PG_CMD sustituye a «docker compose exec postgres» (mismo hueco que en copia.sh).
set -euo pipefail

HORMA_DIR="${HORMA_DIR:-/srv/horma}"
# shellcheck source=lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

CLAVE=""; COPIA=""; DESTINO=""; DOCS=""; ENCIMA=0
while [ $# -gt 0 ]; do
  case "$1" in
    --clave) CLAVE="$2"; shift 2 ;;
    --documentos) DOCS="$2"; shift 2 ;;
    --encima-de-produccion) ENCIMA=1; shift ;;
    *) if [ -z "$COPIA" ]; then COPIA="$1"; elif [ -z "$DESTINO" ]; then DESTINO="$1"; else echo "Sobra: $1" >&2; exit 2; fi; shift ;;
  esac
done
[ -n "$CLAVE" ] && [ -n "$COPIA" ] && [ -n "$DESTINO" ] || { echo "Uso: restaurar.sh --clave <privada> <copia> <base destino> [--documentos <carpeta>] [--encima-de-produccion]" >&2; exit 2; }

PG_USUARIA="${POSTGRES_USER:-$(leer_env POSTGRES_USER)}"
PROD="${POSTGRES_DB:-$(leer_env POSTGRES_DB)}"
ALMACEN="${HORMA_ALMACEN:-$(leer_env HORMA_ALMACEN)}"
cargar_rclone
pg() { if [ -n "${HORMA_PG_CMD:-}" ]; then $HORMA_PG_CMD "$@"; else dc exec -T postgres "$@"; fi; }
psql_() { pg psql -U "$PG_USUARIA" -v ON_ERROR_STOP=1 "$@"; }

if [ "$DESTINO" = "$PROD" ] && [ "$ENCIMA" -ne 1 ]; then
  echo "Me niego: «$DESTINO» es la base de producción. Usa otra base, o --encima-de-produccion si es lo que quieres." >&2
  exit 3
fi
if [ "$DESTINO" = "$PROD" ]; then
  printf 'Vas a SOBRESCRIBIR la base de producción «%s». Escribe su nombre para seguir: ' "$PROD" >&2
  read -r conf
  [ "$conf" = "$PROD" ] || { echo "No coincide: no se hace nada." >&2; exit 3; }
fi

TRABAJO="$(mktemp -d)"; trap 'rm -rf "$TRABAJO"' EXIT
if [ -f "$COPIA" ]; then cp "$COPIA" "$TRABAJO/copia.age"
else rclone copyto "$ALMACEN/copias/$COPIA" "$TRABAJO/copia.age"; fi
age -d -i "$CLAVE" -o "$TRABAJO/copia.tar" "$TRABAJO/copia.age"
tar -xf "$TRABAJO/copia.tar" -C "$TRABAJO"

if [ "$DESTINO" = "$PROD" ]; then
  pg pg_restore -U "$PG_USUARIA" -d "$DESTINO" --clean --if-exists < "$TRABAJO/base.dump"
else
  existe="$(psql_ -d postgres -At -c "select 1 from pg_database where datname = '$DESTINO'")"
  [ -z "$existe" ] || { echo "La base «$DESTINO» ya existe: usa otro nombre." >&2; exit 4; }
  psql_ -d postgres -c "create database \"$DESTINO\""
  pg pg_restore -U "$PG_USUARIA" -d "$DESTINO" --no-owner --no-acl < "$TRABAJO/base.dump"
fi

malo=0
# Filas por tabla
psql_ -d "$DESTINO" -At -F ' ' -c "
  select table_name, (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text
  from information_schema.tables where table_schema = 'public' and table_type = 'BASE TABLE' order by 1" \
  | sed 's/^/filas /' > "$TRABAJO/restaurado.txt"
grep '^filas ' "$TRABAJO/manifiesto.txt" > "$TRABAJO/esperado.txt"
if diff "$TRABAJO/esperado.txt" "$TRABAJO/restaurado.txt" >&2; then registrar "filas por tabla: iguales"; else registrar "filas por tabla: DISTINTAS"; malo=1; fi

# Documentos: se extraen en una carpeta aparte (nunca sobre los de producción) y se comparan sus huellas
DOCS="${DOCS:-$TRABAJO/documentos}"
mkdir -p "$DOCS"; tar -xf "$TRABAJO/archivos.tar" -C "$DOCS"
(cd "$DOCS" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum | sed 's/^\([0-9a-f]*\)  /huella \1 /') > "$TRABAJO/huellas.txt"
grep '^huella ' "$TRABAJO/manifiesto.txt" > "$TRABAJO/huellas-esperadas.txt" || true  # sin documentos no hay huellas: grep sin coincidencias no es un fallo
if diff "$TRABAJO/huellas-esperadas.txt" "$TRABAJO/huellas.txt" >&2; then registrar "huellas de documentos: iguales ($(wc -l < "$TRABAJO/huellas.txt") archivos)"; else registrar "huellas de documentos: DISTINTAS"; malo=1; fi

if [ "$malo" -eq 0 ]; then registrar "restauración correcta en «$DESTINO»"; else registrar "restauración con diferencias"; exit 1; fi
