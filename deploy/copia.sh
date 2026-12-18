#!/usr/bin/env bash
# Copia diaria cifrada de la base y de los documentos subidos (RF-18.14).
# Cifra con age para TODAS las claves públicas de $HORMA_CLAVES_AGE (mínimo dos: cualquiera de las privadas la abre; ninguna
# privada está en el servidor), la sube al almacén de otra empresa con rclone, borra lo de más de 14 días y da el
# latido. Si el disco pasa del 80 %, o algo falla, latido de fallo.
# Entorno: HORMA_ALMACEN (remoto rclone, p. ej. almacen:horma-copias; sus claves, en RCLONE_CONFIG_* del .env.produccion).
# Para pruebas: HORMA_PG_CMD y HORMA_ARCHIVOS_CMD sustituyen a «docker compose exec» (ver restaurar.sh).
set -euo pipefail

HORMA_DIR="${HORMA_DIR:-/srv/horma}"
# shellcheck source=lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

CLAVES="${HORMA_CLAVES_AGE:-$HORMA_DIR/claves-copia.pub}"
ALMACEN="${HORMA_ALMACEN:-$(leer_env HORMA_ALMACEN)}"
cargar_rclone
PG_USUARIA="${POSTGRES_USER:-$(leer_env POSTGRES_USER)}"
PG_BASE="${POSTGRES_DB:-$(leer_env POSTGRES_DB)}"
TRABAJO="$(mktemp -d)"
trap 'rm -rf "$TRABAJO"' EXIT
fallar() { registrar "COPIA FALLIDA: $*"; latido fallo; exit 1; }
trap 'fallar "error en la línea $LINENO"' ERR

# Los comandos que tocan la base y los documentos, sustituibles en pruebas
pg() { if [ -n "${HORMA_PG_CMD:-}" ]; then $HORMA_PG_CMD "$@"; else dc exec -T postgres "$@"; fi; }
archivos_tar() {
  if [ -n "${HORMA_ARCHIVOS_CMD:-}" ]; then $HORMA_ARCHIVOS_CMD
  else dc exec -T api tar -C /app/data/archivos -cf - .; fi
}
filas() {  # «tabla filas» de cada tabla de public, ordenado
  pg psql -U "$PG_USUARIA" -d "$PG_BASE" -At -F ' ' -c "
    select table_name, (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', table_schema, table_name), false, true, '')))[1]::text
    from information_schema.tables where table_schema = 'public' and table_type = 'BASE TABLE' order by 1"
}

[ -n "$ALMACEN" ] || fallar "falta HORMA_ALMACEN"
[ "$(grep -c '^age1' "$CLAVES" 2>/dev/null || true)" -ge 2 ] || fallar "hacen falta al menos dos claves públicas de age en $CLAVES"

# Disco: más del 80 % es un aviso aparte, la copia sigue
uso="$(df -P "$HORMA_DIR" | awk 'NR==2 {gsub("%",""); print $5}')"
if [ "${uso:-0}" -gt 80 ]; then registrar "disco al ${uso} %"; latido fallo; DISCO_LLENO=1; fi

# La base y su manifiesto (filas por tabla). Si cambia mientras se vuelca, se repite (hasta 3 veces).
for intento in 1 2 3; do
  filas > "$TRABAJO/antes.txt"
  pg pg_dump -Fc -U "$PG_USUARIA" "$PG_BASE" > "$TRABAJO/base.dump"
  filas > "$TRABAJO/despues.txt"
  cmp -s "$TRABAJO/antes.txt" "$TRABAJO/despues.txt" && break
  [ "$intento" -lt 3 ] || fallar "la base no se queda quieta para volcarla"
done

# Los documentos y su huella (sha256)
archivos_tar > "$TRABAJO/archivos.tar"
mkdir "$TRABAJO/docs"; tar -xf "$TRABAJO/archivos.tar" -C "$TRABAJO/docs"
{
  sed 's/^/filas /' "$TRABAJO/antes.txt"
  (cd "$TRABAJO/docs" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum | sed 's/^\([0-9a-f]*\)  /huella \1 /')
} > "$TRABAJO/manifiesto.txt"
rm -rf "$TRABAJO/docs"

nombre="horma-$(date -u +%Y%m%d-%H%M%S).tar.age"
tar -C "$TRABAJO" -cf - base.dump archivos.tar manifiesto.txt | age -R "$CLAVES" -o "$TRABAJO/$nombre"
rclone copyto "$TRABAJO/$nombre" "$ALMACEN/copias/$nombre"
rclone delete --min-age 14d "$ALMACEN/copias"

registrar "copia subida: $nombre"
[ -n "${DISCO_LLENO:-}" ] || latido
