"""SQL de la vigencia de las ofertas del catálogo (RF-14.19), en modo sistema."""
from sqlalchemy import text
from sqlalchemy.orm import Session

CADA_HORAS = 24
DIAS_CERRADA = 30
# Una oferta se puntúa mientras se haya visto hace menos de dos intervalos de su fuente (RF-14.20).
# Las fuentes que solo entregan lo nuevo (Apify) no vuelven a enseñar lo ya visto: valen 30 días (D-249).
HORAS_SIN_VERSE = 24 * DIAS_CERRADA
VIGENTE_HASTA = ("now() + make_interval(hours => case when f.via = 'apify' then " + str(HORAS_SIN_VERSE)
                 + " else 2 * coalesce(f.cada_horas, :c) end)")


def horas_de_vigencia(fuente: dict) -> int:
    """Cuánto vale una oferta recién entrada: dos intervalos de su fuente, o 30 días si solo da lo nuevo."""
    if fuente["via"] == "apify":
        return HORAS_SIN_VERSE
    return 2 * (fuente["cada_horas"] or CADA_HORAS)


def vistas(s: Session, fuente_id: int, ids: list[str]) -> None:
    """Las que la fuente sigue enseñando, sea o no completa la pasada (D-176): vigentes, sin ausencias y, si
    estaban cerradas, abiertas otra vez."""
    s.execute(text(
        "update ofertas o set ausencias = 0, cerrada_en = null, motivo_cierre = null, vista_ultima = now(), "
        f"vigente_hasta = {VIGENTE_HASTA} from fuentes f "
        "where f.id = :f and o.fuente_id = f.id and o.id_externo = any(:i) "
        "and coalesce(o.motivo_cierre, '') <> 'excluida'"), {"f": fuente_id, "i": ids, "c": CADA_HORAS})


def sin_cambios(s: Session, fuente_id: int) -> None:
    """Un 304: sigue lo de la última lectura, no lo que ya había salido antes de la lista."""
    s.execute(text(
        f"update ofertas o set vista_ultima = now(), vigente_hasta = {VIGENTE_HASTA} from fuentes f "
        "where f.id = :f and o.fuente_id = f.id and o.cerrada_en is null and o.vista_ultima = "
        "(select max(vista_ultima) from ofertas where fuente_id = :f)"), {"f": fuente_id, "c": CADA_HORAS})


# En las fuentes por tablones el id es «host/id»: la vigencia se aplica a los tablones leídos (D-175).
_DE_TABLONES = "split_part({}id_externo, '/', 1) = any(:h)"


def tablones_saltados(s: Session, fuente_id: int, hosts: list[str]) -> int:
    return s.execute(text("update ofertas set cerrada_en = now(), motivo_cierre = 'tablón vetado' "
                          f"where fuente_id = :f and cerrada_en is null and {_DE_TABLONES.format('')}"),
                     {"f": fuente_id, "h": hosts}).rowcount


def con_410(s: Session, fuente_id: int, ids: list[str]) -> int:
    return s.execute(text("update ofertas set cerrada_en = now(), motivo_cierre = 'responde 410' "
                          "where fuente_id = :f and cerrada_en is null and id_externo = any(:i)"),
                     {"f": fuente_id, "i": ids}).rowcount


def pasada_completa(s: Session, fuente_id: int, ids: list[str],
                    tablones: list[str] | None = None) -> int:
    """Suma una ausencia a lo que falta en una pasada completa (o en los tablones leídos) y cierra lo que
    lleva dos seguidas. Devuelve cuántas se cierran."""
    p = {"f": fuente_id, "i": ids, "h": tablones or []}
    solo = "" if tablones is None else " and " + _DE_TABLONES.format("")
    s.execute(text("update ofertas set ausencias = ausencias + 1 where fuente_id = :f and cerrada_en is null "
                   "and not (id_externo = any(:i))" + solo), p)
    return s.execute(text("update ofertas set cerrada_en = now(), motivo_cierre = 'ausente' "
                          "where fuente_id = :f and cerrada_en is null "
                          "and ausencias >= 2" + solo), p).rowcount


def sin_verse(s: Session, fuente_id: int) -> int:
    """Sin pasada completa (solo entregan lo nuevo): se cierra lo que lleva 30 días sin verse."""
    return s.execute(text("update ofertas set cerrada_en = now(), motivo_cierre = 'sin verse en 30 días' "
                          "where fuente_id = :f and cerrada_en is null and usuaria_id is null "
                          "and vista_ultima < now() - make_interval(days => :d)"),
                     {"f": fuente_id, "d": DIAS_CERRADA}).rowcount


