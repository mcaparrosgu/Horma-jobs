import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.llm.metricas import Llamada


def encolar(s: Session, usuaria_id: int, tipo: str, entidad_id: int, tope_coste: float,
            tope_reintentos: int, sola: bool = False, limite: int | None = None) -> int:
    """La carga son ids, nunca texto. `sola`: lo que Horma hace sin que ella lo pida (RF-17.12). `limite`:
    cuántas ofertas puntúa como mucho (las 10 en vivo al abrir Ofertas, RF-17.39b)."""
    return s.execute(text(
        "insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, tope_reintentos, sola, limite) "
        "values (:u, :t, :e, :c, :r, :s, :l) returning id"),
        {"u": usuaria_id, "t": tipo, "e": entidad_id, "c": tope_coste, "r": tope_reintentos, "s": sola,
         "l": limite}
    ).scalar_one()


def sin_terminar(s: Session, tipo: str, entidad_id: int) -> bool:
    """¿Hay ya una tarea de este tipo y entidad pendiente o en curso? (evita encolar dos veces)"""
    return s.execute(text("select 1 from tareas where tipo = :t and entidad_id = :e "
                          "and estado in ('pendiente', 'en_curso')"),
                     {"t": tipo, "e": entidad_id}).first() is not None


def pendiente(s: Session, tipo: str, entidad_id: int) -> bool:
    """¿Hay una tarea de este tipo y entidad por empezar? Una en curso no cuenta: ya cargó sus datos."""
    return s.execute(text("select 1 from tareas where tipo = :t and entidad_id = :e "
                          "and estado = 'pendiente'"), {"t": tipo, "e": entidad_id}).first() is not None


def hubo(s: Session, tipo: str, entidad_id: int) -> bool:
    """¿Se ha encolado ya, haya acabado como haya acabado?"""
    return s.execute(text("select 1 from tareas where tipo = :t and entidad_id = :e"),
                     {"t": tipo, "e": entidad_id}).first() is not None


def registrar_llamadas(s: Session, tarea_id: int, llamadas: list[Llamada]) -> None:
    for ll in llamadas:
        s.execute(text(
            "insert into llm_llamadas (tarea_id, agente, modelo, tokens_entrada, tokens_salida, "
            "coste, latencia_ms, resultado, senales_entrada, tokens_pensamiento, ofertas) "
            "values (:t, :a, :m, :ti, :to, :c, :l, :r, :s, :p, :o)"),
            {"t": tarea_id, "a": ll.agente, "m": ll.modelo, "ti": ll.tokens_entrada,
             "to": ll.tokens_salida, "c": ll.coste, "l": ll.latencia_ms, "r": ll.resultado,
             "s": list(ll.senales_entrada), "p": ll.tokens_pensamiento, "o": ll.ofertas})


def marcar_primeras_notas(s: Session, tarea_id: int) -> None:
    """Cuándo se vieron las primeras notas de la tarea (RF-17.48): las de la primera tanda; las siguientes no
    lo cambian."""
    s.execute(text("update tareas set primeras_notas_en = coalesce(primeras_notas_en, now()) where id = :i"),
              {"i": tarea_id})


def sumar_coste(s: Session, tarea_id: int, coste: float) -> None:
    """El gasto de una llamada, en cuanto termina (RF-18.7)."""
    if coste:
        s.execute(text("update tareas set coste_acumulado = coste_acumulado + :c where id = :i"),
                  {"i": tarea_id, "c": coste})


def actualizar(s: Session, tarea_id: int, estado: str, coste_extra: float = 0.0,
               motivo: str | None = None) -> None:
    s.execute(text("update tareas set estado=:e, coste_acumulado=coste_acumulado+:c, "
                   "motivo_error=:m, actualizada_en=now(), "
                   "progreso = case when :e = 'hecha' then 100 else progreso end where id=:i"),
              {"i": tarea_id, "e": estado, "c": coste_extra, "m": motivo})


# --- Fase 8: avance (RF-8.7) y gasto del día (RF-10.9) -------------------------------------------------


def gasto_hoy(s: Session, usuaria_id: int) -> float:
    """USD gastados hoy (el día se corta a medianoche de Madrid) en todo lo que se hace para la usuaria:
    sus tareas y el análisis de las ofertas que ella añadió (`procesar_oferta` es del sistema y la RLS lo
    esconde: lo suma la función `gasto_hoy_usuaria`, migración 0022)."""
    return float(s.execute(text("select gasto_hoy_usuaria(:u)"), {"u": usuaria_id}).scalar_one())


def ultima(s: Session, usuaria_id: int, tipo: str) -> dict | None:
    fila = s.execute(text("select id, estado, creada_en, extract(epoch from (now() - creada_en)) as hace_s "
                          "from tareas where usuaria_id = :u and tipo = :t "
                          "order by creada_en desc, id desc limit 1"),
                     {"u": usuaria_id, "t": tipo}).mappings().first()
    return dict(fila) if fila else None


