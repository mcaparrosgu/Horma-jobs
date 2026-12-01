"""Filtro por código antes de entregar (RF-14.12): España, título, URL, texto, cierre y antigüedad."""
import re
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime

from horma.tools import lugar
from horma.tools.normalizar import OfertaNormalizada, a_fecha_hora

# Un remoto «en cualquier sitio» o «en Europa» deja a España elegible.
_ABIERTO = re.compile(r"(?i)\b(worldwide|anywhere|global|europe|europa|emea|european union|eu)\b")


def fecha(valor) -> datetime | None:
    """ISO, epoch, RFC 822 (feeds) o dd/mm/aaaa."""
    if d := a_fecha_hora(valor):
        return d
    if not isinstance(valor, str):
        return None
    try:
        d = parsedate_to_datetime(valor)
        return d if d.tzinfo else d.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        pass
    if m := re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", valor):
        try:
            return datetime(int(m[3]), int(m[2]), int(m[1]), tzinfo=UTC)
        except ValueError:
            pass
    return None


def de_espana(o: OfertaNormalizada) -> bool:
    ubicacion = o.datos.get("ubicacion") or ""
    if lugar.reconocer(ubicacion, o.datos.get("pais")).espana:
        return True
    if o.datos.get("pais"):
        return False
    remoto = o.datos.get("remoto") in (True, "sí") or re.search(r"(?i)anywhere|worldwide", ubicacion)
    # Una lista de países que nombra España ya la reconoce `lugar`; aquí queda «remoto en cualquier sitio».
    return bool(remoto and _ABIERTO.search(ubicacion))


def motivo(o: OfertaNormalizada, ahora: datetime, antiguedad_dias: float, *, extracto: bool) -> str | None:
    """None si la oferta entra; si no, el motivo con el que se cuenta en el embudo."""
    if not o.datos.get("titulo"):
        return "sin_titulo"
    if not o.url:
        return "sin_url"
    if not de_espana(o):
        return "fuera_espana"
    if not extracto and not o.datos.get("descripcion"):
        return "sin_texto"
    if o.caduca:
        return "cerrada" if o.caduca <= ahora else None
    publicada = fecha(o.datos.get("fecha"))
    if publicada and ahora - publicada > timedelta(days=antiguedad_dias):
        return "antigua"
    return None
