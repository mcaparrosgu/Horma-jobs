"""Agregados de coste y errores de `llm_llamadas` para `/costes` (RF-4.7), por funciones de la base: la app no
la lee (RF-15.24). Solo cifras: nunca ids de usuaria ni de tarea, ni texto."""
from sqlalchemy import text
from sqlalchemy.orm import Session


def _filas(s: Session, sql: str, **parametros) -> list[dict]:
    resultado = []
    for f in s.execute(text(sql), parametros).mappings().all():
        resultado.append({k: (float(v) if hasattr(v, "as_tuple") else
                              v.isoformat() if hasattr(v, "isoformat") else v) for k, v in f.items()})
    return resultado


def por_dia(s: Session, dias: int = 30) -> list[dict]:
    return _filas(s, "select * from costes_por_dia(:d)", d=dias)


def por_agente(s: Session, dias: int = 30) -> list[dict]:
    return _filas(s, "select * from costes_por_agente(:d)", d=dias)


def por_modelo(s: Session, dias: int = 30) -> list[dict]:
    return _filas(s, "select * from costes_por_modelo(:d)", d=dias)


def tareas_en_error(s: Session) -> list[dict]:
    return [{"tipo": t, "n": n} for t, n in s.execute(text("select tipo, n from tareas_en_error_por_tipo()"))]


def alertas_recientes(s: Session, dias: int = 7) -> list[dict]:
    return _filas(s, "select tipo, detalle, valor, umbral, creada_en, correo_enviado from alertas "
                     "where creada_en >= now() - make_interval(days => :d) order by creada_en desc",
                  d=dias)
