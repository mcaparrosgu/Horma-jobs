"""Prepara la cuenta de Stripe (spec 019, T08): el IVA del 21 % incluido y el aviso web. Se puede repetir.

    uv run python scripts/stripe_preparar.py [dominio]

En el servidor (la imagen no lleva `scripts/`):

    docker compose exec -T api python - < scripts/stripe_preparar.py

Usa `STRIPE_CLAVE_SECRETA` y `HORMA_DOMINIO` del `.env`; imprime las líneas que hay que añadirle. Con una
clave real pide además `--real`.
"""
import sys

from horma.config import ajustes
from horma.web import cobro_stripe


def main(argumentos: list[str], con=None) -> int:
    a = ajustes()
    clave = a.stripe_clave_secreta.strip()
    real = "--real" in argumentos
    dominio = next((x for x in argumentos if not x.startswith("-")), a.horma_dominio.strip())
    if not clave or not dominio:
        print("Falta STRIPE_CLAVE_SECRETA o el dominio (HORMA_DOMINIO o primer argumento).")
        return 1
    if clave.startswith(("sk_live_", "rk_live_")) and not real:
        print("La clave es real: si es lo que quieres, repite con --real.")
        return 1
    for nombre, valor in cobro_stripe.preparar(con or cobro_stripe.cliente(clave), dominio).items():
        print(f"{nombre}={valor}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
