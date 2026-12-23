"""Respuestas de la entrevista (spec 016, RF-16.13 a 16.19). Lo delicado se quita antes de guardar (RF-15.5)
y las líneas quitadas se devuelven para enseñárselas, no se guardan. Sin modelo."""
import logging
from datetime import date

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.agents.orientador_respuesta.agent import OrientadorRespuesta
from horma.agents.orientador_respuesta.schemas import EntradaOrientador, RespuestaPrevia
from horma.agents.puntuador.agent import Puntuador
from horma.agents.puntuador.schemas import EntradaPuntuador
from horma.config import ajustes
from horma.llm import contexto, metricas
from horma.llm.proveedor import Proveedor
from horma.logs import motivo_seguro
from horma.tools import preguntas_entrevista as pe
from horma.tools import sugerencia_respuesta as ss
from horma.tools.avisos_perfil import _con_cifras, aviso_de_hueco
from horma.tools.catalogo_entrevista import cargar
from horma.tools.datos_delicados import filtrar, neutralizar, sin_numeros
from horma.tools.detectar_huecos import detectar_huecos
from horma.tools.normalizar import normalizar_pregunta
from horma.tools.puntuacion import mismas_palabras
from horma.tools.visibilidad_cv import normalizar
from horma.web.db import sesion_de
from horma.web.repositories import entrevista as repo
from horma.web.repositories import estilo as repo_estilo
from horma.web.repositories import perfiles, tareas
from horma.web.services import contacto as servicio_contacto
from horma.web.services import estilo as servicio_estilo
from horma.web.services import presupuesto

MAXIMO = 5000   # caracteres por respuesta (RF-16.13)
TAREA = "preparar_entrevista"


class SinPerfil(Exception):
    """Aún no hay perfil: la entrevista se prepara con el CV (RF-16.5)."""


class YaPreparando(Exception):
    """Ya hay una preparación en marcha: «Empezar» no encola dos."""


class EntrevistaAbierta(Exception):
    """La entrevista anterior sigue con preguntas por responder."""


def estado(engine: Engine, usuaria_id: int) -> dict:
    """Lo que pinta «Tu entrevista» (RF-16.29): el estado, las preguntas de la entrevista con lo que ya tienen
    contestado y, si procede, el seguimiento. Con «Incluir preguntas difíciles» apagado, las incómodas sin
    responder no salen, tampoco las ya preparadas (RF-16.7b)."""
    with sesion_de(engine, usuaria_id) as s:
        ultima = repo.ultima_entrevista(s)
        respuestas = repo.respuestas(s)
        dificiles = repo.dificiles(s)
        preparando = tareas.sin_terminar(s, TAREA, usuaria_id)
        hechas = repo.claves_respondidas(s)
        fila = perfiles.vigente(s)
        perfil = perfiles.perfil_modelo(fila) if fila else None
        exps = _experiencias(perfil) if perfil else []
        indices = {e["clave"]: i for i, e in enumerate(exps)}
        sin_cifras = {e["clave"] for e in exps if e["sin_cifras"]}
        huellas = {h.clave: aviso_de_hueco(h).huella
                   for h in (detectar_huecos(perfil, date.today()) if perfil else [])}
        preguntas = [{**p, "respondida": clave_de(p) in hechas,
                      "hueco": ({"clave": p["clave"], "huella": huellas.get(p["clave"], "")}
                                if p.get("origen") == "hueco" else None),
                      "experiencia_indice": (indices.get(p.get("experiencia"))
                                             if p.get("experiencia") in sin_cifras else None)}
                     for p in ((ultima or {}).get("preguntas") or {}).get("preguntas", [])
                     if dificiles or "incómoda" not in p.get("tipos", []) or clave_de(p) in hechas]
        abierta = ultima is not None and ultima["terminada_en"] is None
        seguimiento = None
        if ultima is not None and not abierta and not preparando:
            seguimiento = _tamano_del_seguimiento(s)
    sin_responder = sum(1 for p in preguntas if not p["respondida"])
    nombre = ("preparando" if preparando else "sin_empezar" if ultima is None
              else "en_curso" if abierta else "hecha")
    return {"estado": nombre, "entrevista": ultima, "preguntas": preguntas, "sin_responder": sin_responder,
            "respuestas": respuestas, "dificiles": dificiles, "seguimiento": seguimiento}


