"""Borra los originales y las líneas quitadas guardados antes de la spec 015, bloque O (RF-15.42).

Uso, dentro del contenedor `api` (es quien tiene los archivos):
`python -m horma.web.services.purgar_originales` cuenta lo que borraría; con `--borrar` lo borra.
NO SE DESHACE."""
import os
import sys

from dotenv import dotenv_values
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url

from horma.config import ajustes
from horma.web.services.cv import purgar_originales


def motor_propietario() -> Engine:
    """El propietario de la base (ve a todas las usuarias), en el mismo servidor que la app: dentro de Docker,
    `DATABASE_URL_MIGRACIONES` del `.env` puede apuntar al puerto de fuera."""
    propietario = os.environ.get("DATABASE_URL_MIGRACIONES") or dotenv_values(".env").get(
        "DATABASE_URL_MIGRACIONES")
    if not propietario:
        raise SystemExit("Falta DATABASE_URL_MIGRACIONES.")
    url = make_url(propietario)
    if ajustes().database_url:
        app = make_url(ajustes().database_url)
        url = url.set(host=app.host, port=app.port)
    return create_engine(url)


def main(argumentos: list[str]) -> None:
    borrar = "--borrar" in argumentos
    r = purgar_originales(motor_propietario(), borrar=borrar)
    print(f"Originales {'borrados' if borrar else 'que se borrarían'}: {r['archivos']}")
    print(f"Documentos con líneas quitadas {'vaciadas' if borrar else 'que se vaciarían'}: {r['con_lineas']}")
    if r["sin_archivo"]:
        print(f"Documentos de antes sin archivo en esta carpeta: {r['sin_archivo']}")
    if r["sueltos"]:
        print(f"Archivos sin documento en la carpeta (no se tocan): {r['sueltos']}")
    if not borrar:
        print("No se ha borrado nada. Para borrar: --borrar (no se deshace).")


if __name__ == "__main__":
    main(sys.argv[1:])
