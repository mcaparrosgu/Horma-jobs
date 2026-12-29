"""Registros (log): nivel por `LOG_LEVEL` y motivos de error sin texto de la usuaria (RF-4.7c)."""
import logging

from horma.config import ajustes
from horma.flows.base import ErrorDePaso
from horma.llm.gateway import SalidaInvalida
from horma.llm.metricas import TopeSuperado

_NIVELES = {"debug", "info", "warning", "error", "critical"}


def configurar_logs() -> int:
    """Aplica `LOG_LEVEL` (un nombre inválido cae a INFO). Devuelve el nivel aplicado."""
    nombre = ajustes().log_level.strip().lower()
    nivel = getattr(logging, nombre.upper()) if nombre in _NIVELES else logging.INFO
    logging.basicConfig(level=nivel, force=True)
    logging.getLogger().setLevel(nivel)
    for cliente in ("httpx", "httpcore"):  # anotan cada dirección entera, también la que pega un usuario
        logging.getLogger(cliente).setLevel(logging.WARNING)
    iniciar_sentry()
    return nivel


def sin_datos_personales(evento: dict, _pista: dict) -> dict:
    """Filtro de Sentry (RF-18.20): del evento solo salen el tipo de error y la pila (archivo, línea y
    función). Fuera la petición, la usuaria, el mensaje de la excepción (puede llevar texto de un CV), las
    variables locales y las migas de pan."""
    for clave in ("request", "user", "server_name", "extra", "breadcrumbs", "contexts"):
        evento.pop(clave, None)
    for excepcion in evento.get("exception", {}).get("values", []):
        excepcion.pop("value", None)
        for marco in excepcion.get("stacktrace", {}).get("frames", []):
            for campo in ("vars", "context_line", "pre_context", "post_context"):
                marco.pop(campo, None)
    return evento


def iniciar_sentry() -> bool:
    """Arranca Sentry solo si hay `SENTRY_DSN`: sin datos por defecto, sin trazas y con el filtro anterior."""
    a = ajustes()
    if not a.sentry_dsn.strip():
        return False
    import sentry_sdk

    sentry_sdk.init(
        dsn=a.sentry_dsn.strip(), environment=a.app_env, send_default_pii=False,
        include_local_variables=False, traces_sample_rate=0, before_send=sin_datos_personales)
    return True


def _causa_segura(causa: BaseException | str) -> str:
    """Texto fijo escrito por el código (str o ValueError exacto); de cualquier otra excepción, solo
    su clase, porque su mensaje puede llevar datos de la usuaria (p. ej. un ValidationError)."""
    if isinstance(causa, str):
        return causa
    if type(causa) is ValueError:
        return str(causa)
    return type(causa).__name__


def motivo_seguro(e: BaseException) -> str:
    """Motivo apto para `tareas.motivo_error` y el log: paso, tipo de error y mensaje fijo."""
    if isinstance(e, TopeSuperado):
        return "tope de coste superado"
    if isinstance(e, SalidaInvalida):
        return "la salida del modelo no cumple el formato esperado"
    if isinstance(e, ErrorDePaso):
        causa = motivo_seguro(e.causa) if isinstance(e.causa, BaseException) else e.causa
        return f"paso {e.paso}: {causa}"
    return _causa_segura(e)
