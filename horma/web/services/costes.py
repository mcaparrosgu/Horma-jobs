"""Servicio de `/costes`: coste y errores por día, agente y modelo, tareas en error y alertas (RF-4.7)."""
from sqlalchemy import Engine

from horma.web import alertas as avisos
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import avisame
from horma.web.repositories import costes as repo
from horma.web.repositories import trazas as repo_trazas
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


def trazas(engine: Engine, usuaria_id: int) -> list[dict]:
    """Las candidaturas del administrador que tienen traza (RF-17.56). Con su RLS: solo las suyas."""
    with sesion_de(engine, usuaria_id) as s:
        return repo_trazas.candidaturas(s)


def traza(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict | None:
    """Una fila por llamada, en orden, y arriba el tiempo y el coste sumados. None si no es suya o no tiene
    traza (RF-17.57): no se distingue una cosa de la otra."""
    with sesion_de(engine, usuaria_id) as s:
        filas = repo_trazas.una(s, candidatura_id)
    if not filas:
        return None
    return {"llamadas": filas,
            "total": {"llamadas": len(filas), "latencia_ms": sum(f["latencia_ms"] for f in filas),
                      "coste": sum(float(f["coste"]) for f in filas)}}

