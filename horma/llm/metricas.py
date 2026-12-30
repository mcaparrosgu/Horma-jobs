"""RT-06: una fila por llamada al modelo, sin el texto de la usuaria."""
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Llamada:
    agente: str
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    coste: float
    latencia_ms: int
    resultado: str  # ok | salida_invalida | error
    senales_entrada: tuple[str, ...] = ()  # solo tipos de señal (RF-4.5), nunca texto
    tokens_pensamiento: int | None = None  # RF-17.48: de `tokens_salida`; nulo sin desglose
    ofertas: int | None = None  # RF-17.48: las ofertas de una tanda del `matcher`; nulo en los demás agentes
    # RF-17.53: (entrada, salida) tapadas, solo si un bloque `capturar(con_textos=True)` las pide. Fuera del
    # `repr` y del registro en memoria: RT-06 sigue sin texto.
    textos: tuple[str, str | None] | None = field(default=None, repr=False, compare=False)


class TopeSuperado(Exception):
    """El coste acumulado en el bloque `capturar(tope=…)` ya supera el tope: no se hace otra llamada."""


_registro: deque[Llamada] = deque(maxlen=1000)
_destinos: list[Callable[[Llamada], None]] = []
_topes: list[tuple[list[Llamada], float]] = []
_piden_textos: list[bool] = []   # un elemento por bloque `capturar` abierto


def registrar(llamada: Llamada) -> None:
    _registro.append(replace(llamada, textos=None))
    for destino in list(_destinos):
        destino(llamada)


@contextmanager
def capturar(tope: float | None = None, al_cerrar: Callable[[Llamada], None] | None = None,
             con_textos: bool = False) -> Iterator[list[Llamada]]:
    """Recoge las llamadas hechas dentro del bloque (el worker las guarda en `llm_llamadas`).
    Con `tope` (USD), `comprobar_tope()` corta antes de la llamada siguiente si lo acumulado ya lo supera.
    Con `al_cerrar`, cada llamada se entrega en cuanto termina (RF-18.7): el gasto no espera al final.
    Con `con_textos`, la puerta adjunta a cada llamada el texto que entró y salió, tapado (RF-17.53)."""
    recogidas: list[Llamada] = []

    def destino(llamada: Llamada) -> None:
        recogidas.append(llamada)
        if al_cerrar:
            al_cerrar(llamada)

    _destinos.append(destino)
    _piden_textos.append(con_textos)
    if tope is not None:
        _topes.append((recogidas, tope))
    try:
        yield recogidas
    finally:
        _destinos.remove(destino)
        _piden_textos.remove(con_textos)
        if tope is not None:
            _topes.remove((recogidas, tope))


def piden_textos() -> bool:
    """La puerta única lo mira al cerrar cada llamada: si algún bloque abierto quiere los textos."""
    return any(_piden_textos)


def comprobar_tope() -> None:
    """La puerta única lo llama antes de cada llamada al modelo (RF-3.11)."""
    for recogidas, tope in _topes:
        gastado = sum(ll.coste for ll in recogidas)
        if gastado > tope:
            raise TopeSuperado(f"tope de coste superado ({gastado:.6f} > {tope:.6f})")


def registradas() -> list[Llamada]:
    return list(_registro)


def vaciar() -> None:
    _registro.clear()
