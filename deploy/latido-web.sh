#!/usr/bin/env bash
# Vigilancia de la web cada 5 min (D-380): pide /salud y /salud/cola y da el latido al check `horma-web` de Healthchecks.io
# (HORMA_LATIDO_WEB_URL); si algo no responde con 2xx, el latido de fallo. Lo lanza horma-latido.timer.
# Entorno: HORMA_URL_WEB (por defecto, https://$HORMA_DOMINIO: así pasa por Caddy y el certificado, como una visita).
set -uo pipefail

HORMA_DIR="${HORMA_DIR:-/srv/horma}"
# shellcheck source=lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

base="${HORMA_URL_WEB:-}"
if [ -z "$base" ]; then
  dominio="$(leer_env HORMA_DOMINIO)"
  [ -n "$dominio" ] || { registrar "sin HORMA_DOMINIO: no se vigila"; latido_a HORMA_LATIDO_WEB_URL fallo; exit 1; }
  base="https://$dominio"
fi

for ruta in /salud /salud/cola; do
  if ! "${HORMA_CURL:-curl}" -fsS -m 10 -o /dev/null "${base%/}$ruta"; then
    registrar "$ruta no responde bien"
    latido_a HORMA_LATIDO_WEB_URL fallo
    exit 1
  fi
done
latido_a HORMA_LATIDO_WEB_URL
