"""«Ideas para medirlo» (RF-13.4b, D-055; S18). Las preguntas generales son de código; las del puesto las
da el agente `ideas-logros`. Todo son preguntas: nada afirma un dato de ella."""

import hashlib
import re

GENERALES = (
    "¿A cuántas personas atendías en un día?",
    "¿Cuántas personas había en tu equipo, o a cuántas coordinabas?",
    "¿Con qué frecuencia lo hacías (a diario, cada semana, cada mes)?",
    "¿Te renovaron o te ascendieron en este puesto?",
    "¿Qué cambió gracias a tu trabajo (menos errores, más ventas, menos tiempo)?",
)


def huella(cargo: str, descripcion: str) -> str:
    """La misma huella mientras no cambien el cargo ni la descripción."""
    limpio = " ".join(f"{cargo.strip()}\n{descripcion.strip()}".casefold().split())
    return hashlib.sha256(limpio.encode("utf-8")).hexdigest()[:32]


def solo_preguntas(preguntas: list[str]) -> list[str]:
    """Lo que vale de lo que da el modelo: líneas que son una pregunta (entre «¿» y «?») y sin cifras.
    Lo demás se descarta."""
    salida: list[str] = []
    for p in preguntas:
        p = " ".join(p.split())
        if p.startswith("¿") and p.endswith("?") and not re.search(r"\d", p) and p not in salida:
            salida.append(p)
    return salida
