"""La clave con la que dos ofertas son la misma (RF-14.13): el id del ATS o la URL de candidatura canónica."""
import re
from urllib.parse import parse_qsl, urlsplit

from horma.tools.validar_url import url_canonica


def clave(url: str | None) -> str | None:
    if not url or not url.lower().startswith(("https://", "http://")):
        return None
    partes = urlsplit(url)
    consulta = dict(parse_qsl(partes.query))
    if numero := consulta.get("gh_jid"):
        return f"greenhouse:{numero}"
    if partes.hostname and partes.hostname.endswith("greenhouse.io"):
        if m := re.search(r"/jobs/(\d+)", partes.path):
            return f"greenhouse:{m[1]}"
    canonica = url_canonica(url)
    # Sin ruta ni consulta es la portada de un portal: no identifica una oferta.
    return None if urlsplit(canonica).path == "/" and not urlsplit(canonica).query else canonica


def dominio_limpio(texto: str) -> str | None:
    """«https://www.Vetado.es/x» → «vetado.es»."""
    t = texto.strip().casefold()
    host = (urlsplit(t if "://" in t else f"//{t}").hostname or "").rstrip(".").removeprefix("www.")
    return host if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host) else None


def excluida(url: str | None, dominios: list[str]) -> bool:
    host = (urlsplit(url or "").hostname or "").casefold()
    return any(host == d or host.endswith(f".{d}") for d in dominios)
