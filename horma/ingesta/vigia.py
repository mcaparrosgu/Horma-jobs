"""Comprobaciones de red del vigía (RF-14.28): `robots.txt`, condiciones de uso, el conector de Apify y
los datos abiertos que hoy no entran. Sin base de datos: cada función devuelve lo que ve y quien llama decide.

Una petición a cada sitio y día, con el `User-Agent` de siempre (D-105). No se insiste ni se cambia de
identidad ante un fallo: lo que no se puede leer se cuenta como «sin leer»."""
import hashlib
import re

import httpx
from protego import Protego

from horma.ingesta.middlewares import AGENTE, AGENTES_IA
from horma.ingesta.scrapy_base import USER_AGENT

ESPERA_S = 20
CAPTCHA = re.compile(r"g-recaptcha|h-captcha|cf-turnstile|captcha", re.I)


def cliente(transporte: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(transport=transporte, timeout=ESPERA_S, follow_redirects=True,
                        headers={"User-Agent": USER_AGENT})


def huella(texto: str) -> str:
    """Sin las diferencias de espacios: una web que solo reordena el HTML no cambia sus condiciones."""
    return hashlib.sha256(" ".join(texto.split()).encode()).hexdigest()


def leer_robots(c: httpx.Client, base: str) -> dict | None:
    """`{"huella", "vetan"}`: los agentes (el robot y los de IA) a los que veta la raíz. Sin `robots.txt`
    (404), nada se veta. None si el servidor no contesta: ni cambio ni parada."""
    try:
        r = c.get(f"{base}/robots.txt")
    except httpx.HTTPError:
        return None
    if r.status_code == 404:
        return {"huella": "", "vetan": []}
    if r.status_code != 200:
        return None
    reglas = Protego.parse(r.text)
    return {"huella": huella(r.text),
            "vetan": [a for a in (AGENTE, *AGENTES_IA) if not reglas.can_fetch(f"{base}/", a)]}


def huella_pagina(c: httpx.Client, url: str) -> str | None:
    try:
        r = c.get(url)
    except httpx.HTTPError:
        return None
    if r.status_code != 200:
        return None
    sin_codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", r.text, flags=re.S | re.I)
    return huella(re.sub(r"<[^>]+>", " ", sin_codigo))  # solo el texto: no cuentan los cambios de marcado


def responde_json(c: httpx.Client, url: str) -> bool | None:
    """¿Contesta datos y no un captcha? Murcia no entra mientras su JSON redirija a uno (clarificaciones)."""
    try:
        r = c.get(url)
    except httpx.HTTPError:
        return None
    if r.status_code != 200 or CAPTCHA.search(r.text[:5000]):
        return False
    return r.text.lstrip()[:1] in ("[", "{")


def actor_apify(c: httpx.Client, token: str, actor: str) -> dict | None:
    """Estado y precio por resultado del conector (RF-14.28)."""
    try:
        r = c.get(f"https://api.apify.com/v2/acts/{actor}", headers={"Authorization": f"Bearer {token}"})
    except httpx.HTTPError:
        return None
    if r.status_code == 404:
        return {"estado": "no encontrado", "precio_usd": None}
    if r.status_code != 200:
        return None
    datos = r.json().get("data", {})
    precios = [p for p in datos.get("pricingInfos", []) if p.get("pricingModel") == "PRICE_PER_DATASET_ITEM"]
    return {"estado": "retirado" if datos.get("isDeprecated") else "activo",
            "precio_usd": precios[-1]["pricePerUnitUsd"] if precios else None}
