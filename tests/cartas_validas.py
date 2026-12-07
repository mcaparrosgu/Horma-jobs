"""Cartas que cumplen la rúbrica de código (spec 013, RF-13.11) para los tests de flujo con modelo simulado.
Cada frase lleva su traza contra una línea del CV de los tests («Camarera en Bar Sol, 2020-2023»)."""

import re

FRAGMENTO = "Camarera en Bar Sol, 2020-2023"
_FRASES = re.compile(r"(?<=[.!?])\s+")

_APERTURA = (
    "El puesto de {titulo} en {empresa} me interesa porque llevo tres años atendiendo mesas en sala. "
    "{marca} Allí aprendí a organizar el servicio con calma, a tratar con amabilidad a cada cliente y a "
    "mantener la barra ordenada durante los turnos más largos del fin de semana."
)
_CUERPO = (
    "Mi día a día consistía en recibir a los clientes, tomar nota de cada pedido y cobrar en caja con el "
    "TPV. Cerraba la caja al final de cada turno y dejaba la sala preparada para el equipo de la mañana. "
    "Esa rutina me enseñó a trabajar con rapidez sin perder la atención al detalle."
)
_CIERRE = (
    "Me gustaría seguir aprendiendo de un equipo con más volumen de trabajo y aportar mi experiencia en "
    "sala. Quedo con ganas de contarlo con más calma en una entrevista."
)


def carta_valida(marca: str = "Trabajé en Bar Sol desde 2020.", despedida: str = "Un saludo",
                 titulo: str = "Camarera", empresa: str = "Bar Luna") -> dict:
    parrafos = [_APERTURA.format(marca=marca, titulo=titulo, empresa=empresa), _CUERPO, _CIERRE]
    saludo = f"Hola, equipo de selección de {empresa}:"
    contenido = saludo + "\n" + "\n".join(parrafos) + f"\n{despedida}"
    frases = [f for p in parrafos for f in _FRASES.split(p) if f.strip()]
    return {"contenido": contenido, "traza": [{"frase": f, "fragmento": FRAGMENTO} for f in frases]}
