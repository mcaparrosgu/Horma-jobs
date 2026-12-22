"""«Ideas para medirlo» (RF-13.4b, D-055): las preguntas generales, de código, y las del puesto, que da el
agente `ideas-logros` solo cuando ella lo pide. La respuesta se guarda con la huella del cargo y de la
descripción y, si no cambian, se devuelve sin llamar al modelo. Al agente no le llega nombre ni contacto."""
from sqlalchemy import Engine

from horma.agents.ideas_logros.agent import IdeasLogros
from horma.agents.ideas_logros.schemas import EntradaIdeasLogros
from horma.llm import contexto
from horma.llm.proveedor import Proveedor
from horma.tools.datos_delicados import filtrar, neutralizar_dato
from horma.tools.ideas_logros import GENERALES, huella, solo_preguntas
from horma.tools.sin_jerga import sin_jerga
from horma.web.db import sesion_de
from horma.web.repositories import ideas_logros as repo
from horma.web.repositories import perfiles
from horma.web.services import contacto as servicio_contacto
from horma.web.services import presupuesto
from horma.web.services.presupuesto import SinPresupuesto

__all__ = ["SinPresupuesto", "ideas"]


def ideas(engine: Engine, usuaria_id: int, cargo: str, descripcion: str,
          proveedor: Proveedor | None = None) -> dict:
    clave = huella(cargo, descripcion)
    # RF-15.47: juntos, porque «Voluntaria» en el cargo vale para lo que dice la descripción.
    neutro = neutralizar_dato({"puesto": cargo, "descripcion": descripcion})[0]
    cargo, descripcion = (filtrar(neutro[k])[0].strip() for k in ("puesto", "descripcion"))   # RF-15.5
    if not cargo:
        return {"generales": list(GENERALES), "del_puesto": [], "guardadas": False}
    with sesion_de(engine, usuaria_id) as s:
        guardadas = repo.guardadas(s, clave)
        if guardadas is not None:
            return {"generales": list(GENERALES), "guardadas": True,
                    "del_puesto": [sin_jerga(x) for x in guardadas]}
        presupuesto.exigir(s, usuaria_id, "ideas_logros")
        vigente = perfiles.vigente(s)
        sector = vigente["sector"] if vigente and vigente["sector"] else "otros"
        de_la_usuaria = servicio_contacto.para_el_modelo(s)
    with contexto.de_usuaria(de_la_usuaria):   # RF-15.4
        r = IdeasLogros.run(EntradaIdeasLogros(cargo=cargo, sector=sector, descripcion=descripcion),
                            proveedor=proveedor)
    preguntas = [sin_jerga(x) for x in solo_preguntas(r.preguntas)]
    with sesion_de(engine, usuaria_id) as s:
        repo.guardar(s, usuaria_id, clave, preguntas)
    return {"generales": list(GENERALES), "del_puesto": preguntas, "guardadas": False}
