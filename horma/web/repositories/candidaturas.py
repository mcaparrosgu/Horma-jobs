"""SQL de las candidaturas (fase 3). Todo es de una usuaria: la sesión (RLS «propia») ya filtra."""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

_j = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731


def fila(s: Session, candidatura_id: int) -> dict | None:
    f = s.execute(text("select * from candidaturas where id = :i"),
                  {"i": candidatura_id}).mappings().first()
    return dict(f) if f else None


def oferta_procesada(s: Session, oferta_id: int) -> bool:
    return s.execute(text("select 1 from ofertas where id = :i and estado = 'procesada'"),
                     {"i": oferta_id}).first() is not None


def hay_viva(s: Session, oferta_id: int) -> bool:
    """¿Hay ya una candidatura no cerrada para esta oferta? (RF-3.7b)"""
    return s.execute(text("select 1 from candidaturas where oferta_id = :i and estado <> 'cerrada'"),
                     {"i": oferta_id}).first() is not None


def cerrada_previa(s: Session, oferta_id: int) -> dict | None:
    """La última candidatura cerrada de esta oferta, si la hay (para avisar antes de repetirla)."""
    f = s.execute(text("select id, motivo_cierre, actualizado_en from candidaturas "
                       "where oferta_id = :i and estado = 'cerrada' order by id desc limit 1"),
                  {"i": oferta_id}).mappings().first()
    return dict(f) if f else None


def crear(s: Session, usuaria_id: int, oferta_id: int, informacion: str | None = None,
          sin_carta: bool = False) -> int:
    """`informacion`: lo que ella añadió al corregir la explicación de esa oferta (RF-10.15b). Queda fija."""
    return s.execute(text("insert into candidaturas (usuaria_id, oferta_id, informacion, sin_carta) "
                          "values (:u, :o, :i, :c) returning id"),
                     {"u": usuaria_id, "o": oferta_id, "i": informacion, "c": sin_carta}).scalar_one()


def tablero(s: Session) -> list[dict]:
    """Una tarjeta por candidatura, de la última tocada a la primera."""
    return [dict(f) for f in s.execute(text(
        "select c.id, c.oferta_id, c.estado, c.preparacion, c.espera, c.motivo_cierre, c.actualizado_en, "
        "o.titulo, o.empresa from candidaturas c left join ofertas o on o.id = c.oferta_id "
        "order by c.actualizado_en desc, c.id desc")).mappings()]


def te_toca(s: Session) -> int:
    """Cuántas esperan algo suyo (RF-21.15 y 21.41): por revisar, lista para enviar, sin preparar, con un
    envío parado o con una empresa que pide información (RF-11.19b; la misma regla que `pideInformacion`)."""
    return s.execute(text(
        "select count(*) from candidaturas c where (c.estado = 'borrador' and c.preparacion in "
        "('lista', 'pendiente_de_ti', 'error')) or c.estado = 'aprobada' or exists (select 1 from envios e "
        "where e.candidatura_id = c.id and e.estado = 'pendiente_de_ti') or (c.estado = 'enviada' and "
        "exists (select 1 from envios e where e.candidatura_id = c.id and (select "
        "x.etiqueta = 'piden_informacion' and x.contestado_en is null from "
        "correos_entrantes x where x.envio_id = e.id and x.etiqueta <> 'otro' and x.deshecho_en is null "
        "order by x.recibido_en desc, x.id desc limit 1)))")).scalar_one()


def detalle(s: Session, candidatura_id: int) -> dict | None:
    """La fila con la oferta y el CV base elegido."""
    f = s.execute(text(
        "select c.*, o.titulo as oferta_titulo, o.empresa as oferta_empresa, b.nombre as cv_base_nombre, "
        "b.perfil_version < coalesce((select max(version) from perfiles where estado = 'hecha'), 0) "
        "as cv_base_desfasado, "
        "(c.estado = 'borrador' and c.perfil_version is not null and c.perfil_version < "
        "coalesce((select max(version) from perfiles where estado = 'hecha'), 0)) as desfasada "
        "from candidaturas c left join ofertas o on o.id = c.oferta_id "
        "left join cv_base b on b.id = c.cv_base_id where c.id = :i"),
        {"i": candidatura_id}).mappings().first()
    if not f:
        return None
    return {**f, "respuestas_nuevas": hay_respuestas_nuevas(s, candidatura_id)}


