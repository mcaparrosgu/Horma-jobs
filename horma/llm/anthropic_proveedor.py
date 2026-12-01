"""Único archivo del proyecto que importa el SDK de Anthropic (RT-02)."""
import json

import anthropic

from horma.llm.proveedor import Respuesta


class ProveedorAnthropic:
    def __init__(self, api_key: str):
        self._cliente = anthropic.Anthropic(api_key=api_key)

    def generar(self, *, modelo: str, sistema: str, usuario: str, esquema: dict,
                timeout: float) -> Respuesta:
        r = self._cliente.messages.create(timeout=timeout, **_parametros(modelo, sistema, usuario, esquema))
        if r.stop_reason == "max_tokens":  # respuesta cortada: la herramienta llega vacía o a medias
            raise RuntimeError("El modelo agotó max_tokens antes de terminar la salida.")
        return _respuesta(r)


def _parametros(modelo: str, sistema: str, usuario: str, esquema: dict) -> dict:
    # Salida estructurada: una herramienta cuyo esquema es el de salida. Los modelos 5.x no
    # admiten forzarla (tool_choice "tool"/"any"), así que va en "auto" y el sistema la exige.
    return {"model": modelo, "max_tokens": 16000,
            "system": f"{sistema}\n\nResponde únicamente llamando a la herramienta `salida`.",
            "messages": [{"role": "user", "content": usuario}],
            "tools": [{"name": "salida", "description": "Devuelve el resultado.", "input_schema": esquema}],
            "tool_choice": {"type": "auto"}}


def _respuesta(r) -> Respuesta:
    bloque = next(b for b in r.content if b.type == "tool_use")
    return Respuesta(texto=json.dumps(bloque.input, ensure_ascii=False),
                     tokens_entrada=r.usage.input_tokens, tokens_salida=r.usage.output_tokens)


class LotesAnthropic:
    """API de lotes (`horma.llm.lotes.ClienteLotes`)."""

    def __init__(self, api_key: str):
        self._lotes = anthropic.Anthropic(api_key=api_key).messages.batches

    def enviar(self, peticiones: list[dict]) -> str:
        return self._lotes.create(requests=[
            {"custom_id": p["id"],
             "params": _parametros(p["modelo"], p["sistema"], p["usuario"], p["esquema"])}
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
