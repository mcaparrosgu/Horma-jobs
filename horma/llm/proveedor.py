from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Respuesta:
    texto: str  # JSON de la salida estructurada
    tokens_entrada: int
    tokens_salida: int
    factor: float = 1.0  # sobre el precio de lista (0,5 por la API de lotes)
    # Caché de prompt: `tokens_entrada` es solo lo que no pasó por ella.
    tokens_cache_lectura: int = 0
    tokens_cache_escritura: int = 0
    tokens_pensamiento: int | None = None  # de `tokens_salida`; nulo sin desglose (RF-17.48)


# Precio de la caché de prompt sobre el de la entrada: leer, 0,1; escribir con duración de 1 hora, 2.
LECTURA_CACHE = 0.1
ESCRITURA_CACHE_1H = 2.0


class Proveedor(Protocol):
    def generar(self, *, modelo: str, sistema: str, usuario: str, esquema: dict,
                timeout: float) -> Respuesta: ...
