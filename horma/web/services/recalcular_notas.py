"""Al cambiar «Qué buscas», las notas se vuelven a acotar en código (spec 012, RF-12.37). Sin modelo y sin
tocar la huella del perfil."""
from sqlalchemy.orm import Session

from horma.schemas.match import Marca, sin_frase_de_franja
from horma.tools.acotar_nota import (
    acotar_nota,
    dice_sus_carnes,
    es_cargo_ajeno,
    es_titulo_mixto,
    le_falta_el_tecnico,
    le_falta_la_profesion,
    nombra_tu_puesto,
    relacion_que_cuenta,
)
from horma.tools.normalizar_titulo import casa_con_puestos
from horma.web.repositories import matches, perfiles


def recalcular(s: Session) -> None:
    """Las de la usuaria de la sesión, con su perfil vigente."""
    vigente = perfiles.vigente(s)
    if not vigente:
        return
    perfil = perfiles.perfil_modelo(vigente)
    prefs = perfiles.preferencias(s)
    familia = perfil.taxonomia.familia if perfil.taxonomia else None
    nivel = perfil.taxonomia.nivel if perfil.taxonomia else None
    for m in matches.recalculables(s):
        relacion = relacion_que_cuenta(m["relacion"], m["titulo"], prefs, familia, m["familia"])
        requisitos = m["requisitos"] or []
        propios = [e.puesto for e in perfil.experiencias]
        marcas = [Marca.model_validate(x) for x in m["marcas"]]
        nota = acotar_nota(m["nota_modelo"], marcas, relacion,
                           requisitos, m["nivel"], nivel, bool(perfil.experiencias),
                           nombra_tu_puesto(m["titulo"], propios, prefs.puestos, prefs.sinonimos),
                           casa_con_puestos(m["titulo"], prefs.puestos, familia_perfil=familia,
                                            familia_oferta=m["familia"], sinonimos=prefs.sinonimos),
                           dice_sus_carnes(perfil),
                           es_titulo_mixto(m["titulo"], prefs.puestos, prefs.sinonimos),
                           es_cargo_ajeno(m["titulo"], prefs.puestos + propios, prefs.sinonimos),
                           le_falta_la_profesion(m["titulo"], perfil, prefs.puestos, prefs.sinonimos),
                           le_falta_el_tecnico(marcas, requisitos, m["titulo"], perfil))
        if nota == m["nota"]:
            continue
        matches.cambiar_nota(s, m["oferta_id"], m["perfil_version"], nota,
                             sin_frase_de_franja(m["explicacion"]))