def _tamano_del_seguimiento(s: Session) -> int | None:
    """Cuántas preguntas más se ofrecen (RF-16.10), o None si nada es nuevo: sin modelo, solo código."""
    datos = datos_para_preparar(s)
    if datos is None:
        return None
    nuevo = pe.novedades(datos["huecos"], datos["experiencias"], datos["ya_preguntado"])
    huecos = min(len(nuevo["huecos"]), pe.MAX_HUECOS)
    if not nuevo["experiencias"]:
        return huecos or None
    return pe.SEGUIMIENTO[1]


def fijar_dificiles(engine: Engine, usuaria_id: int, valor: bool) -> None:
    with sesion_de(engine, usuaria_id) as s:
        repo.fijar_dificiles(s, usuaria_id, valor)


def _limpiar(texto: str) -> tuple[str, list[str], list[str]]:
    """El texto filtrado, las líneas quitadas y las de entidad cambiada (RF-15.47)."""
    neutro, cambiados = neutralizar(texto.strip())
    return (*filtrar(neutro, contado=True), cambiados)


def guardar(engine: Engine, usuaria_id: int, *, origen: str, clave: str | None, catalogo: int | None,
            pregunta: str, respuesta: str, prefiere_no: bool, hueco: dict | None) -> dict:
    texto, quitadas, cambiados = ("", [], []) if prefiere_no else _limpiar(respuesta)
    with sesion_de(engine, usuaria_id) as s:
        fila = repo.guardar_respuesta(s, usuaria_id, origen=origen, clave=clave, catalogo=catalogo,
                                      pregunta=pregunta, normalizada=normalizar_pregunta(pregunta),
                                      respuesta=texto, prefiere_no=prefiere_no)
        if hueco:   # responder el hueco o no contarlo lo quita de «Por resolver» (RF-16.18)
            perfiles.marcar_visto(s, usuaria_id, hueco["clave"], hueco["huella"])
        cierre = _cerrar_si_completa(s, usuaria_id)
    return {**fila, "lineas_quitadas": quitadas, "nombres_cambiados": cambiados, **cierre}


def editar(engine: Engine, usuaria_id: int, respuesta_id: int, respuesta: str) -> dict | None:
    texto, quitadas, cambiados = _limpiar(respuesta)
    with sesion_de(engine, usuaria_id) as s:
        fila = repo.editar_respuesta(s, respuesta_id, texto)
    return {**fila, "lineas_quitadas": quitadas, "nombres_cambiados": cambiados} if fila else None


def borrar(engine: Engine, usuaria_id: int, respuesta_id: int) -> bool:
    with sesion_de(engine, usuaria_id) as s:
        return repo.borrar_respuesta(s, respuesta_id)


# --- preparar y terminar (RF-16.5, RF-16.10, RF-16.28) -------------------------------------------------
def clave_de(pregunta: dict) -> str:
    """La clave con la que se guarda la respuesta: la del hueco o `catalogo:N`."""
    return pregunta.get("clave") or f"catalogo:{pregunta['n']}"


def _huecos(s: Session, perfil) -> list[dict]:
    vistos = perfiles.avisos_vistos(s)
    salida = []
    for h in detectar_huecos(perfil, date.today()):
        a = aviso_de_hueco(h)
        if vistos.get(a.clave) != a.huella:
            salida.append({"clave": h.clave, "inicio": h.inicio, "fin": h.fin})
    return salida


def _experiencias(perfil) -> list[dict]:
    salida = []
    for x in perfil.experiencias:
        descripcion = (x.descripcion or "").strip()
        salida.append({"clave": f"{normalizar(x.puesto)}|{normalizar(x.empresa)}", "puesto": x.puesto,
                       "empresa": x.empresa,
                       "sin_cifras": bool(descripcion) and not _con_cifras(descripcion)})
    return salida


