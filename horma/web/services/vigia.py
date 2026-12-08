"""Vigía diario (RF-14.28): revisa por código la salud de las fuentes y de las herramientas, deja un
informe y para por sí solo una fuente cuyo `robots.txt` veta a Horma o a los agentes de IA (RT-17). No activa
nada (RF-14.30) y no gasta modelo: 0 USD. Lo que compara (huellas) lo lee del informe del día anterior."""
import logging
import time
from collections.abc import Callable
from datetime import date, datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import Engine

from horma.ingesta import vigia as red
from horma.tools import dominio
from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo
from horma.web.repositories import vigia as repo_vigia
from horma.web.services import vigia_candidatas

log = logging.getLogger("horma.vigia")
PAUSA_S = 5  # entre dos peticiones al mismo servidor
UMBRAL_CAMPO = 90
HORAS_SIN_PASADA = 26  # la ingesta es diaria: más es que el PC o Docker estuvieron parados
# Datos abiertos que hoy no entran y se miran cada día (clarificaciones de la 014).
MURCIA = "https://sefapps.carm.es/sefApps/rest/ofertas/ofertas"


def _hoy() -> date:
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


def _actor(url: str) -> str | None:
    partes = urlsplit(url)
    trozos = partes.path.split("/")
    return trozos[3] if partes.netloc == "api.apify.com" and len(trozos) > 3 and trozos[2] == "acts" else None


def _hosts(fuentes: list[dict]) -> dict[str, list[dict]]:
    """Cada servidor con las fuentes que lo usan. Las de Apify no tienen servidor propio que mirar."""
    hosts: dict[str, list[dict]] = {}
    for f in fuentes:
        if f["via"] != "apify":
            hosts.setdefault(urlsplit(f["url"]).netloc, []).append(f)
    return hosts


def _salud(s, fuentes: list[dict], ayer: dict | None) -> dict:
    bloqueos = repo_vigia.con_403(s)
    antes = {(b["fuente"], b["campo"]) for b in (ayer or {}).get("fuentes", {}).get("campos_bajos", [])}
    bajos = []
    for f in fuentes:
        if not f["activa"] or not (pct := repo_vigia.porcentajes(s, f["id"])):
            continue
        bajos += [{"fuente": f["nombre"], "campo": c, "pct": p, "nuevo": (f["nombre"], c) not in antes}
                  for c, p in pct.items() if p < UMBRAL_CAMPO]
    de = lambda estado: [{"fuente": f["nombre"], "motivo": f["motivo_estado"] or ""}  # noqa: E731
                         for f in fuentes if f["estado"] == estado]
    return {"avisos": de("aviso"), "pausadas": de("pausada"),
            "bloqueos_403": [{"fuente": f["nombre"], "motivo": bloqueos[f["id"]]}
                             for f in fuentes if f["id"] in bloqueos],
            "campos_bajos": bajos, "sin_pasada": _sin_pasada(s),
            "sin_pasada_fuentes": _sin_pasada_fuentes(s)}


def _sin_pasada(s) -> dict:
    h = repo_vigia.horas_sin_pasada(s)
    return {"horas": None if h is None else round(h, 1), "aviso": h is not None and h > HORAS_SIN_PASADA}


def _sin_pasada_fuentes(s) -> list[dict]:
    """Fuentes activas con más de 26 h (o su cadencia + 2 h) sin pasada completa; un corte de la propia fuente
    no cuenta (D-280)."""
    return [{"fuente": f["fuente"], "horas": round(float(f["horas"]), 1), "aviso": True}
            for f in repo_vigia.horas_sin_pasada_por_fuente(s)
            if not f["corte"] and float(f["horas"]) > max(HORAS_SIN_PASADA, (f["cada_horas"] or 0) + 2)]


