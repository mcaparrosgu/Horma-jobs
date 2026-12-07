"""SQL de las «Ideas para medirlo» guardadas (RF-13.4b): una fila por usuaria y huella."""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session


def guardadas(s: Session, huella: str) -> list[str] | None:
    fila = s.execute(text("select preguntas from ideas_logros where huella = :h"), {"h": huella}).first()
    return list(fila[0]) if fila else None


def guardar(s: Session, usuaria_id: int, huella: str, preguntas: list[str]) -> None:
    s.execute(text(
        "insert into ideas_logros (usuaria_id, huella, preguntas) values (:u, :h, cast(:p as jsonb)) "
        "on conflict (usuaria_id, huella) do nothing"),
        {"u": usuaria_id, "h": huella, "p": json.dumps(preguntas, ensure_ascii=False)})