def activas(s: Session, usuaria_id: int, tipos: list[str] | None = None) -> list[dict]:
    """Las tareas pendientes o en curso de la usuaria, con su avance."""
    filas = s.execute(text(
        "select id, tipo, entidad_id, estado, progreso, motivo_error as motivo from tareas "
        "where usuaria_id = :u and estado in ('pendiente', 'en_curso') "
        "and (cast(:t as text[]) is null or tipo = any(cast(:t as text[]))) order by id"),
        {"u": usuaria_id, "t": tipos}).mappings().all()
    return [dict(f) for f in filas]


def una(s: Session, tarea_id: int) -> dict | None:
    fila = s.execute(text("select id, tipo, entidad_id, estado, progreso, motivo_error as motivo "
                          "from tareas where id = :i"), {"i": tarea_id}).mappings().first()
    return dict(fila) if fila else None


def avanzar(s: Session, tarea_id: int, progreso: int) -> None:
    """El avance nunca baja (RF-8.7)."""
    s.execute(text("update tareas set progreso = greatest(progreso, :p), actualizada_en = now() "
                   "where id = :i"), {"i": tarea_id, "p": max(0, min(100, int(progreso)))})


# --- Lotes de puntuar (spec 017, T23) ------------------------------------------------------------------


def poner_en_lote(s: Session, tarea_id: int, lote: dict) -> None:
    """La tarea ha mandado su lote y espera: `lote` lleva solo ids y números (RT-06)."""
    s.execute(text("update tareas set estado = 'en_lote', lote = cast(:l as jsonb), actualizada_en = now() "
                   "where id = :i"), {"i": tarea_id, "l": json.dumps(lote)})


def lote_activo(s: Session) -> dict | None:
    """El lote de puntuar de la usuaria en curso (RLS) que aún espera o se está armando: `{"estado", "vivo"}`.
    `vivo`: ya se puntuaron en vivo las 10 de este lote al abrir Ofertas (RF-17.42)."""
    f = s.execute(text(
        "select estado, coalesce((lote ->> 'vivo')::boolean, false) as vivo from tareas "
        "where tipo = 'puntuar_lote' and estado in ('pendiente', 'en_curso', 'en_lote') "
        "order by id desc limit 1")).mappings().first()
    return dict(f) if f else None


def marcar_vivo(s: Session) -> None:
    """Anota en el lote que espera que ya se puntuaron en vivo las 10 de al abrir (una sola vez por lote)."""
    s.execute(text("update tareas set lote = coalesce(lote, '{}'::jsonb) || '{\"vivo\": true}'::jsonb "
                   "where tipo = 'puntuar_lote' and estado = 'en_lote'"))


def hay_nuevas_desde_la_ultima_sola(s: Session, usuaria_id: int) -> bool:
    """¿Hay alguna oferta del catálogo analizada después de la última tarea de lo que Horma hace sola, que no
    acabara en error? (RF-17.39)"""
    return s.execute(text(
        "select exists (select 1 from ofertas o where o.usuaria_id is null and o.analisis = 'hecho' "
        "and o.procesada_en > coalesce((select max(creada_en) from tareas where usuaria_id = :u "
        "and sola and estado <> 'error'), '-infinity'))"), {"u": usuaria_id}).scalar_one()


def ofertas_en_lote(s: Session) -> list[int]:
    """Las ofertas de los lotes de puntuar en marcha de la usuaria en curso (RLS): no se mandan otra vez
    (RF-17.42)."""
    return list(s.execute(text(
        "select distinct jsonb_array_elements_text(jsonb_array_elements(lote -> 'ofertas'))::int "
        "from tareas where estado = 'en_lote' and tipo = 'puntuar_lote'")).scalars())


def sin_nota_en_lote(s: Session) -> int:
    """Cuántas ofertas de los lotes de puntuar en marcha de la usuaria en curso (RLS) siguen sin
    compatibilidad para el perfil del lote: las 10 de en vivo al abrir Ofertas ya no cuentan (RF-17.43)."""
    return int(s.execute(text(
        "select count(distinct l.oferta) from (select t.lote ->> 'huella' as huella, "
        "jsonb_array_elements_text(jsonb_array_elements(t.lote -> 'ofertas'))::int as oferta "
        "from tareas t where t.estado = 'en_lote' and t.tipo = 'puntuar_lote') l "
        "where not exists (select 1 from matches m where m.oferta_id = l.oferta "
        "and m.huella_perfil = l.huella)"
    )).scalar_one())


def en_lote(s: Session) -> list[dict]:
    """Las tareas de puntuar con su lote en marcha, de todas las usuarias (solo en modo sistema), con las
    horas que lleva enviado."""
    return [dict(f) for f in s.execute(text(
        "select id, usuaria_id, lote, extract(epoch from now() - (lote ->> 'enviado')::timestamptz) / 3600 "
        "as horas from tareas where estado = 'en_lote' and tipo = 'puntuar_lote' order by id")).mappings()]


def cerrar_lote(s: Session, tarea_id: int, estado: str, motivo: str | None = None) -> None:
    """El lote de la tarea ya no espera: vuelto, caducado o cancelado. Deja de reservar lo estimado."""
    s.execute(text("update tareas set estado = :e, lote = null, motivo_error = :m, actualizada_en = now(), "
                   "progreso = case when :e = 'hecha' then 100 else progreso end "
                   "where id = :i and estado = 'en_lote'"), {"i": tarea_id, "e": estado, "m": motivo})
