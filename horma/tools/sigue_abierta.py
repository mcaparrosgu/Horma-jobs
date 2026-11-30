"""¿Sigue abierta? Una petición a la URL original antes de redactar o enviar (RF-14.21), con las reglas de
RT-15 a RT-17 y la guardia de red en cada salto. Solo se da por cerrada con evidencia: ante la duda,
abierta."""
import re
from urllib.parse import urljoin, urlsplit

import httpx
from protego import Protego

from horma.tools.validar_url import Resolvedor, validar_url

USER_AGENT = "HormaBot/0.1 (hormabot@gmail.com)"
# D-140: su página no se pide nunca; vale la última pasada de Apify.
SIN_PEDIR = ("linkedin.", "indeed.", "infojobs.")
_CERRADA = re.compile(
    r"(?i)(oferta|vacante|puesto|proceso)( de (empleo|trabajo|selección))? (ya )?"
    r"(no (está|se encuentra) (disponible|activ[ao]|abiert[ao])|ha (caducado|finalizado|sido cerrad[ao])|"
    r"está (cerrad[ao]|caducad[ao]|finalizad[ao]))"
    r"|ya no (admite|acepta) (candidaturas|inscripciones)"
    r"|(job|position|vacancy) (is )?no longer (available|accepting applications)|no longer accepting "
    r"applications"
    r"|position has been filled|job has expired")
_MAX_BYTES = 500_000
_SALTOS = 5


def _permitida(c: httpx.Client, url: str) -> bool:
    partes = urlsplit(url)
    r = c.get(f"{partes.scheme}://{partes.netloc}/robots.txt")
    if r.status_code >= 500:
        return False
    return r.status_code >= 300 or Protego.parse(r.text).can_fetch(url, "HormaBot")


def motivo_cierre(url: str | None, *, transporte: httpx.BaseTransport | None = None,
                  resolver: Resolvedor | None = None, timeout: float = 10.0) -> str | None:
    """Por qué está cerrada, o None si no consta."""
    actual = url or ""
    try:
        with httpx.Client(follow_redirects=False, timeout=timeout, transport=transporte,
                          headers={"User-Agent": USER_AGENT}) as c:
            for _ in range(_SALTOS):
                host = (urlsplit(actual).hostname or "").removeprefix("www.")
                if any(p in f"{host}." for p in SIN_PEDIR) or validar_url(actual, resolver) is not None:
                    return None
                if not _permitida(c, actual):
                    return None
                with c.stream("GET", actual) as r:
                    if r.status_code in (404, 410):
                        return f"la página de la oferta responde {r.status_code}"
                    if r.is_redirect and (destino := r.headers.get("location")):
                        actual = urljoin(actual, destino)
                        continue
                    if r.status_code != 200:
                        return None
                    cuerpo = b""
                    for trozo in r.iter_bytes():
                        cuerpo += trozo
                        if len(cuerpo) > _MAX_BYTES:
                            break
                    texto = re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ",
                                   cuerpo.decode(r.encoding or "utf-8", errors="replace"))
                    cerrada = _CERRADA.search(" ".join(texto.split()))
                    return "la página dice que está cerrada" if cerrada else None
    except httpx.HTTPError:
        return None
    return None
