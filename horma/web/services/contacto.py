"""Contacto de la usuaria (RF-13.24). Solo lo leen su pantalla y la composición del PDF (RF-13.25):
ningún agente lo recibe."""
from sqlalchemy import Engine

from horma.schemas.contacto import Contacto
from horma.web import entidades
from horma.web.db import sesion_de
from horma.web.repositories import contacto as repo


def ver(engine: Engine, usuaria_id: int) -> Contacto:
    with sesion_de(engine, usuaria_id) as s:
        return repo.ver(s)


def guardar(engine: Engine, usuaria_id: int, c: Contacto) -> Contacto:
    with sesion_de(engine, usuaria_id) as s:
        repo.guardar(s, usuaria_id, c)
    return c


def prellenar_correo(engine: Engine, usuaria_id: int, correo: str | None) -> None:
    """Al entrar con Google: el correo de su cuenta, solo si aún no ha escrito otro."""
    if not correo:
        return
    with sesion_de(engine, usuaria_id) as s:
        actual = repo.ver(s)
        if actual.correo is None:
            try:
                nuevo = Contacto.model_validate({**actual.model_dump(), "correo": correo})
                repo.guardar(s, usuaria_id, nuevo)
            except ValueError:  # un correo que no pasa el esquema no se prellena
                return


def prellenar_nombre(engine: Engine, usuaria_id: int, nombre: str | None) -> None:
    """Al entrar con Google: el nombre de su cuenta, solo si aún no ha escrito otro (RF-15.2)."""
    nombre = " ".join((nombre or "").split())
    if not nombre:
        return
    with sesion_de(engine, usuaria_id) as s:
        actual = repo.ver(s)
        if actual.nombre is None:
            try:
                nuevo = Contacto.model_validate({**actual.model_dump(), "nombre": nombre})
                repo.guardar(s, usuaria_id, nuevo)
            except ValueError:
                return


def para_el_modelo(s) -> dict:
    """Lo que la puerta única tapa en cada llamada de esta usuaria (RF-15.4): su nombre. Correo, teléfono y
    enlaces se tapan por su forma."""
    return {"nombre": repo.ver(s).nombre, "entidades": list(entidades.nombres(s).values())}


def para_pdf(s) -> tuple[Contacto, str | None]:
    """Contacto y nombre de la usuaria para componer sus PDF (RF-13.25). Solo los usa el código que
    compone el PDF: ningún agente los recibe."""
    contacto = repo.ver(s)
    return contacto, contacto.nombre
