"""SQL del contacto (RF-13.24). La sesión (RLS) ya limita todo a su dueña."""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.schemas.contacto import Contacto


def ver(s: Session) -> Contacto:
    datos = s.execute(text("select contacto from usuarias")).scalar_one_or_none()
    return Contacto.model_validate(datos or {})


def guardar(s: Session, usuaria_id: int, c: Contacto) -> None:
    # Se suma a lo que hay: junto al contacto van los nombres con permiso (`web/entidades.py`).
    s.execute(text("update usuarias set contacto = coalesce(contacto, '{}'::jsonb) || cast(:c as jsonb) "
                   "where id = :u"),
              {"c": json.dumps(c.model_dump(mode="json"), ensure_ascii=False), "u": usuaria_id})
