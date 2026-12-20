"""SQL de la entrevista (spec 016): respuestas y entrevistas de una usuaria (RLS)."""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

_CAMPOS = ("id, origen, clave, entrevista_id, catalogo, pregunta, respuesta, prefiere_no, confirmada_en, "
           "creada_en, actualizada_en")


def respuestas_nuevas(s: Session) -> bool:
    """¿Hay respuestas con texto escritas o corregidas después del último análisis de estilo (o sin él)?"""
    return bool(s.execute(text(
        "select exists (select 1 from respuestas where not prefiere_no and respuesta <> '' "
        "and actualizada_en > coalesce((select analizada_en from estilo), '-infinity'::timestamptz))"
    )).scalar_one())


def respuestas(s: Session) -> list[dict]:
    return [dict(f._mapping) for f in s.execute(text(f"select {_CAMPOS} from respuestas order by id"))]


def para_fuentes(s: Session) -> list[dict]:
    """Lo que entra como fuente de CV y carta: las respuestas con texto; sin las de «Prefiero no contarlo»."""
    return [dict(f._mapping) for f in s.execute(text(
        "select catalogo, pregunta, respuesta from respuestas where not prefiere_no and respuesta <> '' "
        "order by id"))]


def guardar_respuesta(s: Session, usuaria_id: int, *, origen: str, clave: str | None, catalogo: int | None,
                      pregunta: str, normalizada: str, respuesta: str, prefiere_no: bool) -> dict:
    """Una por clave y usuaria: volver a responder la misma pregunta actualiza la fila."""
    datos = {"u": usuaria_id, "o": origen, "c": clave, "k": catalogo, "p": pregunta, "n": normalizada,
             "r": respuesta, "x": prefiere_no}
    insertar = ("insert into respuestas (usuaria_id, origen, clave, catalogo, pregunta, "
                "pregunta_normalizada, respuesta, prefiere_no, confirmada_en) "
                "values (:u, :o, :c, :k, :p, :n, :r, :x, now())")
    if clave is not None:
        insertar += (" on conflict (usuaria_id, clave) where clave is not null do update set respuesta = :r, "
                     "prefiere_no = :x, pregunta = :p, pregunta_normalizada = :n, confirmada_en = now(), "
                     "actualizada_en = now()")
    return dict(s.execute(text(f"{insertar} returning {_CAMPOS}"), datos).one()._mapping)


def editar_respuesta(s: Session, respuesta_id: int, respuesta: str) -> dict | None:
    fila = s.execute(text(
        "update respuestas set respuesta = :r, prefiere_no = false, confirmada_en = now(), "
        f"actualizada_en = now() where id = :i returning {_CAMPOS}"),
        {"r": respuesta, "i": respuesta_id}).first()
    return dict(fila._mapping) if fila else None


def borrar_respuesta(s: Session, respuesta_id: int) -> bool:
    return s.execute(text("delete from respuestas where id = :i"), {"i": respuesta_id}).rowcount > 0


def ultima_entrevista(s: Session) -> dict | None:
    fila = s.execute(text("select id, tipo, catalogo_version, preguntas, creada_en, terminada_en "
                          "from entrevistas order by id desc limit 1")).first()
    return dict(fila._mapping) if fila else None


def respondidas(s: Session) -> list[int]:
    """Números del catálogo ya respondidos o declinados (RF-16.9)."""
    return [r[0] for r in s.execute(text(
        "select distinct catalogo from respuestas where catalogo is not null "
        "and (prefiere_no or respuesta <> '')"))]


def claves_respondidas(s: Session) -> set[str]:
    """Claves de las preguntas con respuesta o con «Prefiero no contarlo»."""
    return {r[0] for r in s.execute(text(
        "select clave from respuestas where clave is not null and (prefiere_no or respuesta <> '')"))}


def dificiles(s: Session) -> bool:
    """«Incluir preguntas difíciles» (RF-16.7b); apagado de fábrica."""
    return bool(s.execute(text("select entrevista_dificiles from ajustes_perfil")).scalar())


def crear_entrevista(s: Session, usuaria_id: int, tipo: str, catalogo_version: int, preguntas: dict) -> int:
    return s.execute(text(
        "insert into entrevistas (usuaria_id, tipo, catalogo_version, preguntas) "
        "values (:u, :t, :v, cast(:p as jsonb)) returning id"),
        {"u": usuaria_id, "t": tipo, "v": catalogo_version,
         "p": json.dumps(preguntas, ensure_ascii=False)}).scalar_one()


def terminar_entrevista(s: Session, entrevista_id: int) -> bool:
    """Marca la entrevista como terminada; False si ya lo estaba."""
    return s.execute(text("update entrevistas set terminada_en = now() "
                          "where id = :i and terminada_en is null"), {"i": entrevista_id}).rowcount > 0


def fijar_dificiles(s: Session, usuaria_id: int, valor: bool) -> None:
    s.execute(text(
        "insert into ajustes_perfil (usuaria_id, entrevista_dificiles) values (:u, :v) "
        "on conflict (usuaria_id) do update set entrevista_dificiles = excluded.entrevista_dificiles"),
        {"u": usuaria_id, "v": valor})


def para_sugerencia(s: Session) -> list[dict]:
    """Respuestas guardadas, de la más antigua a la más reciente; el filtro de qué se ve lo pone el código
    (`tools.sugerencia_respuesta.para_el_agente`)."""
    return [dict(f._mapping) for f in s.execute(text(
        "select pregunta, respuesta, prefiere_no, origen from respuestas order by id"))]
