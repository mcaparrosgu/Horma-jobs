#!/bin/sh
# Arranque del ingestor con Chromium. Chromium en Linux solo confía en su base NSS (no en /etc/ssl): si hay un
# certificado raíz local montado en /run/ca-local/ca.crt (el del antivirus del PC de Mar, que re-firma el TLS; ver
# docker-compose.override.example.yml), se carga en la NSS del usuario y la verificación TLS sigue encendida.
# Sin ese archivo (el servidor, CI) no hace nada y arranca igual.
set -e
if [ -s /run/ca-local/ca.crt ]; then
    base="sql:$HOME/.pki/nssdb"
    mkdir -p "$HOME/.pki/nssdb"
    [ -f "$HOME/.pki/nssdb/cert9.db" ] || certutil -N -d "$base" --empty-password
    certutil -A -d "$base" -t "C,," -n ca-local -i /run/ca-local/ca.crt
fi
exec "$@"
