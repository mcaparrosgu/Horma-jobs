"""La traza por candidatura (spec 017, bloque Y; RF-17.53 a 17.58): el texto que recibió el modelo y el que
devolvió, enlazado a su fila de `llm_llamadas`. Solo de las candidaturas de un administrador. Se lee con
la RLS de la dueña y, para los números de la llamada, con `traza_de_candidatura` (la app no lee
`llm_llamadas`)."""
from sqlalchemy import text
from sqlalchemy.orm import Session


def guardar(s: Session, usuaria_id: int, candidatura_id: int, entrada: str, salida: str | None) -> None:
    """Enlaza el texto con la última fila de `llm_llamadas` escrita en esta conexión: `RETURNING` pediría
    `SELECT` sobre esa tabla, que la app no tiene."""
    s.execute(text(
        "insert into trazas (usuaria_id, candidatura_id, llamada_id, entrada, salida) "
        "values (:u, :c, currval('llm_llamadas_id_seq'), :e, :s)"),
        {"u": usuaria_id, "c": candidatura_id, "e": entrada, "s": salida})


def candidaturas(s: Session) -> list[dict]:
    """Las candidaturas de la dueña que tienen traza, la más reciente primero, con su puesto y su empresa."""
    filas = s.execute(text(
        "select c.id, o.titulo, o.empresa, max(t.creada_en) as creada_en, count(*) as llamadas "
        "from trazas t join candidaturas c on c.id = t.candidatura_id "
        "left join ofertas o on o.id = c.oferta_id "
        "group by c.id, o.titulo, o.empresa order by max(t.creada_en) desc, c.id desc")).mappings().all()
    return [dict(f) for f in filas]


def una(s: Session, candidatura_id: int) -> list[dict]:
    """Una fila por llamada, en orden, con los números y los dos textos. Vacía si no es suya o no tiene."""
    filas = s.execute(text("select * from traza_de_candidatura(:c)"), {"c": candidatura_id}).mappings().all()
    return [dict(f) for f in filas]


def borrar_todas(s: Session) -> int:
    """Todas las de la dueña (la RLS acota): llevan texto de su CV (RF-17.58). Devuelve cuántas."""
    return s.execute(text("delete from trazas")).rowcount
