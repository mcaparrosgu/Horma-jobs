"""`python -m horma.navegador_envio`: atiende los pasos de navegador del envío."""
import logging
import os
import time

import httpx

from horma.navegador_envio import Agente
from horma.navegador_envio.pasos.mentira import ConductorDeMentira

CADA_S = 2.0
log = logging.getLogger("horma.navegador_envio")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    base = os.environ.get("HORMA_API_URL", "http://api:8000")
    clave = os.environ.get("HORMA_CLAVE_ENVIO", "")
    if not clave:
        raise SystemExit("Falta HORMA_CLAVE_ENVIO: créala en /ingesta con alcance «envío».")
    with httpx.Client(base_url=base, headers={"Authorization": f"Bearer {clave}"}, timeout=60) as api:
        agente = Agente(api, ConductorDeMentira(base), base)
        log.info("esperando pasos de %s", base)
        while True:
            try:
                if agente.paso():
                    continue
            except httpx.HTTPError as e:
                log.warning("la API no contesta (%s)", type(e).__name__)
                time.sleep(CADA_S * 5)
            time.sleep(CADA_S)


if __name__ == "__main__":
    main()
