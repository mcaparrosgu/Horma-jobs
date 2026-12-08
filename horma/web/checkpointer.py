"""Checkpointer de Postgres para el flujo `candidatura` (RF-4.3). Vive en la web porque `horma.flows` no
puede importar psycopg: aquí se crea el `PostgresSaver` y se inyecta en `LangGraphFlow`. Las tablas las crea
la migración 0008 (con el rol migrador); `horma_app` solo lee y escribe, y la RLS (`s15_seguridad`) le
deja ver solo los hilos de las candidaturas de la usuaria puesta en la conexión.

El hilo de una candidatura es `candidatura-<id>`: existe desde que se prepara hasta que se aprueba
o se cierra."""
import logging
from collections.abc import Iterator
from contextlib import contextmanager

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg import Connection
from psycopg.rows import dict_row
from sqlalchemy import Engine
from sqlalchemy.engine import make_url

from horma.config import ajustes
from horma.flows import registry

log = logging.getLogger("horma.checkpointer")


def hilo_de(candidatura_id: int) -> str:
    return f"candidatura-{candidatura_id}"


def conninfo(url: str) -> str:
    """URL de SQLAlchemy (`postgresql+psycopg://…`) → la que entiende psycopg."""
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


def crear(url: str) -> PostgresSaver:
    """Un `PostgresSaver` con su propia conexión (autocommit y filas como diccionarios, como pide)."""
    conexion = Connection.connect(conninfo(url), autocommit=True, prepare_threshold=0, row_factory=dict_row)
    return PostgresSaver(conexion)


@contextmanager
def del_saver(engine: Engine, usuaria_id: int) -> Iterator[PostgresSaver]:
    """Un checkpointer con una conexión propia de esta tarea y `app.usuaria_id` puesto: la RLS de los
    puntos de control (RF-15.23) solo deja ver los hilos de sus candidaturas. Se cierra al salir."""
    saver = crear(engine.url.render_as_string(hide_password=False))
    try:
        # Con autocommit no hay transacción: el ajuste vale para la conexión entera (is_local = false).
        saver.conn.execute("select set_config('app.usuaria_id', %s, false)", (str(usuaria_id),))
        yield saver
    finally:
        saver.conn.close()


def con_langgraph() -> bool:
    return ajustes().horma_flow_impl == "langgraph"


@contextmanager
def flujo_candidatura(engine: Engine, usuaria_id: int, proveedor=None) -> Iterator:
    """El flujo `candidatura` con la implementación configurada. Con `langgraph` lleva el checkpointer de
    Postgres, con la conexión de esta tarea y de `usuaria_id`; con `plain` no guarda nada."""
    if not con_langgraph():
        yield registry.crear_flujo("candidatura", proveedor=proveedor)
        return
    with del_saver(engine, usuaria_id) as saver:
        yield registry.crear_flujo("candidatura", proveedor=proveedor, checkpointer=saver)


def borrar_hilo(engine: Engine, usuaria_id: int, candidatura_id: int) -> None:
    """Borra el hilo si existe. Sin `langgraph` no hace nada. Un fallo no debe romper quien llama."""
    if not con_langgraph():
        return
    try:
        with del_saver(engine, usuaria_id) as saver:
            saver.delete_thread(hilo_de(candidatura_id))
    except Exception as e:  # noqa: BLE001 - el hilo es un efecto secundario: se registra y se sigue
        log.warning("no se pudo borrar el hilo de la candidatura %s: %s", candidatura_id, type(e).__name__)