def datos_para_preparar(s: Session) -> dict | None:
    """El estado de entrada del flujo `entrevista` con lo de esta usuaria; None sin perfil."""
    fila = perfiles.vigente(s)
    if fila is None:
        return None
    perfil = perfiles.perfil_modelo(fila)
    ultima = repo.ultima_entrevista(s)
    ya = ((ultima or {}).get("preguntas") or {}).get("preguntado") or {}
    return {"tipo": "seguimiento" if ultima else "inicial", "cv_completo": fila["cv_maestro"] or "",
            "experiencias": _experiencias(perfil), "huecos": _huecos(s, perfil),
            "respondidas": repo.respondidas(s), "incomodas": repo.dificiles(s), "ya_preguntado": ya}


def guardar_entrevista(s: Session, usuaria_id: int, estado: dict) -> int | None:
    """Deja la entrevista preparada; un seguimiento sin preguntas no se guarda (RF-16.10)."""
    if not estado["preguntas"]:
        return None
    preguntas = [{**p, "clave": clave_de(p)} for p in estado["preguntas"]]
    return repo.crear_entrevista(s, usuaria_id, estado["tipo"], cargar()["version"],
                                 {"preguntas": preguntas, "preguntado": estado["preguntado"]})


def preparar(engine: Engine, usuaria_id: int) -> int:
    """«Empezar mi entrevista» o «Responder N preguntas más»: encola la preparación, una sola a la vez."""
    with sesion_de(engine, usuaria_id) as s:
        if perfiles.vigente(s) is None:
            raise SinPerfil
        ultima = repo.ultima_entrevista(s)
        if ultima and ultima["terminada_en"] is None:
            raise EntrevistaAbierta
        if tareas.sin_terminar(s, TAREA, usuaria_id):
            raise YaPreparando
        a = ajustes()
        return presupuesto.encolar(s, usuaria_id, TAREA, usuaria_id, a.tope_coste_entrevista,
                                   a.tope_reintentos_tarea)


def _estilo_al_terminar(s: Session, usuaria_id: int, tipo: str) -> str | None:
    """RF-16.28: al terminar la inicial, la guía se reanaliza si no está editada; si lo está, se ofrece
    «Actualizar con mi entrevista» (que ya existe como «Volver a analizar»)."""
    return _rehacer_estilo(s, usuaria_id) if tipo == "inicial" else None


def _rehacer_estilo(s: Session, usuaria_id: int) -> str | None:
    guia = repo_estilo.guia(s)
    if guia and guia["origen"] == "usuaria":
        return "actualizar"
    if not repo_estilo.documentos_con_entrevista(s):
        return None
    try:
        servicio_estilo.encolar(s, usuaria_id)
    except presupuesto.SinPresupuesto:
        return None
    return "reanalizando"


def _terminar(s: Session, usuaria_id: int, ultima: dict) -> dict:
    if not repo.terminar_entrevista(s, ultima["id"]):
        return {"entrevista_terminada": True, "estilo": None}
    return {"entrevista_terminada": True, "estilo": _estilo_al_terminar(s, usuaria_id, ultima["tipo"])}


def _cerrar_si_completa(s: Session, usuaria_id: int) -> dict:
    """Ninguna pregunta sin responder ni sin «Prefiero no contarlo»: la entrevista termina sola (RF-16.28)."""
    ultima = repo.ultima_entrevista(s)
    if ultima is None or ultima["terminada_en"] is not None:
        return {}
    claves = {clave_de(p) for p in (ultima["preguntas"] or {}).get("preguntas", [])}
    if not claves or not claves <= repo.claves_respondidas(s):
        return {}
    return _terminar(s, usuaria_id, ultima)


def pausar(engine: Engine, usuaria_id: int) -> dict | None:
    """«Terminar por hoy» (RF-20.19, D-332): la entrevista sigue en curso. Con respuestas posteriores al
    último análisis de «Cómo escribes», se rehace (guía sin editar, una vez) o se ofrece «Actualizar con mi
    entrevista» (editada). None si aún no hay ninguna entrevista."""
    with sesion_de(engine, usuaria_id) as s:
        ultima = repo.ultima_entrevista(s)
        if ultima is None:
            return None
        if ultima["terminada_en"] is not None or not repo.respuestas_nuevas(s):
            return {"estilo": None}
        return {"estilo": _rehacer_estilo(s, usuaria_id)}


