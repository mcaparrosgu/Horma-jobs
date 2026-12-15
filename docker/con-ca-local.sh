#!/bin/sh
# Ejecuta el comando que recibe. Si al construir hay un certificado raíz local (secreto de BuildKit `ca_local`,
# p. ej. el del antivirus que intercepta el TLS en el PC de Mar), lo añade a la confianza SOLO de este comando.
# Sin el secreto (CI, el servidor), ejecuta el comando tal cual. El certificado no se guarda en ninguna capa.
set -e
if [ -s /run/secrets/ca_local ]; then
    paquete=$(mktemp)
    cat /etc/ssl/certs/ca-certificates.crt /run/secrets/ca_local > "$paquete"
    export SSL_CERT_FILE="$paquete" REQUESTS_CA_BUNDLE="$paquete" NODE_EXTRA_CA_CERTS=/run/secrets/ca_local
    trap 'rm -f "$paquete"' EXIT
fi
"$@"
