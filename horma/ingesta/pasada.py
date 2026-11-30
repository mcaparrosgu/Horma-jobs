"""Una ejecución de una fuente. El servicio `ingestor` la lanza en un subproceso (`python -m
horma.ingesta.pasada`, con el encargo por la entrada estándar): un fallo tumba esa fuente, no el ingestor."""
import base64
import json
import logging
import os
import re
import sys
from collections.abc import Callable, Mapping

import httpx

from horma.ingesta import scrapy_base
from horma.ingesta.api import ClienteApi, ErrorApi
from horma.ingesta.conectores.api_json import ApiJson, Trabajo
from horma.ingesta.middlewares import Parte
from horma.schemas.fuente import Fuente
from horma.tools import normalizar

log = logging.getLogger("horma.ingesta")
_VARIABLE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")


def configurar_registro() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("scrapy").setLevel(logging.WARNING)  # en INFO y DEBUG escribe las URL enteras
    logging.getLogger("httpx").setLevel(logging.WARNING)


def _sustituir(valor, permitidas: list[str], entorno: Mapping[str, str]):
    if not isinstance(valor, str):
        return valor

    def poner(m: re.Match) -> str:
        nombre = m.group(1)
        if nombre not in permitidas:
            raise ValueError(f"La fuente no declara la variable {nombre} en variable_clave.")
        if not entorno.get(nombre):
            raise ValueError(f"Falta la variable de entorno {nombre}.")
        return entorno[nombre]

    return _VARIABLE.sub(poner, valor)


def leer(fuente: Fuente, *, limite: int, al_leer: Callable, al_pagina: Callable = lambda estado: None,
         transporte: httpx.Client | None = None, entorno: Mapping[str, str] | None = None,
         estado: dict | None = None, conocidas=(), bucle=None) -> Parte:
    """Rastrea la fuente. `transporte`, `entorno` y `bucle` solo se cambian en los tests."""
    entorno = os.environ if entorno is None else entorno
    variables = fuente.variables()
    parametros = {k: _sustituir(v, variables, entorno) for k, v in fuente.parametros.items()}
    cabeceras = {k: _sustituir(v, variables, entorno) for k, v in fuente.cabeceras.items()
                 if k.casefold() != "user-agent"}  # el User-Agent es siempre el de Horma (D-105)
    if fuente.auth_basica:
        par = ":".join(_sustituir(fuente.auth_basica[k], variables, entorno) for k in ("usuario", "clave"))
        cabeceras["Authorization"] = "Basic " + base64.b64encode(par.encode()).decode()
    parte = Parte()
    trabajo = Trabajo(fuente, parametros, cabeceras, limite, al_leer, al_pagina, estado or {}, set(conocidas))
    scrapy_base.correr(ApiJson, fuente.pausa_s, transporte, bucle, trabajo=trabajo, parte=parte,
                       licencia_abierta=fuente.licencia_abierta)
    return parte


def ejecutar(api: ClienteApi, encargo: dict, transporte: httpx.Client | None = None,
             entorno: Mapping[str, str] | None = None, bucle=None) -> dict:
    """Lee la fuente del encargo, entrega por la API y cierra la ejecución."""
    ejecucion, fuente = encargo["ejecucion"], Fuente.model_validate(encargo["fuente"])
    numeros = {"recibidas": 0, "nuevas": 0, "repetidas": 0, "errores": 0}
    try:
        if not fuente.activa:
            motivo = "La fuente no está activa."
        else:
            previo = api.conocidas(fuente.nombre)
            conocidas = previo["ofertas"]

            def al_leer(o: normalizar.OfertaNormalizada | None) -> None:
                numeros["recibidas"] += 1
                if o is None or conocidas.get(o.id_externo) == normalizar.huella(o.texto):
                    numeros["repetidas"] += 1
                    return
                try:
                    r = api.publicar(o, fuente.nombre)
                    numeros["nuevas" if r["nueva"] else "repetidas"] += 1
                except ErrorApi as e:
                    numeros["errores"] += 1
                    log.warning("oferta %s no entregada: %s", o.id_externo, e)

            def al_pagina(estado: dict) -> None:
                if not numeros["errores"]:  # sin entregar todo, la próxima vez se relee desde aquí
                    api.guardar_estado(fuente.nombre, estado)

            parte = leer(fuente, limite=ejecucion["limite"], al_leer=al_leer, al_pagina=al_pagina,
                         transporte=transporte, entorno=entorno, estado=previo["estado_incremental"],
                         conocidas=conocidas, bucle=bucle)
            motivo = parte.motivo
            if parte.no_apta:
                api.parar(fuente.nombre, motivo[:500])
    except Exception as e:  # noqa: BLE001 - la ejecución queda en error
        motivo = f"{type(e).__name__}: {e}"
    motivo = motivo[:500] if motivo else None
    api.cerrar(ejecucion["id"], **numeros, motivo=motivo)
    return {**ejecucion, **numeros, "estado": "error" if motivo else "hecha", "motivo_error": motivo}


def main() -> None:
    from horma.config import ajustes

    configurar_registro()
    a = ajustes()
    r = ejecutar(ClienteApi(a.horma_api_url, a.horma_clave_ingesta), json.load(sys.stdin))
    log.info("ejecución %s: %s", r["id"], {k: r[k] for k in ("estado", "recibidas", "nuevas", "repetidas")})


if __name__ == "__main__":
    main()
