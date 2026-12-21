"""Ingestor (RF-1.2, spec 014): lee cada fuente con Scrapy y entrega las ofertas por `POST /ofertas`. No
tiene credenciales de la base de datos: solo conoce la URL de la API, su clave de ingesta y las claves de
las fuentes (variables de entorno)."""
import json
import logging
import os
import subprocess
import sys
import time
from collections.abc import Mapping
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import UTC, datetime

import httpx

from horma.ingesta.api import ClienteApi, ErrorApi
from horma.ingesta.pasada import configurar_registro, ejecutar, leer
from horma.schemas.fuente import Fuente
from horma.tools import normalizar

__all__ = ["ClienteApi", "ErrorApi", "atender_una", "configurar_registro", "en_subproceso", "escuchar",
           "ingestar_fuente", "leer_fuente"]

log = logging.getLogger("horma.ingesta")
MINUTOS_MAXIMOS = 25  # antes de que la API la dé por cortada (30 min)
MINUTOS_MAXIMOS_NAVEGADOR = 125  # (130 min en la API)


def leer_fuente(fuente: Fuente, http: httpx.Client | None = None, limite: int = 20,
                entorno: Mapping[str, str] | None = None) -> list[normalizar.OfertaNormalizada]:
    """Lee la fuente sin entregar nada (`--en-seco`). `http` es el transporte simulado de los tests."""
    ofertas: list = []
    def al_leer(o) -> None:
        if not o.caduca or o.caduca > datetime.now(UTC):  # las caducadas no cuentan
            ofertas.append(o)

    parte = leer(fuente, limite=limite, al_leer=al_leer, transporte=http, entorno=entorno)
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
    minutos = MINUTOS_MAXIMOS_NAVEGADOR if encargo["fuente"].get("via") == "navegador" else MINUTOS_MAXIMOS
    try:
        codigo = subprocess.run([sys.executable, "-m", "horma.ingesta"], input=json.dumps(encargo),
                                text=True, encoding="utf-8", timeout=minutos * 60).returncode
        motivo = f"El proceso de la pasada acabó con el código {codigo}." if codigo else None
    except subprocess.TimeoutExpired:
        motivo = f"La pasada superó los {minutos} minutos."
    if motivo:
        log.warning("ejecución %s: %s", encargo["ejecucion"]["id"], motivo)
        try:
            api.cerrar(encargo["ejecucion"]["id"], recibidas=0, nuevas=0, repetidas=0, errores=0,
                       motivo=motivo)
        except ErrorApi as e:
            if "→ 409" not in str(e):
                raise
            # La API ya la dio por cortada (30 min sin cerrar; p. ej. Docker se paró): nada que cerrar.
            log.warning("ejecución %s: ya estaba cerrada", encargo["ejecucion"]["id"])


def escuchar(api: ClienteApi, espera: float = 5.0) -> None:
    """Bucle del servicio `ingestor`: hasta `MAX_PASADAS` ejecuciones a la vez, cada una en su subproceso. La
    API
    no entrega dos fuentes que compartan host."""
    log.info("ingestor en marcha")
    maximo = int(os.environ.get("HORMA_INGESTA_MAX_PASADAS", "4"))
    navegador = os.environ.get("HORMA_INGESTA_NAVEGADOR") == "1"  # la imagen con Chromium (RF-14.24)
    with ThreadPoolExecutor(max_workers=maximo) as hilos:
        en_marcha: set = set()
        while True:
            en_marcha = {f for f in en_marcha if not f.done()}
            try:
                if len(en_marcha) < maximo and (
                        encargo := api.reclamar(True) if navegador else api.reclamar()):
                    en_marcha.add(hilos.submit(en_subproceso, api, encargo))
                    continue
            except (ErrorApi, httpx.HTTPError) as e:
                log.warning("la API no responde: %s", e)
            if en_marcha:
                wait(en_marcha, timeout=espera, return_when=FIRST_COMPLETED)
            else:
                time.sleep(espera)
