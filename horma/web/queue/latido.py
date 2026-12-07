"""Latido de la tarea en curso (spec 018, RF-18.2): mientras un `worker` la procesa, pone
`actualizada_en = now()` cada minuto. Sin latido durante 5 minutos, `reclamar_tarea()` la devuelve a la
cola: así una tarea de un `worker` muerto no queda en curso para siempre y una llamada larga al modelo
no se duplica."""
import logging
import threading

from sqlalchemy import Engine, text

log = logging.getLogger("horma.worker")
CADA_S = 60.0


class Latido:
    def __init__(self, engine: Engine, tarea_id: int, cada: float = CADA_S):
        self.engine, self.tarea_id, self.cada = engine, tarea_id, cada
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._correr, name=f"latido-{tarea_id}", daemon=True)

    def _correr(self) -> None:
        while not self._parar.wait(self.cada):
            try:
                with self.engine.begin() as c:  # conexión propia, aparte de la de la tarea
                    c.execute(text("select latir_tarea(:i)"), {"i": self.tarea_id})
            except Exception as e:  # noqa: BLE001 - un latido perdido no tumba la tarea; se reintenta
                log.warning("latido de la tarea %s no enviado (%s)", self.tarea_id, type(e).__name__)

    def __enter__(self) -> "Latido":
        self._hilo.start()
        return self

    def __exit__(self, *_) -> None:
        self._parar.set()
        self._hilo.join(timeout=5)