def cerrar_caducadas(s: Session) -> int:
    """Cierra las que pasaron su fecha de cierre (se conserva su historia)."""
    return s.execute(text(
        "update ofertas set cerrada_en = now(), motivo_cierre = 'fecha de cierre' "
        "where usuaria_id is null and cerrada_en is null and caduca_en < now()")).rowcount


def cerrar(s: Session, oferta_id: int, motivo: str) -> None:
    s.execute(text("update ofertas set cerrada_en = now(), motivo_cierre = :m "
                   "where id = :i and usuaria_id is null and cerrada_en is null"),
              {"i": oferta_id, "m": motivo})


def _borrar(s: Session, condicion: str, p: dict | None = None) -> int:
    # La sesión de sistema no ve `candidaturas` (RLS): se pregunta por una función que solo devuelve si hay.
    ids = (f"(select id from ofertas o where (usuaria_id is null or alerta_portal is not null) "
           f"and ({condicion}) "
           "and not oferta_con_candidatura(o.id))")
    s.execute(text(f"delete from matches where oferta_id in {ids}"), p or {})
    s.execute(text(f"delete from origen where entidad = 'oferta' and usuaria_id is null "
                   f"and entidad_id in {ids}"), p or {})
    return s.execute(text(f"delete from ofertas where id in {ids}"), p or {}).rowcount


def cerrar_alertas(s: Session) -> int:
    """Las de alertas que llevan 30 días sin volver a llegar (spec 011, RF-11.36e; D-249)."""
    return s.execute(text(
        "update ofertas set cerrada_en = now(), motivo_cierre = 'sin volver a llegar' "
        "where alerta_portal is not null and cerrada_en is null and vigente_hasta < now()")).rowcount


def borrar_cerradas(s: Session) -> int:
    """A los 30 días de cerrada, si no tiene candidatura, se borra."""
    return _borrar(s, "cerrada_en < now() - make_interval(days => :d)", {"d": DIAS_CERRADA})


def _patron(dominio: str) -> str:
    return r"^https?://([^/?#]*\.)?" + dominio.replace(".", r"\.") + r"([:/?#]|$)"


def excluir(s: Session, dominio: str) -> int:
    """Borra las ofertas de un dominio que pide no ser leído (RF-14.22). Las que tienen una candidatura se
    quedan cerradas: son trabajo de una usuaria."""
    patron = _patron(dominio)
    s.execute(text(
        "update ofertas o set cerrada_en = coalesce(cerrada_en, now()), motivo_cierre = 'excluida' "
        "where usuaria_id is null and (url ~* :p or url_candidatura ~* :p or exists("
        "select 1 from fuentes f where f.id = o.fuente_id and f.web ~* :p))"), {"p": patron})
    return _borrar(s, "motivo_cierre = 'excluida'")


def retirar_fuente(s: Session, fuente_id: int) -> int:
    """La fuente pasa a «a permiso»: sus ofertas salen como las de un dominio excluido (RF-14.16c)."""
    s.execute(text("update ofertas set cerrada_en = coalesce(cerrada_en, now()), motivo_cierre = 'excluida' "
                   "where fuente_id = :f and usuaria_id is null"), {"f": fuente_id})
    s.execute(text("update fuentes set estado_incremental = cast('{}' as jsonb) where id = :f"),
              {"f": fuente_id})
    return _borrar(s, "motivo_cierre = 'excluida'")


def reabrir_fuente(s: Session, fuente_ids: list[int]) -> None:
    """Con el «sí», lo que se quedó cerrado por tener candidatura puede reabrirse en la próxima pasada."""
    s.execute(text("update ofertas set motivo_cierre = 'reincluida' "
                   "where fuente_id = any(:f) and motivo_cierre = 'excluida'"), {"f": fuente_ids})


def incluir(s: Session, dominio: str) -> None:
    """Deshace `excluir` (D-193): lo que quedó cerrado puede reabrirse y sus fuentes se leen enteras."""
    p = {"p": _patron(dominio)}
    s.execute(text("update ofertas set motivo_cierre = 'reincluida' where motivo_cierre = 'excluida' "
                   "and (url ~* :p or url_candidatura ~* :p)"), p)
    s.execute(text("update fuentes set estado_incremental = cast('{}' as jsonb) where web ~* :p"), p)