def _robots(s, c, hosts: dict, ayer: dict | None, dormir: Callable[[float], None]) -> tuple[dict, list[str]]:
    previas = (ayer or {}).get("robots", {}).get("huellas", {})
    huellas, cambios, sin_leer, paradas = {}, [], [], []
    for host, fuentes in hosts.items():
        dormir(PAUSA_S)
        r = red.leer_robots(c, f"https://{host}")
        if r is None:
            sin_leer.append(host)
            if host in previas:
                huellas[host] = previas[host]
            continue
        huellas[host] = r["huella"]
        activas = [f for f in fuentes if f["activa"]]
        # Con licencia abierta el `robots.txt` no manda (RF-14.16c): el cambio se anota, pero no se para.
        paran = [f for f in activas if r["vetan"] and not f["licencia_abierta"]]
        for f in paran:
            repo.parar_fuente(s, f["id"], f"robots.txt de {host} veta a {', '.join(r['vetan'])} (vigía)")
            paradas.append(f["nombre"])
        if host in previas and previas[host] != r["huella"] or paran:
            cambios.append({"host": host, "veta": r["vetan"], "fuentes": [f["nombre"] for f in fuentes]})
    return {"huellas": huellas, "cambios": cambios, "sin_leer": sin_leer, "paradas": paradas}, paradas


def _condiciones(s, c, hosts: dict, ayer: dict | None, dormir: Callable[[float], None]) -> dict:
    previas = (ayer or {}).get("condiciones", {}).get("huellas", {})
    huellas, cambios = {}, []
    for host, fuentes in hosts.items():
        if not (url := repo_vigia.condiciones_url(s, dominio.de_calificacion(fuentes[0]["web"]) or "")):
            continue
        dormir(PAUSA_S)
        h = red.huella_pagina(c, url)
        if h is None:
            if url in previas:
                huellas[url] = previas[url]
            continue
        huellas[url] = h
        if url in previas and previas[url] != h:
            cambios.append({"host": host, "url": url, "fuentes": [f["nombre"] for f in fuentes]})
    return {"huellas": huellas, "cambios": cambios}


def _apify(c, fuentes: list[dict], token: str) -> list[dict]:
    if not token:
        return []
    resultado = []
    for f in fuentes:
        if f["via"] != "apify" or not (actor := _actor(f["url"])):
            continue
        datos = red.actor_apify(c, token, actor) or {"estado": "sin leer", "precio_usd": None}
        configurado = (f["parametros"] or {}).get("precio_oferta_usd")
        resultado.append({"fuente": f["nombre"], "actor": actor, **datos, "precio_configurado": configurado,
                          "difiere": datos["precio_usd"] is not None and configurado is not None
                          and datos["precio_usd"] != configurado})
    return resultado


def revisar(engine: Engine, c: httpx.Client | None = None, *, token_apify: str = "",
            dormir: Callable[[float], None] = time.sleep, hoy: str | date | None = None,
            candidatas: list[dict] | None = None) -> int | None:
    """El informe de hoy; None si ya existe uno (una vez al día, sin volver a pedir nada)."""
    dia = date.fromisoformat(hoy) if isinstance(hoy, str) else (hoy or _hoy())
    c = c or red.cliente()
    with sesion_sistema(engine) as s:
        if repo_vigia.informe_de(s, dia) is not None:
            return None
        ayer = repo_vigia.ultimo_antes_de(s, dia)
        fuentes = repo_vigia.fuentes_vigiladas(s)
        hosts = _hosts(fuentes)
        contenido = {"fuentes": _salud(s, fuentes, ayer)}
        contenido["robots"], paradas = _robots(s, c, hosts, ayer, dormir)
        contenido["condiciones"] = _condiciones(s, c, hosts, ayer, dormir)
        contenido["apify"] = _apify(c, fuentes, token_apify)
        contenido["murcia"] = {"responde_json": red.responde_json(c, MURCIA)}
        if candidatas is not None:  # T46: hasta 10 calificaciones al día, con tope; nunca activa nada
            contenido["candidatas"] = vigia_candidatas.calificar_hoy(s, candidatas, dia)
        for nombre in paradas:
            log.warning("Vigía: %s parada, su robots.txt veta a Horma o a agentes de IA", nombre)
        return repo_vigia.guardar_informe(s, dia, contenido)
