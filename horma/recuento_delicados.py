"""Spec 015 · T47: cuánto de lo ya guardado cambiaría con el filtro nuevo. Solo lectura y solo cuentas:
no escribe nada ni enseña ningún texto. Uso: `python -m horma.recuento_delicados <usuaria_id>`."""
import sys

from sqlalchemy import text

from horma.tools.datos_delicados import filtrar, limpiar, neutralizar, neutralizar_dato
from horma.web.db import motor, sesion_de
from horma.web.repositories import entrevista, perfiles


def _cuenta(textos: list[str], filtro) -> dict:
    nombres = [bool(neutralizar(t)[1]) for t in textos]
    lineas = [bool(filtro(neutralizar(t)[0])[1]) for t in textos]
    return {"total": len(textos), "con_lineas_que_se_quitarian": sum(lineas),
            "con_nombre_de_entidad_que_cambiaria": sum(nombres)}


def recuento(usuaria_id: int) -> dict:
    with sesion_de(motor(), usuaria_id) as s:
        s.execute(text("set transaction read only"))
        documentos = list(s.execute(text("select texto from cv_archivos where texto is not null")).scalars())
        respuestas = [r["respuesta"] for r in entrevista.respuestas(s) if r["respuesta"]]
        fila = perfiles.vigente(s)
        datos = perfiles.perfil_modelo(fila).model_dump(mode="json") if fila else {}
    actividades = datos.get("actividades") or []
    otros = [x for k in ("experiencias", "formacion", "certificaciones") for x in datos.get(k) or []]
    return {"documentos": _cuenta(documentos, limpiar),
            "respuestas": _cuenta(respuestas, lambda t: filtrar(t, contado=True)),   # como la entrevista
            "voluntariados_del_perfil_que_cambiarian": sum(
                neutralizar_dato(x, actividad=True)[1] for x in actividades),
            "otros_datos_del_perfil_que_cambiarian": sum(neutralizar_dato(x)[1] for x in otros)}


if __name__ == "__main__":
    print(recuento(int(sys.argv[1])))
