"""Único archivo del proyecto que importa el SDK de Anthropic (RT-02)."""
import functools
import json
from datetime import datetime

import anthropic

from horma.llm.proveedor import Respuesta


@functools.cache
def _cliente(api_key: str) -> anthropic.Anthropic:
    """Un cliente por clave, para reutilizar la conexión entre llamadas (RF-10.23b)."""
    return anthropic.Anthropic(api_key=api_key)


class ProveedorAnthropic:
    def __init__(self, api_key: str):
        self._cliente = _cliente(api_key)

    def generar(self, *, modelo: str, sistema: str, usuario: str, esquema: dict,
                timeout: float, esfuerzo: str | None = None, pensar: bool | None = None) -> Respuesta:
        r = self._cliente.messages.create(timeout=timeout, **_parametros(modelo, sistema, usuario, esquema),
                                          **_variacion(modelo, esfuerzo, pensar))
        if r.stop_reason == "max_tokens":  # respuesta cortada: la herramienta llega vacía o a medias
            raise RuntimeError("El modelo agotó max_tokens antes de terminar la salida.")
        return _respuesta(r)


def _parametros(modelo: str, sistema: str, usuario: str, esquema: dict, cache: bool = False) -> dict:
    # Salida estructurada: una herramienta cuyo esquema es el de salida. Los modelos 5.x no
    # admiten forzarla (tool_choice "tool"/"any"), así que va en "auto" y el sistema la exige.
    # Con `cache`, la parte fija (herramienta y sistema) lleva la marca de la caché de 1 hora (D-247).
    sistema = f"{sistema}\n\nResponde únicamente llamando a la herramienta `salida`."
    if cache:
        sistema = [{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral", "ttl": "1h"}}]
    return {"model": modelo, "max_tokens": 16000,
            "system": sistema,
            "messages": [{"role": "user", "content": usuario}],
            "tools": [{"name": "salida", "description": "Devuelve el resultado.", "input_schema": esquema}],
            "tool_choice": {"type": "auto"}}


def _variacion(modelo: str, esfuerzo: str | None, pensar: bool | None) -> dict:
    """Solo para medir (spec 017, T25): el esfuerzo (`output_config.effort`) y apagar el pensamiento previo.
    Según la documentación, Haiku 5.5 lo apaga con `disabled` y Sonnet 5.5, con `between_tools`; ambos, solo
    hasta `high`. Con otro modelo no se sabe cómo, y no se adivina."""
    extra: dict = {}
    if esfuerzo is not None:
        extra["output_config"] = {"effort": esfuerzo}
    if pensar is False:
        tipo = "disabled" if modelo.startswith("claude-haiku-5-5") else (
            "between_tools" if modelo.startswith("claude-sonnet-5-5") else None)
        if tipo is None:
            raise ValueError(f"No se sabe apagar el pensamiento de {modelo}.")
        if esfuerzo in ("xhigh", "max"):
            raise ValueError("Sin pensar solo vale con esfuerzo de low a high.")
        extra["thinking"] = {"type": tipo}
    return extra


def _respuesta(r) -> Respuesta:
    bloque = next(b for b in r.content if b.type == "tool_use")
    return Respuesta(texto=json.dumps(bloque.input, ensure_ascii=False),
                     tokens_entrada=r.usage.input_tokens, tokens_salida=r.usage.output_tokens,
                     tokens_cache_lectura=getattr(r.usage, "cache_read_input_tokens", 0) or 0,
                     tokens_cache_escritura=getattr(r.usage, "cache_creation_input_tokens", 0) or 0,
                     tokens_pensamiento=getattr(getattr(r.usage, "output_tokens_details", None),
                                                "thinking_tokens", None))


class LotesAnthropic:
    """API de lotes (`horma.llm.lotes.ClienteLotes`)."""

    def __init__(self, api_key: str):
        self._lotes = _cliente(api_key).messages.batches

    def enviar(self, peticiones: list[dict]) -> str:
        return self._lotes.create(requests=[
            {"custom_id": p["id"],
             "params": _parametros(p["modelo"], p["sistema"], p["usuario"], p["esquema"], cache=True)}
            for p in peticiones]).id

    def recoger(self, lote_id: str) -> dict[str, Respuesta | None] | None:
        if self._lotes.retrieve(lote_id).processing_status != "ended":
            return None
        salida: dict[str, Respuesta | None] = {}
        for r in self._lotes.results(lote_id):
            mensaje = r.result.message if r.result.type == "succeeded" else None
            util = mensaje and any(b.type == "tool_use" for b in mensaje.content)
            salida[r.custom_id] = _respuesta(mensaje) if util else None
        return salida

    def cancelar(self, lote_id: str) -> None:
        try:
            if self._lotes.retrieve(lote_id).processing_status == "in_progress":
                self._lotes.cancel(lote_id)
        except anthropic.NotFoundError:
            pass

    def borrar(self, lote_id: str) -> bool:
        try:
            if self._lotes.retrieve(lote_id).processing_status != "ended":
                return False   # Anthropic solo borra un lote terminado
            self._lotes.delete(lote_id)
        except anthropic.NotFoundError:
            pass   # ya no está: es lo que se quería
        return True

    def listar(self) -> list[tuple[str, datetime]]:
        return [(b.id, b.created_at) for b in self._lotes.list(limit=100)]   # el iterador pasa de página
