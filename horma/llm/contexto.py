"""Datos de la usuaria en curso, para que la puerta única los tape antes de llamar al modelo (spec 015).

Los pone el `worker` al tomar una tarea (y cualquier llamada síncrona de la API) con `de_usuaria`; sin usuaria
(la ingesta), no hay contexto y solo se tapan los patrones genéricos. Es una variable de contexto: cada hilo o
tarea ve la suya."""
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_ACTUAL: ContextVar[dict | None] = ContextVar("datos_de_la_usuaria", default=None)


@contextmanager
def de_usuaria(datos: dict | None) -> Iterator[None]:
    """`datos`: `{"nombre": ...}`; el correo, el teléfono y los enlaces se tapan por su forma."""
    token = _ACTUAL.set(datos)
    try:
        yield
    finally:
        _ACTUAL.reset(token)


def actuales() -> dict | None:
    return _ACTUAL.get()
