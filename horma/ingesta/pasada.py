"""Una ejecución de una fuente. El servicio `ingestor` la lanza en un subproceso (`python -m
horma.ingesta`, con el encargo por la entrada estándar): un fallo tumba esa fuente, no el ingestor."""
import base64
import json
import logging
import os
import re
import sys
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

import httpx

from horma.ingesta import filtro, scrapy_base
from horma.ingesta.api import ClienteApi, ErrorApi
from horma.ingesta.conectores import apify, feeds, fichas, ficheros, pintadas, publico, tablones
from horma.ingesta.conectores.api_json import ApiJson
from horma.ingesta.conectores.base import Trabajo
from horma.ingesta.middlewares import Parte
from horma.schemas.fuente import Fuente
from horma.tools import lugar, normalizar

log = logging.getLogger("horma.ingesta")
MINUTOS_DE_LECTURA = 20  # el subproceso se corta a los 25 y la API da la ejecución por muerta a los 30
MINUTOS_NAVEGADOR = 120  # SAE y Castilla-La Mancha, ~30 s por ficha; el subproceso, 125; la API, 130
CONECTORES = {c.name: c for c in (
    ApiJson, ficheros.Workable, ficheros.Feina, tablones.Teamtailor, tablones.Personio, fichas.Sitemap,
    fichas.Talentclue, fichas.Ananda, fichas.Bizneo, fichas.Eurofirms, fichas.SuccessFactors,
    fichas.MichaelPage, fichas.Manfred, fichas.WebEmpleo, tablones.Lever, tablones.Ashby, publico.Andalucia,
    publico.Boe,
    publico.Boa, feeds.FeedXml, feeds.FeedFichas, pintadas.Sae, pintadas.CastillaLaMancha, apify.Apify)}
OFERTAS_POR_LOTE = 100  # lotes de ~4,5 MB: la petición no crece sin límite ni pierde un lote entero (D-264)
BYTES_POR_LOTE = 3_500_000  # tope propio, con margen sobre esos 4,5 MB
REINTENTOS_LOTE = 2  # un lote que falla se repite entero, con esta espera
ESPERA_LOTE_S = 5
dormir = time.sleep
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
         excluidos: list[str] | None = None,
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
    minutos = MINUTOS_NAVEGADOR if fuente.via == "navegador" else MINUTOS_DE_LECTURA
    trabajo = Trabajo(fuente, parametros, cabeceras, limite, al_leer, al_pagina, estado or {}, set(conocidas),
                      time.monotonic() + minutos * 60)
    if fuente.conector not in CONECTORES:
        raise ValueError(f"no hay conector «{fuente.conector}»")
    scrapy_base.correr(CONECTORES[fuente.conector], fuente.pausa_s, transporte, bucle, trabajo=trabajo,
                       parte=parte, licencia_abierta=fuente.licencia_abierta, excluidos=excluidos or [])
    return parte


def _peso(o: normalizar.OfertaNormalizada, extra: dict) -> int:
    """Bytes que ocupará la oferta en la petición: el texto, ya escapado a JSON, y el resto, por lo alto."""
    return (len(json.dumps(o.texto, ensure_ascii=False).encode()) + 2 * len(o.url or "")
            + 2 * len(extra.get("url_candidatura") or "") + 1500)


def _entrega(api: ClienteApi, fuente: Fuente, conocidas: dict, antiguedad: float, numeros: dict,
             embudo: dict, guardados: dict):
    """Lo que se hace con cada oferta leída: filtro (RF-14.12), lugar (RF-14.14) y entrega en lotes de ~100 a
    `POST /ofertas/lote` (D-248). Devuelve `al_leer` y `vaciar`, que entrega lo que queda en el lote."""
    lote: list[tuple[normalizar.OfertaNormalizada, dict]] = []
    lote_bytes = [0]

    def al_leer(o: normalizar.OfertaNormalizada | None) -> str | None:
        numeros["recibidas"] += 1
        if o is None:
            numeros["repetidas"] += 1
            embudo["sin_cambios"] += 1
            return
        motivo = filtro.motivo(o, datetime.now(UTC), antiguedad, extracto=fuente.extracto)
        if motivo:
            embudo["descartadas"][motivo] = embudo["descartadas"].get(motivo, 0) + 1
            if motivo != "fuera_espana":
                embudo["espana"] += filtro.de_espana(o)
            return motivo
        embudo["espana"] += 1
        embudo["con_texto"] += bool(o.datos.get("descripcion")) and not fuente.extracto
        sitio = lugar.reconocer(o.datos.get("ubicacion"), o.datos.get("pais"))
        embudo["sin_lugar"] += not (sitio.municipio or sitio.provincia or sitio.comunidad)
        de_fuente = {k: o.datos.get(k) for k in ("contrato", "jornada", "modalidad")}
        guardado = guardados.get(o.id_externo, {})
        cambian = any(v and v != guardado.get(k) for k, v in de_fuente.items())  # RF-14.39
        if conocidas.get(o.id_externo) == normalizar.huella(o.texto) and not cambian:
            numeros["repetidas"] += 1
            embudo["sin_cambios"] += 1
            return
        extra = {"municipio_ine": sitio.municipio, "provincia_ine": sitio.provincia,
                 "comunidad_ine": sitio.comunidad, "url_candidatura": o.datos.get("url_candidatura"),
                 **{k: v for k, v in de_fuente.items() if v}}
        peso = _peso(o, extra)
        if lote and lote_bytes[0] + peso > BYTES_POR_LOTE:
            vaciar()
        lote.append((o, extra))
        lote_bytes[0] += peso
        if len(lote) >= OFERTAS_POR_LOTE:
            vaciar()

    def vaciar() -> None:
        """Entrega el lote pendiente (D-248). Si la petición falla, se repite ese mismo lote; si se agotan los
        intentos, sus ofertas cuentan como errores y la pasada sigue."""
        if not lote:
            return
        enviadas, lote[:] = list(lote), []
        lote_bytes[0] = 0
        resultados = None
        for intento in range(REINTENTOS_LOTE + 1):
            try:
                resultados = api.publicar_lote(fuente.nombre, enviadas)
                break
            except (ErrorApi, httpx.HTTPError) as e:
                log.warning("lote de %s ofertas no entregado (intento %s): %s", len(enviadas), intento + 1, e)
                if intento < REINTENTOS_LOTE:
                    dormir(ESPERA_LOTE_S)
        if resultados is None:
            numeros["errores"] += len(enviadas)
            return
        for (o, _), r in zip(enviadas, resultados, strict=True):
            if r.get("error"):
                numeros["errores"] += 1
                log.warning("oferta %s no entregada: %s", o.id_externo, r["error"])
            elif r.get("excluida"):
                embudo["descartadas"]["excluida"] = embudo["descartadas"].get("excluida", 0) + 1
            else:
                numeros["nuevas" if r["nueva"] else "repetidas"] += 1
                embudo["nuevas"] += r["nueva"]
                embudo["cambiadas"] += bool(r.get("cambiada"))
    return al_leer, vaciar


