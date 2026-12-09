"""SQL de la entrevista (spec 016): respuestas y entrevistas de una usuaria (RLS)."""
from sqlalchemy import text
from sqlalchemy.orm import Session

_CAMPOS = ("id, origen, clave, entrevista_id, catalogo, pregunta, respuesta, prefiere_no, confirmada_en, "
           "creada_en, actualizada_en")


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
