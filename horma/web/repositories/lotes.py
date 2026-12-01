"""SQL del analizador por lotes (RF-14.17, 14.18), en modo sistema."""
from sqlalchemy import text
from sqlalchemy.orm import Session

# Las del catálogo de una fuente que esperan análisis. Una repetida espera mientras su original siga abierta.
_PENDIENTES = (
    "from ofertas o join fuentes f on f.id = o.fuente_id where o.analisis = 'pendiente' "
    "and o.usuaria_id is null and o.cerrada_en is null "
    "and not exists (select 1 from ofertas p where p.id = o.repetida_de and p.cerrada_en is null) "
    "and not exists (select 1 from tareas t where t.tipo = 'procesar_oferta' and t.entidad_id = o.id "
    "and t.estado in ('pendiente', 'en_curso'))")


def pendientes(s: Session, limite: int) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        f"select o.id, o.texto_crudo as texto, o.url, f.nombre as fuente {_PENDIENTES} "
        "order by o.id desc limit :l"), {"l": limite}).mappings()]


def marcar_enviadas(s: Session, ids: list[int], lote_id: str) -> None:
    s.execute(text("update ofertas set analisis='en_lote', lote_id=:l, lote_enviado_en=now() "
                   "where id = any(:i)"), {"i": ids, "l": lote_id})


def en_camino(s: Session) -> dict[str, list[int]]:
    salida: dict[str, list[int]] = {}
    for lote_id, oferta_id in s.execute(text(
            "select lote_id, id from ofertas where analisis='en_lote' order by lote_enviado_en, id")):
        salida.setdefault(lote_id, []).append(oferta_id)
    return salida


def cuantas_en_camino(s: Session) -> int:
    return s.execute(text("select count(*) from ofertas where analisis='en_lote'")).scalar_one()


def devolver(s: Session, oferta_id: int) -> None:
    s.execute(text("update ofertas set analisis='pendiente', lote_id=null where id=:i"), {"i": oferta_id})


def devolver_viejas(s: Session, horas: int) -> int:
    return s.execute(text(
        "update ofertas set analisis='pendiente', lote_id=null where analisis='en_lote' "
        "and lote_enviado_en < now() - make_interval(hours => :h)"), {"h": horas}).rowcount


def gasto_de_hoy(s: Session) -> float:
    """El del analizador de catálogo (llamadas sin tarea) y el de Apify, en el día natural de Madrid."""
    return float(s.execute(text(
        "select coalesce((select sum(coste) from llm_llamadas where tarea_id is null "
        "and agente = 'analizador-oferta' and (creada_en at time zone 'Europe/Madrid')::date = "
        "(now() at time zone 'Europe/Madrid')::date), 0) + "
        "coalesce((select sum(coste_usd) from ejecuciones_ingesta where "
        "(creada_en at time zone 'Europe/Madrid')::date = (now() at time zone 'Europe/Madrid')::date), 0)"
    )).scalar_one())