def hay_respuestas_nuevas(s: Session, candidatura_id: int) -> bool:
    """Un borrador preparado antes de una respuesta nueva o cambiada con texto (RF-16.26). Borrar una
    respuesta no cuenta, ni las de «Prefiero no contarlo»: no entran como fuente."""
    return s.execute(text(
        "select exists (select 1 from candidaturas c join respuestas r on r.actualizada_en > c.preparada_en "
        "where c.id = :i and c.estado = 'borrador' and c.preparada_en is not null "
        "and not r.prefiere_no and r.respuesta <> '')"), {"i": candidatura_id}).scalar_one()


def eventos(s: Session, candidatura_id: int) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        "select id, de, a, motivo, canal, origen, tipo, creado_en "
        "from candidatura_eventos where candidatura_id = :i order by id"),
        {"i": candidatura_id}).mappings()]


def registrar_evento(s: Session, usuaria_id: int, candidatura_id: int, *, tipo: str = "transicion",
                     de: str | None = None, a: str | None = None, motivo: str | None = None,
                     canal: str | None = None, origen: str = "usuaria") -> None:
    s.execute(text(
        "insert into candidatura_eventos (usuaria_id, candidatura_id, de, a, motivo, canal, tipo, origen) "
        "values (:u, :c, :de, :a, :m, :ca, :t, :o)"),
        {"u": usuaria_id, "c": candidatura_id, "de": de, "a": a, "m": motivo, "ca": canal, "t": tipo,
         "o": origen})


def contenido_cv_base(s: Session, cv_base_id: int | None) -> str:
    if cv_base_id is None:
        return ""
    return s.execute(text("select contenido from cv_base where id = :i"), {"i": cv_base_id}).scalar() or ""


def guardar_edicion(s: Session, candidatura_id: int, cv: str, carta: str, avisos: list[dict],
                    preparacion: str) -> None:
    s.execute(text("update candidaturas set cv_contenido = :cv, carta_contenido = :ca, "
                   "avisos = cast(:a as jsonb), preparacion = :p, "
                   "editada = editada or cv_contenido is distinct from :cv "
                   "or carta_contenido is distinct from :ca, actualizado_en = now() where id = :i"),
              {"i": candidatura_id, "cv": cv, "ca": carta, "a": _j(avisos), "p": preparacion})


def guardar_relectura(s: Session, candidatura_id: int, r: dict) -> None:
    """Solo si el texto sigue siendo el que se leyó; si lo cambió mientras tanto, queda «Leído antes»."""
    s.execute(text("update candidaturas set lectura_ia = cast(:li as jsonb), "
                   "preguntas_persona = cast(:pp as jsonb), editada = false, actualizado_en = now() "
                   "where id = :i and cv_contenido = :cv and carta_contenido is not distinct from :ca"),
              {"i": candidatura_id, "li": _j(r["lectura_ia"]), "pp": _j(r["preguntas_persona"]),
               "cv": r["cv_contenido"], "ca": r["carta_contenido"]})


def aprobar(s: Session, candidatura_id: int) -> None:
    s.execute(text("update candidaturas set estado = 'aprobada', actualizado_en = now() where id = :i"),
              {"i": candidatura_id})


def fue_aprobada(s: Session, candidatura_id: int) -> bool:
    """¿Pasó alguna vez por «aprobada»? Una cerrada sin aprobar no da PDF (RF-3.8c)."""
    return s.execute(text("select 1 from candidatura_eventos where candidatura_id = :i "
                          "and tipo = 'transicion' and a = 'aprobada'"),
                     {"i": candidatura_id}).first() is not None


def guardar_pdfs(s: Session, candidatura_id: int, cv_pdf: bytes, carta_pdf: bytes) -> None:
    """Los PDF con el texto aprobado y cuándo se entregaron: desde aquí las descargas no cambian (RF-4.3b)."""
    s.execute(text("update candidaturas set cv_pdf = :cv, carta_pdf = :ca, entregada_en = now() "
                   "where id = :i"), {"i": candidatura_id, "cv": cv_pdf, "ca": carta_pdf})


def pdf_guardado(s: Session, candidatura_id: int, cual: str) -> bytes | None:
    col = "cv_pdf" if cual == "cv" else "carta_pdf"
    v = s.execute(text(f"select {col} from candidaturas where id = :i"), {"i": candidatura_id}).scalar()
    return bytes(v) if v is not None else None


def reiniciar_preparacion(s: Session, candidatura_id: int) -> None:
    s.execute(text("update candidaturas set preparacion = 'en_curso', motivo_error = null, "
                   "actualizado_en = now() where id = :i"), {"i": candidatura_id})