def _tablones(fuente: Fuente, parte: Parte) -> dict | None:
    if not getattr(CONECTORES.get(fuente.conector), "por_tablones", False):
        return None
    return {"leidos": parte.leidos, "saltados": parte.saltados}


def ejecutar(api: ClienteApi, encargo: dict, transporte: httpx.Client | None = None,
             entorno: Mapping[str, str] | None = None, bucle=None) -> dict:
    """Lee la fuente del encargo, entrega por la API y cierra la ejecución."""
    ejecucion, fuente = encargo["ejecucion"], Fuente.model_validate(encargo["fuente"])
    numeros = {"recibidas": 0, "nuevas": 0, "repetidas": 0, "errores": 0}
    embudo = {"descubiertas": 0, "espana": 0, "nuevas": 0, "cambiadas": 0, "sin_cambios": 0, "con_texto": 0,
              "sin_lugar": 0, "descartadas": {}}
    parte = Parte()
    try:
        if not fuente.activa:
            motivo = "La fuente no está activa."
        else:
            previo = api.conocidas(fuente.nombre)

            al_leer, vaciar = _entrega(api, fuente, previo["ofertas"], encargo.get("antiguedad_dias", 60),
                                       numeros, embudo, previo.get("datos", {}))

            def al_pagina(estado: dict) -> None:
                vaciar()  # el cursor solo avanza sobre lo ya entregado
                if not numeros["errores"]:  # sin entregar todo, la próxima vez se relee desde aquí
                    api.guardar_estado(fuente.nombre, estado)

            try:
                parte = leer(fuente, limite=ejecucion["limite"] or float("inf"), al_leer=al_leer,
                             al_pagina=al_pagina, transporte=transporte, entorno=entorno,
                             excluidos=encargo.get("excluidos"),
                             estado=previo["estado_incremental"], conocidas=previo["ofertas"], bucle=bucle)
            finally:
                vaciar()
            motivo = parte.motivo
            if parte.no_apta:
                api.parar(fuente.nombre, motivo[:500])
    except Exception as e:  # noqa: BLE001 - la ejecución queda en error
        motivo = f"{type(e).__name__}: {e}"
    motivo = motivo[:500] if motivo else None
    embudo["descubiertas"] = parte.descubiertas if parte.descubiertas is not None else (
        len(parte.vistos) + parte.fuera)
    if parte.fuera:
        embudo["descartadas"]["fuera_espana"] = embudo["descartadas"].get("fuera_espana", 0) + parte.fuera
    if parte.cortada:
        embudo["cortada"] = True
    if parte.llenas:  # puede haber más de lo que devolvió (RF-14.25)
        embudo["llenas"] = parte.llenas
    if parte.vacias:
        embudo["vacias"] = parte.vacias
    api.cerrar(ejecucion["id"], **numeros, motivo=motivo, completa=parte.completa and not motivo,
               sin_cambios=parte.sin_cambios, embudo=embudo, peticiones=parte.peticiones,
               vistos=list(parte.vistos), tablones=_tablones(fuente, parte),
               retiradas=parte.retiradas)
    return {**ejecucion, **numeros, "estado": "error" if motivo else "hecha", "motivo_error": motivo}


def main() -> None:
    from horma.config import ajustes

    configurar_registro()
    a = ajustes()
    r = ejecutar(ClienteApi(a.horma_api_url, a.horma_clave_ingesta), json.load(sys.stdin))
    log.info("ejecución %s: %s", r["id"], {k: r[k] for k in ("estado", "recibidas", "nuevas", "repetidas")})


if __name__ == "__main__":
    main()
