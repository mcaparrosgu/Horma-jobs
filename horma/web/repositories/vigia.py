"""Consultas del vigía (RF-14.28): lo que ya está en la base y los informes diarios."""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

# Campos que la fuente debe traer; `texto_crudo` es la descripción.
CAMPOS = ("titulo", "empresa", "ubicacion", "url", "publicada_en", "texto_crudo")
MIN_OFERTAS = 20  # con menos no se juzga un porcentaje
DIAS = 7


def fuentes_vigiladas(s: Session) -> list[dict]:
    """Activas, o en aviso o pausa: las que hay que mirar hoy."""
    return [dict(f) for f in s.execute(text(
        "select id, nombre, web, url, via, parametros, estado, motivo_estado, activa, licencia_abierta "
        "from fuentes where activa or estado in ('aviso', 'pausada') order by nombre")).mappings()]


def condiciones_url(s: Session, dominio: str) -> str | None:
    return s.execute(text("select condiciones_url from calificaciones_fuente where dominio=:d "
                          "and estado='hecha' and condiciones_url is not null order by id desc limit 1"),
                     {"d": dominio}).scalar_one_or_none()


def con_403(s: Session, dias: int = 3) -> dict[int, str]:
    """Fuentes cuya última ejecución falló con un 403 en los últimos días."""
    return {f: m for f, m in s.execute(text(
        "select distinct on (fuente_id) fuente_id, motivo_error from ejecuciones_ingesta "
        "where terminada_en > now() - make_interval(days => :d) order by fuente_id, id desc"),
        {"d": dias}).all() if m and "403" in m}


def porcentajes(s: Session, fuente_id: int) -> dict[str, int] | None:
    """% de ofertas vistas en los últimos días que traen cada campo; None si son pocas."""
    cuentas = ", ".join(f"count({c}) filter (where {c} is not null and {c}::text <> '')" for c in CAMPOS)
    n, *llenas = s.execute(text(
        f"select count(*), {cuentas} from ofertas where fuente_id=:f and cerrada_en is null "
        "and vista_ultima > now() - make_interval(days => :d)"), {"f": fuente_id, "d": DIAS}).one()
    if n < MIN_OFERTAS:
        return None
    return {c: round(100 * v / n) for c, v in zip(CAMPOS, llenas, strict=True)}


def horas_sin_pasada(s: Session) -> float | None:
    """Horas desde la última pasada completa de cualquier fuente; None si no ha habido ninguna."""
    h = s.execute(text("select extract(epoch from now() - max(terminada_en)) / 3600 from ejecuciones_ingesta "
                       "where estado='hecha' and completa")).scalar_one()
    return None if h is None else float(h)


# Un corte de la propia fuente (D-280): 429 con Retry-After, servidor caído o veto de `robots.txt`.
# Un cuelgue o un fallo nuestro («Se cortó sin terminar») nunca cuenta.
CORTE_DE_LA_FUENTE = r"429|Retry-After|robots|50[0-9]|caíd|caid|unavailable"


def horas_sin_pasada_por_fuente(s: Session) -> list[dict]:
    """Por fuente activa con alguna pasada completa: horas desde la última, cada_horas y si su última
    ejecución terminó con un corte de la propia fuente."""
    return [dict(f) for f in s.execute(text(
        "select f.nombre as fuente, f.cada_horas, "
        "extract(epoch from now() - max(e.terminada_en) "
        "filter (where e.estado='hecha' and e.completa)) / 3600 "
        "as horas, "
        "coalesce((select u.motivo_error ~* :corte from ejecuciones_ingesta u where u.fuente_id = f.id "
        "and u.estado in ('hecha', 'error') order by u.id desc limit 1), false) as corte "
        "from fuentes f join ejecuciones_ingesta e on e.fuente_id = f.id where f.activa "
        "group by f.id having bool_or(e.estado='hecha' and e.completa) order by f.id"),
        {"corte": CORTE_DE_LA_FUENTE}).mappings().all()]


def dominios_conocidos(s: Session) -> set[str]:
    """Dominios que ya tienen alguna calificación (hecha, pendiente o en error)."""
    return {d for (d,) in s.execute(text("select distinct dominio from calificaciones_fuente"))}


def gasto_calificaciones_del_dia(s: Session, dia) -> float:
    """Lo gastado el día `dia` en calificar fuentes (T46): las tareas `calificar_fuente` creadas ese día."""
    return float(s.execute(text(
        "select coalesce(sum(coste_acumulado), 0) from tareas where tipo = 'calificar_fuente' "
        "and (creada_en at time zone 'Europe/Madrid')::date = :d"), {"d": dia}).scalar_one())


def informe_de(s: Session, fecha) -> dict | None:
    return s.execute(text("select contenido from informes_vigia where fecha=:f order by id desc limit 1"),
                     {"f": fecha}).scalar_one_or_none()


def ultimo_informe(s: Session) -> dict | None:
    """El informe más reciente, para el panel de ingesta (RF-14.30)."""
    f = s.execute(text("select fecha, contenido from informes_vigia order by fecha desc, id desc limit 1")
                  ).first()
    return None if f is None else {"fecha": f[0].isoformat(), "contenido": f[1]}


def ultimo_antes_de(s: Session, fecha) -> dict | None:
    return s.execute(text("select contenido from informes_vigia where fecha<:f order by fecha desc, id desc "
                          "limit 1"), {"f": fecha}).scalar_one_or_none()


def guardar_informe(s: Session, fecha, contenido: dict) -> int:
    c = json.dumps(contenido, ensure_ascii=False)
    return s.execute(text("insert into informes_vigia (fecha, contenido) values (:f, cast(:c as jsonb)) "
                          "returning id"), {"f": fecha, "c": c}).scalar_one()
