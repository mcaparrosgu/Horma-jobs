"""Servicio de `/costes`: coste y errores por día, agente y modelo, tareas en error y alertas (RF-4.7)."""
from sqlalchemy import Engine

from horma.web import alertas as avisos
from horma.web.db import sesion_sistema
from horma.web.repositories import avisame
from horma.web.repositories import costes as repo
from horma.web.services import topes
from horma.web.services.avisame import estado_de_la_venta

DIAS = 30


def con_texto(filas: list[dict]) -> list[dict]:
    """Cada aviso, con nombre y cifras ya redactados por `alertas._formato` (un solo sitio para los tipos)."""
    for a in filas:
        a["nombre"], a["cifras"] = avisos._formato(a["tipo"], float(a["valor"]), float(a["umbral"]))
    return filas


def resumen(engine: Engine) -> dict:
    with sesion_sistema(engine) as s:
        return {"dias": repo.por_dia(s, DIAS), "agentes": repo.por_agente(s, DIAS),
                "modelos": repo.por_modelo(s, DIAS), "tareas_en_error": repo.tareas_en_error(s),
                "alertas": con_texto(repo.alertas_recientes(s)), "avisame": avisame.totales(s),
                "avisame_venta": estado_de_la_venta(s),
                **topes.resumen(s)}
