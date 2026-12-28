"""Las tareas de anuncios que se analizaron sin ellas (spec 012, RF-12.45). Vuelve a pasar el texto por
`analizador-oferta`, todos a la vez para que la espera sea la de uno, y se queda solo con las tareas que están
literalmente en él. El que falla no sale: se puntúa sin tareas. Sin acceso a la base de datos.

Entrada: {oferta_id: {"texto", "fuente"?, "url"?}}. Salida: {oferta_id: [tarea, ...]}."""
import contextvars
import logging
from concurrent.futures import ThreadPoolExecutor

from horma.agents.analizador_oferta.agent import AnalizadorOferta
from horma.agents.analizador_oferta.schemas import TextoOferta
from horma.llm.metricas import TopeSuperado
from horma.llm.proveedor import Proveedor
from horma.tools.origen_oferta import MAX_TAREAS, literales

log = logging.getLogger("horma.recomendar")
A_LA_VEZ = 10  # la primera tanda entera (RF-12.45)


def leer(textos: dict[int, dict], proveedor: Proveedor | None = None) -> dict[int, list[str]]:
    def una(oferta_id: int, o: dict) -> tuple[int, list[str] | None]:
        try:
            r = AnalizadorOferta.run(TextoOferta(texto=o["texto"], fuente=o.get("fuente"), url=o.get("url")),
                                     proveedor=proveedor)
        except TopeSuperado:
            return oferta_id, None
        except Exception as e:  # noqa: BLE001 - sin tareas se puntúa igual (RF-12.45)
            log.warning("No se pudieron leer las tareas de la oferta %s (%s)", oferta_id, type(e).__name__)
            return oferta_id, None
        return oferta_id, literales(o["texto"], r.oferta.tareas, "tareas")[0][:MAX_TAREAS]

    if not textos:
        return {}
    with ThreadPoolExecutor(max_workers=A_LA_VEZ) as hilos:
        # Cada hilo, con el contexto de quien llama: la puerta única tapa sus datos (RF-15.4).
        futuros = [hilos.submit(contextvars.copy_context().run, una, i, o) for i, o in textos.items()]
        return {i: tareas for i, tareas in (f.result() for f in futuros) if tareas is not None}
