"""Cuándo toca cada cosa de la tanda (spec 011, RF-11.21 y 11.21b). Solo fechas: sin reloj propio ni base."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def local(ahora: datetime, huso: str) -> datetime:
    return ahora.astimezone(ZoneInfo(huso))


def toca_hoy(ahora: datetime, hora: time, dias: list[int]) -> date | None:
    """La fecha de hoy si es día de tanda y ya pasó su hora (también si el equipo se enciende más tarde)."""
    if ahora.isoweekday() in dias and ahora.time() >= hora:
        return ahora.date()
    return None


def vispera(ahora: datetime, dias: list[int], desde: time) -> date | None:
    """La fecha de mañana si mañana hay tanda y ya es `desde` o más tarde."""
    manana = ahora.date() + timedelta(days=1)
    return manana if manana.isoweekday() in dias and ahora.time() >= desde else None


def proxima(ahora: datetime, dias: list[int], lanzada_hoy: bool) -> date | None:
    """El día de la siguiente tanda; hoy cuenta mientras no haya salido."""
    for salto in range(1 if lanzada_hoy else 0, 8):
        dia = ahora.date() + timedelta(days=salto)
        if dia.isoweekday() in dias:
            return dia
    return None
