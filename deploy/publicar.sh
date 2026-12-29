#!/usr/bin/env bash
# Publica en el servidor exactamente la versión <sha> de main (RF-18.12, RF-18.13).
# Lo lanza la CI por SSH con la clave restringida (el SHA llega en SSH_ORIGINAL_COMMAND) o tú a mano:
#   deploy/publicar.sh <sha>        publicar o volver atrás (un SHA ya publicado no migra)
# Caddy lee el Caddyfile como archivo suelto: `git checkout` lo sustituye por otro y el contenedor sigue viendo el viejo
# (Compose no lo recrea si solo cambia ese contenido; 19-dic: las pantallas de administración quedaron abiertas). Si lo
# que ve Caddy no es el Caddyfile publicado, recrea solo `caddy` (unos segundos de corte) y vuelve a comprobarlo.
comprobar_caddy() {
  local publicado activo
  publicado="$(sha256sum "$HORMA_DIR/Caddyfile" | cut -d' ' -f1)"
  activo="$(dc exec -T caddy sha256sum /etc/caddy/Caddyfile 2>/dev/null | cut -d' ' -f1 || true)"
  if [ "$publicado" != "$activo" ]; then
    registrar "Caddy no tiene el Caddyfile publicado: se recrea"
    dc up -d --no-deps --force-recreate caddy
    activo="$(dc exec -T caddy sha256sum /etc/caddy/Caddyfile 2>/dev/null | cut -d' ' -f1 || true)"
  fi
  [ "$publicado" = "$activo" ]
}

# Reiniciar corta la fuente que se esté leyendo (D-418): espera a que no haya ninguna «en curso». Si la base no contesta,
# cuenta como que la hay. 60 × 30 s = 30 min.
esperar_fuentes() {
  local intentos=0
  while :; do
    if en_curso="$(dc exec -T postgres psql -U "$(leer_env POSTGRES_USER)" -d "$(leer_env POSTGRES_DB)" -Atc \
      "select string_agg(distinct f.nombre, ', ') from ejecuciones_ingesta e join fuentes f on f.id = e.fuente_id where e.estado = 'en_curso'" </dev/null)"; then
      [ -n "$en_curso" ] || return 0
    else
      en_curso="la base no contesta"
    fi
    [ "$intentos" -lt "${HORMA_ESPERA_INTENTOS:-60}" ] || return 1
    registrar "hay una fuente en marcha ($en_curso): se espera"
    intentos=$((intentos + 1))
    sleep "${HORMA_ESPERA_PAUSA:-30}"
  done
}

# Todo va dentro de main() para que bash lo lea entero antes de que el checkout reemplace este archivo.
set -euo pipefail

main() {
  local sha="${1:-${SSH_ORIGINAL_COMMAND:-}}"
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo "Uso: publicar.sh <sha de 40 caracteres>" >&2; return 2; }

  HORMA_DIR="${HORMA_DIR:-/srv/horma}"
  # shellcheck source=lib.sh
  . "$HORMA_DIR/deploy/lib.sh"
  cd "$HORMA_DIR"

  # Una publicación a la vez
  if ! mkdir "$HORMA_DIR/.publicando" 2>/dev/null; then registrar "ya hay una publicación en marcha"; return 3; fi
  trap 'rmdir "$HORMA_DIR/.publicando" 2>/dev/null || true' EXIT

  local anterior; anterior="$(cat version 2>/dev/null || true)"

  # Solo versiones de main
  git fetch --quiet origin main
  git merge-base --is-ancestor "$sha" origin/main || { registrar "$sha no es de main: no se publica"; return 4; }
  git checkout --quiet --force --detach "$sha"

  export HORMA_VERSION="$sha"
  # Imágenes privadas (D-269): login con el token de solo lectura del .env.produccion; sin token, solo vale lo ya descargado
  local ghcr_usuaria ghcr_token
  ghcr_usuaria="$(leer_env GHCR_USUARIA)"; ghcr_token="$(leer_env GHCR_TOKEN)"
  if [ -n "$ghcr_token" ] && [ -n "$ghcr_usuaria" ]; then
    printf '%s' "$ghcr_token" | docker login ghcr.io -u "$ghcr_usuaria" --password-stdin >/dev/null
  else
    registrar "sin GHCR_USUARIA y GHCR_TOKEN en .env.produccion: solo se publicarán imágenes ya descargadas"
  fi
  dc pull --quiet

  # Un SHA ya publicado antes es una vuelta atrás: la versión anterior funciona con el esquema nuevo (RF-18.13)
  if grep -qx "$sha" versiones 2>/dev/null; then
    registrar "vuelta atrás a $sha: sin copia ni migración"
  else
    # En la primera publicación Postgres aún no existe: se levanta (y espera a estar sano) antes de volcar.
    dc up -d --wait postgres
    mkdir -p copias-locales
    dc exec -T postgres pg_dump -Fc -U "$(leer_env POSTGRES_USER)" "$(leer_env POSTGRES_DB)" > copias-locales/previa.dump.tmp
    mv copias-locales/previa.dump.tmp copias-locales/previa.dump
    if ! dc run --rm --no-deps -T api alembic upgrade head; then
      registrar "la migración falla: no se publica; sigue $anterior"
      [ -z "$anterior" ] || git checkout --quiet --force --detach "$anterior"
      latido fallo
      return 5
    fi
  fi

  local en_curso=""
  if ! esperar_fuentes; then
    registrar "no se reinicia, por: $en_curso. Sigue $anterior; cuando acabe, basta con relanzar el job"
    [ -z "$anterior" ] || git checkout --quiet --force --detach "$anterior"
    latido fallo
    return 8
  fi
  dc up -d --remove-orphans

  local intentos=0
  until dc exec -T api python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud', timeout=3)" >/dev/null 2>&1; do
    intentos=$((intentos + 1))
    if [ "$intentos" -ge "${HORMA_SALUD_INTENTOS:-24}" ]; then  # 24 × 5 s = 2 min
      registrar "/salud no responde con $sha: vuelta a ${anterior:-ninguna}"
      if [ -n "$anterior" ]; then
        git checkout --quiet --force --detach "$anterior"
        HORMA_VERSION="$anterior" dc up -d --remove-orphans
        HORMA_VERSION="$anterior" comprobar_caddy || registrar "Caddy no tiene el Caddyfile de $anterior"
      fi
      latido fallo
      return 6
    fi
    sleep "${HORMA_SALUD_ESPERA:-5}"
  done

  printf '%s\n' "$sha" > version
  grep -qx "$sha" versiones 2>/dev/null || printf '%s\n' "$sha" >> versiones
  if ! comprobar_caddy; then
    registrar "Caddy sigue sin el Caddyfile de $sha tras recrearlo: revisar a mano (¿pantallas de administración abiertas?)"
    latido fallo
    return 7
  fi
  registrar "publicado $sha"
  # Sin esto, las imágenes de versiones viejas llenan el disco (29-dic: 94 %). Una vuelta atrás las vuelve a bajar de ghcr.
  # La publicación ya está hecha: si el borrado falla, vale igual.
  docker image prune -a -f --filter until=48h >/dev/null || registrar "no se han podido borrar las imágenes antiguas"
}

main "$@"
exit $?
