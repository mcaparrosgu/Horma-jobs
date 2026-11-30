"""Ingestor (RF-1.2, spec 014): lee cada fuente con Scrapy y entrega las ofertas por `POST /ofertas`. No
tiene credenciales de la base de datos: solo conoce la URL de la API, su clave de ingesta y las claves de
las fuentes (variables de entorno)."""
import json
import logging
import subprocess
import sys
import time
from collections.abc import Mapping

import httpx

from horma.ingesta.api import ClienteApi, ErrorApi
from horma.ingesta.pasada import configurar_registro, ejecutar, leer
from horma.schemas.fuente import Fuente
from horma.tools import normalizar

__all__ = ["ClienteApi", "ErrorApi", "atender_una", "configurar_registro", "en_subproceso", "escuchar",
           "ingestar_fuente", "leer_fuente"]

log = logging.getLogger("horma.ingesta")
MINUTOS_MAXIMOS = 25  # antes de que la API la dé por cortada (30 min)


def leer_fuente(fuente: Fuente, http: httpx.Client | None = None, limite: int = 20,
                entorno: Mapping[str, str] | None = None) -> list[normalizar.OfertaNormalizada]:
    """Lee la fuente sin entregar nada (`--en-seco`). `http` es el transporte simulado de los tests."""
    ofertas: list = []
    parte = leer(fuente, limite=limite, al_leer=ofertas.append, transporte=http, entorno=entorno)
    if parte.motivo:
        raise RuntimeError(parte.motivo)
    return ofertas


def ingestar_fuente(api: ClienteApi, nombre: str, limite: int, http_fuentes: httpx.Client | None = None,
                    entorno: Mapping[str, str] | None = None) -> dict:
    """`horma ingestar <fuente>`: crea la ejecución, entrega las ofertas y la cierra."""
    return ejecutar(api, api.empezar(nombre, limite), http_fuentes, entorno)


def atender_una(api: ClienteApi, http_fuentes: httpx.Client | None = None,
                entorno: Mapping[str, str] | None = None) -> dict | None:
    """Toma una ejecución pedida desde el dashboard; None si no hay ninguna."""
    encargo = api.reclamar()
    return ejecutar(api, encargo, http_fuentes, entorno) if encargo else None


def en_subproceso(api: ClienteApi, encargo: dict) -> None:
    """Una ejecución en su propio proceso; si se cae o se cuelga, se cierra como error."""
    try:
        codigo = subprocess.run([sys.executable, "-m", "horma.ingesta.pasada"], input=json.dumps(encargo),
                                text=True, encoding="utf-8", timeout=MINUTOS_MAXIMOS * 60).returncode
        motivo = f"El proceso de la pasada acabó con el código {codigo}." if codigo else None
    except subprocess.TimeoutExpired:
        motivo = f"La pasada superó los {MINUTOS_MAXIMOS} minutos."
    if motivo:
        log.warning("ejecución %s: %s", encargo["ejecucion"]["id"], motivo)
        api.cerrar(encargo["ejecucion"]["id"], recibidas=0, nuevas=0, repetidas=0, errores=0, motivo=motivo)


def escuchar(api: ClienteApi, espera: float = 5.0) -> None:
    """Bucle del servicio `ingestor`: atiende las ejecuciones del dashboard, de una en una."""
    log.info("ingestor en marcha")
    while True:
        try:
            if encargo := api.reclamar():
                en_subproceso(api, encargo)
                continue
        except (ErrorApi, httpx.HTTPError) as e:
            log.warning("la API no responde: %s", e)
        time.sleep(espera)
