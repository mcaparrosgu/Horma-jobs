"""SQL del correo con tus ofertas nuevas (spec 015). Salvo `activas`, la sesión (RLS) limita a su dueña."""
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


def activas(s: Session) -> list[int]:
    """Quién lo tiene encendido (sesión del sistema)."""
    return list(s.execute(text("select * from usuarias_con_correo_ofertas()")).scalars())


def ventana(s: Session) -> tuple[datetime | None, list[int], datetime | None]:
    """(desde cuándo cuentan las nuevas, las ya enviadas, cuándo rebotó)."""
    f = s.execute(text("select correo_ofertas_ultimo, correo_ofertas_enviadas, correo_ofertas_rebotado_en "
                       "from ajustes_perfil")).first()
    return (f[0], list(f[1]), f[2]) if f else (None, [], None)


def empezar(s: Session) -> None:
    """Al encenderlo cuentan las que lleguen desde ahora; el aviso del rebote se quita."""
    s.execute(text("update ajustes_perfil set correo_ofertas_ultimo = now(), "
                   "correo_ofertas_rebotado_en = null"))


def reservar(s: Session, antes: datetime | None, ahora: datetime, enviadas: list[int]) -> bool:
    """Se queda el envío antes de mandarlo: lanzado dos veces, solo una lo consigue (RF-15.34)."""
    return s.execute(text(
        "update ajustes_perfil set correo_ofertas_ultimo = :ahora, correo_ofertas_enviadas = :e "
        "where correo_ofertas <> 'nunca' and correo_ofertas_ultimo is not distinct from "
        "cast(:antes as timestamptz)"), {"ahora": ahora, "e": enviadas, "antes": antes}).rowcount == 1


def soltar(s: Session, ahora: datetime, antes: datetime | None, enviadas: list[int]) -> None:
    """No salió: la ventana vuelve a donde estaba y se reintenta."""
    s.execute(text("update ajustes_perfil set correo_ofertas_ultimo = :antes, correo_ofertas_enviadas = :e "
                   "where correo_ofertas_ultimo = :ahora"), {"ahora": ahora, "antes": antes, "e": enviadas})


def nuevas_entre(s: Session, ids: list[int], desde: datetime) -> list[int]:
    """De `ids`, las que han llegado después de `desde`, en el mismo orden."""
    llegadas = set(s.execute(text("select id from ofertas where id = any(:i) "
                                  "and coalesce(procesada_en, creada_en) > :d"),
                             {"i": ids, "d": desde}).scalars())
    return [i for i in ids if i in llegadas]


def rebotado(s: Session) -> None:
    s.execute(text("update ajustes_perfil set correo_ofertas_rebotado_en = now()"))
