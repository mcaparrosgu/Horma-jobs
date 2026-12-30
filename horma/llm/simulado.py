"""Proveedor simulado: respuestas predefinidas, sin red. Para tests y `--simulado`."""
import json

from horma.llm.proveedor import Respuesta

LECTOR = "Eres un lector automático de CV"
LECTURA_NEUTRA = {"criterios": [{"criterio": f"Requisito {i}", "muestra": False, "cita": ""}
                                for i in range(1, 5)], "instrucciones_embebidas": []}


class ProveedorSimulado:
    """`llamadas`: las del modelo mayor, en orden. Las del `lector-ia` (modelo pequeño) van aparte, en
    `lecturas`, y se responden con `lector` o, si no hay, con una lectura que no encuentra nada."""

    def __init__(self, respuestas: list, lector: list | None = None):
        self._respuestas = list(respuestas)
        self._lector = list(lector or [])
        self.llamadas: list[dict] = []
        self.lecturas: list[dict] = []

    def generar(self, *, modelo: str, sistema: str, usuario: str, esquema: dict,
                timeout: float, **variacion) -> Respuesta:
        if sistema.startswith(LECTOR):
            self.lecturas.append({"modelo": modelo, "sistema": sistema, "usuario": usuario})
            if self._lector:
                r = self._lector.pop(0)
            elif (self._respuestas and isinstance(self._respuestas[0], dict)
                  and "criterios" in self._respuestas[0]):
                r = self._respuestas.pop(0)   # tests del lector solo: su respuesta va en la cola general
            else:
                r = LECTURA_NEUTRA
        else:
            self.llamadas.append({"modelo": modelo, "sistema": sistema, "usuario": usuario, **variacion})
            r = self._respuestas.pop(0) if self._respuestas else {}
        if isinstance(r, BaseException):
            raise r
        texto = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
        return Respuesta(texto=texto, tokens_entrada=max(1, len(usuario) // 4),
                         tokens_salida=max(1, len(texto) // 4))
