"""Registro de tablas con dueña (spec 015, RF-15.12 y RF-15.15; RT-22).

Borrar la cuenta y descargar los datos recorren este registro; no dependen de cascadas ni de listas
escritas a mano en cada sitio. El orden es el de borrado: las hojas primero, la raíz (`ofertas` propias) al
final. `tests/test_registro_duenas.py` compara el registro con la base y falla si una tabla con dueña falta
o no tiene RLS.
"""
from dataclasses import dataclass

from sqlalchemy import Connection, text


@dataclass(frozen=True)
class Tabla:
    nombre: str
    via: str   # «usuaria_id»: columna propia; «hilo»: colgada de `candidaturas` por `thread_id`


HILOS = ("checkpoint_writes", "checkpoint_blobs", "checkpoints")

# De las hojas a la raíz: ninguna fila queda apuntada por otra al borrarla.
TABLAS: tuple[Tabla, ...] = (
    *(Tabla(n, "hilo") for n in HILOS),
    *(Tabla(n, "usuaria_id") for n in (
        "tandas_envio", "datos_envio", "correos_entrantes", "correos_vistos", "direcciones_horma", "envios",
        "puestos_envio", "envio_usuaria",
        "respuestas", "entrevistas", "candidatura_eventos", "cv_base_versiones", "descartes", "matches",
        "importaciones", "ideas_logros", "estilo", "origen", "avisos_vistos", "ajustes_perfil",
        "preferencias", "cv_archivos", "consentimientos", "consumo", "paquetes",
        "pases", "tareas", "candidaturas", "cv_base", "perfiles",
        "ofertas")),
)

NOMBRES = frozenset(t.nombre for t in TABLAS)


def con_dueña_en_la_base(c: Connection) -> set[str]:
    """Tablas de la base con columna `usuaria_id` o con clave foránea hacia una tabla con dueña."""
    con_columna = {r[0] for r in c.execute(text(
        "select table_name from information_schema.columns where table_schema = 'public' "
        "and column_name = 'usuaria_id'"))}
    # Una clave hacia otra tabla con dueña (por ejemplo `candidatura_id`) la hace también con dueña.
    cuelgan = {r[0] for r in c.execute(text(
        "select cl.relname from pg_constraint k join pg_class cl on cl.oid = k.conrelid "
        "join pg_class cf on cf.oid = k.confrelid join pg_namespace n on n.oid = cl.relnamespace "
        "where k.contype = 'f' and n.nspname = 'public' and cf.relname = any(:d)"),
        {"d": sorted(con_columna - {"usuarias"})})}
    return (con_columna | cuelgan) - {"usuarias"}


def incumplimientos(c: Connection) -> list[str]:
    """Lo que rompe RT-22: tablas con dueña fuera del registro, registradas que no existen o sin RLS."""
    en_la_base = con_dueña_en_la_base(c)
    rls = {r[0]: r[1] for r in c.execute(text(
        "select c.relname, c.relrowsecurity from pg_class c join pg_namespace n on n.oid = c.relnamespace "
        "where n.nspname = 'public' and c.relkind = 'r'"))}
    problemas = [f"{t} tiene dueña y no está en el registro" for t in sorted(en_la_base - NOMBRES)]
    problemas += [f"{t} está en el registro y no existe" for t in sorted(NOMBRES - rls.keys())]
    problemas += [f"{t} está en el registro y no tiene RLS" for t in sorted(NOMBRES & rls.keys())
                  if not rls[t]]
    return problemas
