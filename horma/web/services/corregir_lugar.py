"""Corrige el lugar y el país de las ofertas ya guardadas con las reglas vigentes de `lugar.py` (D-184).

Uso: `python -m horma.web.services.corregir_lugar` cuenta lo que cambiaría; con `--aplicar` lo escribe.
Solo toca ofertas de fuente (no las de una usuaria) y solo las columnas de lugar y país."""
import sys

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.tools import lugar

LUGAR_ECYL = "Castilla y León, España"  # igual que `ubicacion_defecto` de la fuente en config/endpoints.json


def corregir(s: Session, aplicar: bool = False) -> dict:
    filas = s.execute(text(
        "select o.id, o.ubicacion, o.pais, o.municipio_ine, o.provincia_ine, o.comunidad_ine, f.nombre "
        "from ofertas o join fuentes f on f.id = o.fuente_id where o.usuaria_id is null order by o.id"
    )).mappings().all()
    cambios = {"revisadas": len(filas), "lugar": 0, "pais": 0, "ubicacion": 0}
    for o in filas:
        ubicacion = o["ubicacion"]
        if o["nombre"] == "ecyl" and (not ubicacion or ubicacion.replace(" ", "").isdigit()):
            ubicacion = LUGAR_ECYL
        declarado = o["pais"]
        sitio = lugar.reconocer(ubicacion, declarado)
        nuevo = (sitio.municipio, sitio.provincia, sitio.comunidad)
        pais = "ES" if (not declarado and sitio.espana) else declarado
        antes = (o["municipio_ine"], o["provincia_ine"], o["comunidad_ine"])
        if nuevo == antes and pais == declarado and ubicacion == o["ubicacion"]:
            continue
        cambios["lugar"] += nuevo != antes
        cambios["pais"] += pais != declarado
        cambios["ubicacion"] += ubicacion != o["ubicacion"]
        if aplicar:
            s.execute(text("update ofertas set municipio_ine=:m, provincia_ine=:r, comunidad_ine=:c, "
                           "pais=:p, ubicacion=:u where id=:i"),
                      {"m": nuevo[0], "r": nuevo[1], "c": nuevo[2], "p": pais, "u": ubicacion, "i": o["id"]})
    return cambios


def main() -> None:
    from horma.web.db import motor, sesion_sistema

    aplicar = "--aplicar" in sys.argv
    with sesion_sistema(motor()) as s:
        print(corregir(s, aplicar), "(aplicado)" if aplicar else "(solo cuenta; usa --aplicar)")


if __name__ == "__main__":
    main()
