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


# Ninguna fuente ocupa más de esta parte del lote mientras otras esperan (RF-14.18).
PARTE_POR_FUENTE = 0.25


def pendientes(s: Session, limite: int) -> list[dict]:
    """Las más recientes primero, por fecha de publicación (sin ella, la de llegada). Cada fuente tiene
    derecho a una parte fija del lote; lo que sobra de las demás se reparte por fecha."""
    cuota = max(1, int(limite * PARTE_POR_FUENTE))
    return [dict(f) for f in s.execute(text(
        "select id, texto, url, fuente from (select o.id, o.texto_crudo as texto, o.url, f.nombre as fuente, "
        "least(coalesce(o.publicada_en, o.creada_en::date), current_date) as dia, "
        f"row_number() over (partition by o.fuente_id order by least(coalesce(o.publicada_en, "
        f"o.creada_en::date), current_date) desc, o.id desc) as puesto {_PENDIENTES}) c "
        "order by (puesto > :c), dia desc, id desc limit :l"), {"c": cuota, "l": limite}).mappings()]


def han_llegado_las_del_dia(s: Session) -> bool:
    """RF-17.39: ninguna pasada de la ingesta en marcha ni en cola, y ninguna oferta del catálogo por analizar
    o con su lote sin volver."""
    return s.execute(text(
        "select not exists (select 1 from ejecuciones_ingesta where estado in ('pendiente', 'en_curso')) "
        "and not exists (select 1 from ofertas o where o.usuaria_id is null and o.cerrada_en is null "
        "and (o.analisis = 'en_lote' or (o.analisis = 'pendiente' and not exists ("
        "select 1 from ofertas p where p.id = o.repetida_de and p.cerrada_en is null))))")).scalar_one()


def usuarias_que_han_entrado(s: Session, dias: int) -> list[int]:
    """Las cuentas sin baja que han entrado en los últimos `dias` días (RF-17.39)."""
    return list(s.execute(text("select * from usuarias_que_han_entrado(:d)"), {"d": dias}).scalars())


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


def lotes_viejos(s: Session, horas: int) -> set[str]:
    """Los lotes con alguna oferta enviada hace más de `horas`."""
    return set(s.execute(text(
        "select distinct lote_id from ofertas where analisis='en_lote' "
        "and lote_enviado_en < now() - make_interval(hours => :h)"), {"h": horas}).scalars())


def devolver_lote(s: Session, lote_id: str) -> int:
    return s.execute(text("update ofertas set analisis='pendiente', lote_id=null "
                          "where analisis='en_lote' and lote_id=:l"), {"l": lote_id}).rowcount


def anotar_por_borrar(s: Session, lote_id: str, cancelar: bool = False) -> None:
    """Anota un lote para borrarlo (RF-17.45); con `cancelar`, se cancela antes si sigue en marcha. Anotar
    otra vez no quita un `cancelar` ya pedido."""
    s.execute(text("insert into lotes_por_borrar (lote_id, cancelar) values (:l, :c) "
                   "on conflict (lote_id) do update set cancelar = lotes_por_borrar.cancelar or :c"),
              {"l": lote_id, "c": cancelar})


def por_borrar(s: Session) -> list[tuple[str, bool, float]]:
    """Cada lote anotado, si hay que cancelarlo y las horas que lleva anotado."""
    return [(i, c, float(h)) for i, c, h in s.execute(text(
        "select lote_id, cancelar, extract(epoch from now() - creado_en) / 3600 from lotes_por_borrar "
        "order by creado_en, lote_id"))]


def quitar_por_borrar(s: Session, lote_id: str) -> None:
    s.execute(text("delete from lotes_por_borrar where lote_id = :l"), {"l": lote_id})


def conocidos(s: Session) -> set[str]:
    """Los lotes que Horma tiene anotados: en camino (del catálogo o de las tareas de las usuarias) o por
    borrar."""
    return set(s.execute(text(
        "select lote_id from ofertas where analisis='en_lote' and lote_id is not null "
        "union select lote ->> 'id' from tareas where estado = 'en_lote' and lote is not null "
        "union select lote_id from lotes_por_borrar")).scalars())


def gasto_de_hoy(s: Session) -> float:
    """El del analizador de catálogo (llamadas sin tarea) y el de Apify, en el día natural de Madrid."""
    return float(s.execute(text(
        "select gasto_del_analizador_hoy() + "
        "coalesce((select sum(coste_usd) from ejecuciones_ingesta where "
        "(creada_en at time zone 'Europe/Madrid')::date = (now() at time zone 'Europe/Madrid')::date), 0)"
    )).scalar_one())
