"""API de lotes (RF-14.18): la mitad de precio y sin prisa. Cada salida pasa después por `completar`, así que
se
valida y se registra como siempre (RT-03 y RT-06)."""
import json
from typing import Protocol

from horma.llm.gateway import _modelo_real
from horma.llm.proveedor import Proveedor, Respuesta

DESCUENTO = 0.5
# Para no pasar del tope antes de saber lo gastado: caracteres por token a la baja y una salida holgada.
# Medido en la carga inicial (4-dic): 6.000 tokens de entrada (2,2 caracteres cada uno) y 1.540 de salida.
CARACTERES_POR_TOKEN = 2.2
TOKENS_SALIDA = 1600


class ClienteLotes(Protocol):
    def enviar(self, peticiones: list[dict]) -> str:
        """Manda las peticiones (`id`, `modelo`, `sistema`, `usuario`, `esquema`); devuelve el id del lote."""

    def recoger(self, lote_id: str) -> dict[str, Respuesta | None] | None:
        """None si aún no ha terminado; si no, la respuesta de cada petición (None si falló)."""


def precios(modelo: str) -> tuple[float, float]:
    return _modelo_real(modelo)[1]


def peticion(agente, entrada, identificador: str) -> dict:
    return {"id": identificador, "alias": agente.modelo, "modelo": _modelo_real(agente.modelo)[0],
            "sistema": agente.prompt(), "usuario": entrada.model_dump_json(),
            "esquema": agente.salida.model_json_schema()}


def estimar(p: dict) -> float:
    """USD que costará una petición del lote, estimado."""
    entrada, salida = precios(p["alias"])
    tokens = (len(p["sistema"]) + len(p["usuario"]) + len(json.dumps(p["esquema"]))) / CARACTERES_POR_TOKEN
    return (tokens * entrada + TOKENS_SALIDA * salida) / 1_000_000 * DESCUENTO


class YaRespondida:
    """Entrega a `completar` la respuesta del lote; si no vale, la siguiente petición es una llamada
    normal."""

    def __init__(self, respuesta: Respuesta, normal: Proveedor):
        self._respuesta: Respuesta | None = respuesta
        self._normal = normal

    def generar(self, **kw) -> Respuesta:
        if (r := self._respuesta) is not None:
            self._respuesta = None
            return Respuesta(r.texto, r.tokens_entrada, r.tokens_salida, factor=DESCUENTO)
        return self._normal.generar(**kw)