def esperar(s: Session, candidatura_id: int, espera: str, periodo_desde) -> None:
    """`espera_desde` guarda el inicio del periodo en que se pidió (RF-17.20)."""
    s.execute(text("update candidaturas set preparacion = 'en_espera', espera = :e, espera_desde = :d, "
                   "actualizado_en = now() where id = :i"),
              {"i": candidatura_id, "e": espera, "d": periodo_desde})


def guardada(s: Session, candidatura_id: int) -> None:
    """Una de «mañana» que ya no se prepara sola. No toca `actualizado_en`."""
    s.execute(text("update candidaturas set espera = 'guardada' where id = :i"), {"i": candidatura_id})


def en_espera_para_preparar(s: Session, candidatura_id: int) -> dict | None:
    """Bloquea la fila: dos peticiones a la vez no la encolan dos veces."""
    sql = "select * from candidaturas where id = :i and preparacion = 'en_espera' for update"
    f = s.execute(text(sql), {"i": candidatura_id}).mappings().first()
    return dict(f) if f else None


def guardadas(s: Session) -> list[int]:
    return [f[0] for f in s.execute(text(
        "select id from candidaturas where preparacion = 'en_espera' and espera = 'guardada' "
        "order by actualizado_en, id"))]


def oferta_de(s: Session, candidatura_id: int) -> int:
    return s.execute(text("select oferta_id from candidaturas where id = :i"),
                     {"i": candidatura_id}).scalar_one()


def sacar_de_espera(s: Session, candidatura_id: int, preparacion: str,
                    motivo_error: str | None = None) -> None:
    s.execute(text("update candidaturas set preparacion = :p, espera = null, espera_desde = null, "
                   "motivo_error = :m, actualizado_en = now() where id = :i"),
              {"i": candidatura_id, "p": preparacion, "m": motivo_error})


def en_espera_de_manana(s: Session) -> list[tuple[int, int]]:
    """(usuaria, candidatura), por orden de llegada. Solo en modo sistema."""
    return [(f[0], f[1]) for f in s.execute(text(
        "select usuaria_id, candidatura_id from candidaturas_en_espera()"))]


def marcar_enviada(s: Session, candidatura_id: int, fecha, canal: str | None, canal_otro: str | None) -> None:
    s.execute(text("update candidaturas set estado = 'enviada', enviada_en = :f, canal = :c, "
                   "canal_otro = :o, actualizado_en = now() where id = :i"),
              {"i": candidatura_id, "f": fecha, "c": canal, "o": canal_otro})


def cambiar_estado(s: Session, candidatura_id: int, estado: str, motivo_cierre: str | None = None) -> None:
    s.execute(text("update candidaturas set estado = :e, motivo_cierre = :m, actualizado_en = now() "
                   "where id = :i"), {"i": candidatura_id, "e": estado, "m": motivo_cierre})


def guardar_preparacion(s: Session, candidatura_id: int, perfil_version: int, r: dict) -> None:
    """Deja en la fila lo que produjo el flujo; `estado` (borrador…) no se toca nunca."""
    s.execute(text(
        "update candidaturas set cv_base_id = null, cv_base_motivo = null, perfil_version = :pv, "
        "cv_contenido = :cv, cv_traza = cast(:cvt as jsonb), carta_contenido = :ca, "
        "carta_traza = cast(:cat as jsonb), huecos = cast(:h as jsonb), avisos = cast(:a as jsonb), "
        "cobertura_ats = :ats, redacciones_cv = :rcv, redacciones_carta = :rca, "
        "problemas_juez = cast(:pj as jsonb), lectura_ia = cast(:li as jsonb), "
        "preguntas_persona = cast(:pp as jsonb), editada = false, "
        "instrucciones_embebidas = cast(:ie as jsonb), preparacion = :p, motivo_error = null, "
        "preparada_en = now(), actualizado_en = now() where id = :i"),
        {"i": candidatura_id, "pv": perfil_version,
         "cv": r["cv_contenido"], "cvt": _j(r["cv_traza"]), "ca": r["carta_contenido"],
         "cat": _j(r["carta_traza"]), "h": _j(r["huecos"]), "a": _j(r["avisos"]),
         "ats": r["cobertura_ats"],
         "rcv": r["redacciones_cv"], "rca": r["redacciones_carta"], "pj": _j(r["problemas_juez"]),
         "li": _j(r.get("lectura_ia") or []), "pp": _j(r.get("preguntas_persona") or []),
         "ie": _j(r["instrucciones_embebidas"]), "p": r["preparacion"]})


def marcar_error(s: Session, candidatura_id: int, motivo: str) -> None:
    s.execute(text("update candidaturas set preparacion = 'error', motivo_error = :m, "
                   "actualizado_en = now() where id = :i"), {"i": candidatura_id, "m": motivo[:500]})
