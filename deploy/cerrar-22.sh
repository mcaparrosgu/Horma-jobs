#!/usr/bin/env bash
# Cierra el 22 al público: SSH solo por WireGuard (RF-18.17b, D-328). Se puede repetir. Lo lanza `horma` por SSH, por el túnel:
#   ssh horma@10.77.0.1 /srv/horma/deploy/cerrar-22.sh
# Antes de cerrar comprueba tres cosas, para no dejar a nadie fuera: que `wg0` esté en marcha con un apretón de manos
# reciente, que el UDP de WireGuard esté abierto y que esta misma sesión SSH venga de la red privada.
# Respaldo si algo sale mal: la consola de Netcup (panel SCP), donde se entra como `root` con su contraseña (`horma` no tiene),
# y `ufw allow 22/tcp`.
# Para pruebas: HORMA_SUDO (vacío = sin sudo), HORMA_SSH_ORIGEN (sustituye a SSH_CONNECTION).
set -euo pipefail

WG_IF="${HORMA_WG_IF:-wg0}"
WG_RED="${HORMA_WG_RED:-10.77.0.}"   # prefijo de la red privada
WG_PUERTO="${HORMA_WG_PUERTO:-51820}"
MAX_APRETON="${HORMA_WG_APRETON_S:-180}"  # segundos sin handshake que se aceptan
SUDO="${HORMA_SUDO-sudo}"

fallo() { printf 'No se cierra el 22: %s\n' "$*" >&2; exit 1; }

origen="${HORMA_SSH_ORIGEN:-${SSH_CONNECTION:-}}"
origen="${origen%% *}"
case "$origen" in "$WG_RED"*) ;; *) fallo "esta sesión SSH no viene de la red privada (${origen:-sin SSH}); entra por WireGuard." ;; esac

# Apretón de manos de algún par, de hace menos de MAX_APRETON segundos
ahora="$(date +%s)"
reciente=0
while read -r _ marca; do
  [ "${marca:-0}" -gt 0 ] && [ $((ahora - marca)) -le "$MAX_APRETON" ] && reciente=1
done < <($SUDO wg show "$WG_IF" latest-handshakes 2>/dev/null || true)
[ "$reciente" -eq 1 ] || fallo "$WG_IF no tiene un apretón de manos de los últimos $MAX_APRETON s."

# Primero se abre lo nuevo y después se cierra lo viejo: nunca hay un instante sin 22.
$SUDO ufw allow "$WG_PUERTO/udp" >/dev/null
$SUDO ufw allow in on "$WG_IF" to any port 22 proto tcp >/dev/null
$SUDO ufw delete allow 22/tcp >/dev/null 2>&1 || true   # ya cerrado: nada que borrar (se puede repetir)
$SUDO ufw status | grep -E '^(22|51820)' || true
echo "22 cerrado al público: solo responde por $WG_IF."
