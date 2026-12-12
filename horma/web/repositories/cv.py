"""SQL de los CV subidos (RF-2.1, RF-2.1b, RF-2.10). La sesión (RLS) ya limita todo a su dueña."""
from sqlalchemy import text
from sqlalchemy.orm import Session

COLUMNAS = "id, nombre, nombre_original, tipo, clase, tamano, creado_en, escrito_por_ella"


def listar(s: Session) -> list[dict]:
    return [dict(f) for f in s.execute(text(
        f"select {COLUMNAS}, clave_envuelta from cv_archivos order by id")).mappings().all()]


def uno(s: Session, cv_id: int) -> dict | None:
    fila = s.execute(text(f"select {COLUMNAS}, ruta, clave_envuelta, coalesce(texto, '') = '' as texto_vacio "
                          "from cv_archivos where id = :i"),
                     {"i": cv_id}).mappings().first()
    return dict(fila) if fila else None


def nombre_en_uso(s: Session, nombre: str, *, excepto_cv: int | None = None,
                  excepto_base: int | None = None) -> bool:
    """Dentro de la cuenta no hay dos CV (subidos o base) con el mismo nombre (RF-2.1b)."""
    en_cv = s.execute(text("select 1 from cv_archivos where lower(nombre) = lower(:n) "
                           "and id is distinct from :e"), {"n": nombre, "e": excepto_cv}).first()
    en_base = s.execute(text("select 1 from cv_base where lower(nombre) = lower(:n) "
                             "and estado = 'hecho' and id is distinct from :e"),
                        {"n": nombre, "e": excepto_base}).first()
    return bool(en_cv or en_base)


def crear(s: Session, usuaria_id: int, *, nombre: str, nombre_original: str, ruta: str, tipo: str,
          clase: str, tamano: int, texto: str | None, huella: str, escrito_por_ella: bool = False) -> int:
    """`ruta` es el nombre del archivo si ella pide guardarlo; hasta entonces no existe (RF-15.36)."""
    return s.execute(text(
        "insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, tamano, texto, "
        "huella, escrito_por_ella) values (:u, :n, :o, :r, :t, :c, :z, :x, :h, :e) returning id"),
        {"u": usuaria_id, "n": nombre, "o": nombre_original, "r": ruta, "t": tipo, "c": clase,
         "z": tamano, "x": texto, "h": huella, "e": escrito_por_ella}).scalar_one()


def de_huella(s: Session, huella: str) -> dict | None:
    """El documento suyo que sale de un archivo idéntico (RF-15.36 y 10.18d)."""
    fila = s.execute(text("select id, clave_envuelta is not null as tiene_original from cv_archivos "
                          "where huella = :h order by id limit 1"), {"h": huella}).mappings().first()
    return dict(fila) if fila else None


def para_guardar_original(s: Session, cv_id: int) -> dict | None:
    """Con la fila bloqueada: dos peticiones a la vez no dejan un archivo y la clave de otro."""
    fila = s.execute(text("select ruta, huella, clave_envuelta from cv_archivos where id = :i for update"),
                     {"i": cv_id}).mappings().first()
    return dict(fila) if fila else None


def poner_clave(s: Session, cv_id: int, clave_envuelta: bytes) -> None:
    s.execute(text("update cv_archivos set clave_envuelta = :k where id = :i"),
              {"k": clave_envuelta, "i": cv_id})


def quitar_claves(s: Session, cv_id: int | None = None) -> list[str]:
    """Olvida la clave del original de ese documento, o de todos; devuelve los archivos que hay que borrar."""
    return list(s.execute(text(
        "update cv_archivos set clave_envuelta = null where clave_envuelta is not null "
        "and (cast(:i as bigint) is null or id = :i) returning ruta"), {"i": cv_id}).scalars())


def de_antes(s: Session) -> list[dict]:
    """Los documentos sin original guardado, de todas las usuarias (con la conexión del propietario)."""
    return [dict(f) for f in s.execute(text(
        "select id, ruta, huella from cv_archivos where clave_envuelta is null order by id for update"
    )).mappings()]


def rutas_conocidas(s: Session) -> set[str]:
    return set(s.execute(text("select ruta from cv_archivos")).scalars())


def poner_huella(s: Session, cv_id: int, huella: str) -> None:
    s.execute(text("update cv_archivos set huella = :h where id = :i"), {"h": huella, "i": cv_id})


def lineas_guardadas(s: Session) -> int:
    return s.execute(text(
        "select count(*) from cv_archivos where lineas_quitadas <> '[]'::jsonb")).scalar_one()


def vaciar_lineas(s: Session) -> None:
    s.execute(text("update cv_archivos set lineas_quitadas = '[]'::jsonb "
                   "where lineas_quitadas <> '[]'::jsonb"))


def eliminar(s: Session, cv_id: int) -> bool:
    return s.execute(text("delete from cv_archivos where id = :i"), {"i": cv_id}).rowcount == 1


def renombrar(s: Session, cv_id: int, nombre: str) -> bool:
    return s.execute(text("update cv_archivos set nombre = :n where id = :i"),
                     {"i": cv_id, "n": nombre}).rowcount == 1


def marcar_escrito_por_ella(s: Session, cv_id: int, valor: bool) -> bool:
    return s.execute(text("update cv_archivos set escrito_por_ella = :v where id = :i"),
                     {"v": valor, "i": cv_id}).rowcount == 1


def cambiar_clase(s: Session, cv_id: int, clase: str) -> bool:
    return s.execute(text("update cv_archivos set clase = :c where id = :i"),
                     {"c": clase, "i": cv_id}).rowcount == 1


def texto(s: Session, cv_id: int) -> str | None:
    return s.execute(text("select texto from cv_archivos where id = :i"), {"i": cv_id}).scalar_one_or_none()
