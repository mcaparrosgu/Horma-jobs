"""Los lotes del día de las usuarias (spec 017, RF-17.39): cuando han llegado las ofertas del día, Horma
encola un `puntuar_lote` por cada usuaria con pase que ha entrado hace poco y tiene ofertas nuevas. El lote
lo arma y lo manda el worker (`_PuntuarLote`); aquí solo se decide a quién."""
from sqlalchemy import Engine, text

from horma.config import ajustes
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import lotes as repo_lotes
from horma.web.repositories import perfiles
from horma.web.repositories import tareas as repo_tareas
from horma.web.services import presupuesto


def _dias_de_actividad(engine: Engine) -> int:
    with sesion_sistema(engine) as s:
        return int(s.execute(text(
            "select valor from ajustes_sistema where clave = 'puntuar_dias_activa'")).scalar_one())


def encolar_del_dia(engine: Engine) -> int:
    """Cuántos lotes se han encolado. Con 0 días de actividad, solo se puntúa al abrir Ofertas."""
    if (dias := _dias_de_actividad(engine)) <= 0:
        return 0
    with sesion_sistema(engine) as s:
        if not repo_lotes.han_llegado_las_del_dia(s):
            return 0
        candidatas = repo_lotes.usuarias_que_han_entrado(s, dias)
    a = ajustes()
    n = 0
    for u in candidatas:
        with sesion_de(engine, u) as s:
            if (presupuesto.periodo(s, u).plan != "pase" or perfiles.vigente(s) is None
                    or repo_tareas.lote_activo(s) is not None
                    or not repo_tareas.hay_nuevas_desde_la_ultima_sola(s, u)):
                continue
            try:
                presupuesto.encolar(s, u, "puntuar_lote", u, a.tope_coste_puntuar_lote,
                                    a.tope_reintentos_tarea, sola=True)
            except (presupuesto.SinPresupuesto, presupuesto.CuentaCerrada):
                continue   # sin margen en lo que Horma hace sola: sin mensaje (RF-17.13)
            n += 1
    return n
