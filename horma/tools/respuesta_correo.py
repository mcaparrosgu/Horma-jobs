"""Qué mueve un correo de empresa según su etiqueta (spec 011, RF-11.19b, 11.19c y 11.20). Sin base de
datos: la aplica `web/services/respuestas.py`."""
from dataclasses import dataclass

from horma.schemas.candidatura import transicion_por_respuesta

FRASES = {"confirmacion": "La empresa confirma que ha recibido tu candidatura",
          "entrevista": "La empresa te propone una entrevista",
          "rechazo": "La empresa no sigue adelante con tu candidatura",
          "piden_informacion": "La empresa te pide información"}


@dataclass(frozen=True)
class Efecto:
    etiqueta: str
    nota: str | None = None  # para el historial; `None`: no se anota nada
    envio_a: str | None = None
    candidatura_a: str | None = None
    motivo_cierre: str | None = None


def efecto(etiqueta: str, *, con_ordenes: bool, modo: str, envio_estado: str,
           candidatura_estado: str) -> Efecto:
    if con_ordenes or etiqueta not in FRASES:  # RT-07: un correo con órdenes no desencadena nada
        return Efecto("otro")
    envio_a = "enviada" if etiqueta == "confirmacion" and envio_estado == "sin_confirmar" else None
    nota = FRASES[etiqueta]
    if modo != "real":  # un envío de prueba no mueve la candidatura
        return Efecto(etiqueta, f"{nota} (envío de prueba)", envio_a)
    p = transicion_por_respuesta(candidatura_estado, etiqueta)
    if p.tipo == "transicion":
        return Efecto(etiqueta, nota, envio_a, p.destino, p.motivo)
    return Efecto(etiqueta, nota, envio_a)