# --- Respuesta sugerida (RF-16.38; D-289 a D-293): sin cola y sin guardar nada ---------------------------
class PreguntaSinSugerencia(Exception):
    """La pregunta no es de su entrevista, es de hueco o ya está respondida."""


def sugerir(engine: Engine, usuaria_id: int, clave: str, proveedor: Proveedor | None = None) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        ultima = repo.ultima_entrevista(s)
        preguntas = ((ultima or {}).get("preguntas") or {}).get("preguntas", [])
        pregunta = next((p for p in preguntas if clave_de(p) == clave), None)
        if pregunta is None or pregunta.get("origen") == "hueco" or clave in repo.claves_respondidas(s):
            raise PreguntaSinSugerencia
        if s.execute(text("select cuenta_cerrada(:u)"), {"u": usuaria_id}).scalar_one():
            raise presupuesto.CuentaCerrada("Tu cuenta está cerrada.")
        presupuesto.exigir(s, usuaria_id, "sugerir_respuesta")
        fila = perfiles.vigente(s)
        if fila is None:
            raise PreguntaSinSugerencia
        cv = fila["cv_maestro"] or ""
        previas = repo.para_sugerencia(s)
        de_la_usuaria = servicio_contacto.para_el_modelo(s)
    vistas = ss.para_el_agente(previas)
    try:
        with metricas.capturar() as llamadas, contexto.de_usuaria(de_la_usuaria):   # RF-15.4
            r = OrientadorRespuesta.run(EntradaOrientador(
                pregunta=pregunta["texto"], cv_completo=cv,
                respuestas=[RespuestaPrevia(**v) for v in vistas]), proveedor=proveedor)
    finally:
        _anotar_gasto(engine, usuaria_id, "sugerir_respuesta", ajustes().tope_coste_sugerencia, llamadas)
    texto, general = ss.comprobar(r.sugerencia, r.citas, pregunta["texto"], cv, vistas)
    return {"sugerencia": sin_numeros(texto), "general": general}


# --- Los signos al dictar (RF-16.24b; D-319): sin cola; ante cualquier duda, el texto tal como llegó ---
def puntuar(engine: Engine, usuaria_id: int, dictado: str, proveedor: Proveedor | None = None) -> str:
    if any(_limpiar(dictado)[1:]):   # RF-15.5 y 15.47: con un dato delicado no va al modelo
        return dictado
    with sesion_de(engine, usuaria_id) as s:
        if (s.execute(text("select cuenta_cerrada(:u)"), {"u": usuaria_id}).scalar_one()
                or presupuesto.margen(s, usuaria_id, "puntuar_dictado").motivo):   # RF-17.5: día y periodo
            return dictado
        de_la_usuaria = servicio_contacto.para_el_modelo(s)
    llamadas: list = []
    try:
        with metricas.capturar() as llamadas, contexto.de_usuaria(de_la_usuaria):   # RF-15.4
            r = Puntuador.run(EntradaPuntuador(texto=dictado), proveedor=proveedor)
    except Exception as e:   # los signos son un extra: un fallo del modelo no le quita su respuesta
        # Solo el tipo de error, sin traza: el mensaje de `SalidaInvalida` lleva lo que ella dictó (F27 H9).
        logging.getLogger(__name__).warning("No se pudo puntuar un dictado: %s", motivo_seguro(e))
        return dictado
    finally:
        _anotar_gasto(engine, usuaria_id, "puntuar_dictado", ajustes().tope_coste_puntuacion, llamadas)
    return r.texto if mismas_palabras(dictado, r.texto) else dictado


def _anotar_gasto(engine: Engine, usuaria_id: int, tipo: str, tope: float, llamadas: list) -> None:
    """Cuenta el gasto en el del día y el periodo (RF-17.5): una tarea ya hecha, sin texto, con sus llamadas
    (agente, modelo, tokens y coste; RT-06)."""
    if not llamadas:
        return
    with sesion_de(engine, usuaria_id) as s:
        tarea = tareas.encolar(s, usuaria_id, tipo, usuaria_id, tope, 0)
        tareas.registrar_llamadas(s, tarea, llamadas)
        tareas.sumar_coste(s, tarea, sum(ll.coste for ll in llamadas))
        tareas.actualizar(s, tarea, "hecha")
