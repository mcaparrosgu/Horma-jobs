"""Candidatas del vigía (spec 014, T46; RF-14.29 y 14.30). Por código: lee las semillas, quita lo que ya tiene
calificación, y pide hasta 10 calificaciones al día mientras el gasto del día no llegue al tope
(`tope_vigia_usd`, 0,30 USD). Nunca activa nada: mandan la calificación y el OK de Mar (RF-14.30)."""
import json
from pathlib import Path

from horma.config import ajustes
from horma.tools import dominio
from horma.web.repositories import ingesta as repo
from horma.web.repositories import tareas
from horma.web.repositories import vigia as repo_vigia

RUTA = Path(__file__).resolve().parents[3] / "config" / "candidatas.json"
MAX_POR_DIA = 10
TIPO_CALIFICAR = "calificar_fuente"


def cargar(ruta: Path = RUTA) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))["candidatas"]


def calificar_hoy(s, candidatas: list[dict], dia) -> dict:
    """Pide las calificaciones de hoy: cuántas candidatas nuevas hay, cuántas se pidieron y cuántas quedan."""
    conocidos = repo_vigia.dominios_conocidos(s)
    nuevas, vistos = [], set()
    for c in candidatas:
        d = dominio.de_calificacion(c["url"]) or c["url"]
        if d not in conocidos and d not in vistos:
            vistos.add(d)
            nuevas.append((d, c))
    tope = repo.ajuste(s, "tope_vigia_usd")
    gastado = repo_vigia.gasto_calificaciones_del_dia(s, dia)
    a = ajustes()
    pedidas = 0
    for d, c in nuevas[:MAX_POR_DIA]:
        if gastado >= tope:
            break
        cid = repo.crear_calificacion(s, c["url"], d)
        tareas.encolar(s, None, TIPO_CALIFICAR, cid, a.tope_coste_tarea, a.tope_reintentos_tarea)
        pedidas += 1
    return {"nuevas": len(nuevas), "calificadas": pedidas, "pendientes": len(nuevas) - pedidas,
            "tope_alcanzado": gastado >= tope}
