"""Servicio de candidaturas (fase 3): crear, editar, reintentar, aprobar, transiciones y PDF. Solo la
dueña toca su candidatura (RLS «propia»: para las demás no existe). Ninguna operación llama al modelo
salvo encolar `candidatura` (crear y reintentar)."""
import logging
import re
import unicodedata
from datetime import date
from urllib.parse import urlsplit

from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from horma.config import ajustes
from horma.flows.candidatura import aviso_de_oferta, maestro_con_informacion, texto_oferta
from horma.flows.registry import crear_flujo
from horma.schemas.candidatura import (
    ESTADOS,
    TransicionInvalida,
    aviso_de_error,
    hay_aviso_pendiente,
    transicion,
)
from horma.tools.avisos_vigentes import avisos_vigentes
from horma.tools.como_leeran import linea_ia, linea_persona, linea_programas
from horma.tools.datos_delicados import neutralizar
from horma.tools.eliminatorios import eliminatorios, sin_eliminatorios
from horma.tools.generar_pdf import DISENO_POR_DEFECTO, elegir, generar_pdf
from horma.tools.leer_pdf import leer_pdf
from horma.tools.medir_ats import errores_ats
from horma.tools.muletillas_ia import errores_muletillas
from horma.tools.rasgos_personales import rasgos_personales
from horma.tools.validar_cv import validar_cv
from horma.tools.validar_url import url_canonica, validar_url
from horma.tools.verificar_trazabilidad import (
    FORMULAS_CORTESIA,
    citas_del_cv_adaptado,
    verificar_trazabilidad,
)
from horma.web import entidades
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import candidaturas as repo
from horma.web.repositories import entrevista as repo_entrevista
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import matches as repo_matches
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import perfiles, tareas
from horma.web.services import contacto as servicio_contacto
from horma.web.services import ofertas as servicio_ofertas
from horma.web.services import pdf as servicio_pdf
from horma.web.services import presupuesto

log = logging.getLogger("horma.candidaturas")


class ErrorCandidatura(Exception):
    def __init__(self, estado: int, motivo: str):
        super().__init__(motivo)
        self.estado, self.motivo = estado, motivo


def _cargar(s, candidatura_id: int) -> dict:
    c = repo.fila(s, candidatura_id)
    if c is None:
        raise ErrorCandidatura(404, "No existe esa candidatura")
    return c


def _en_borrador(c: dict) -> None:
    if c["estado"] != "borrador":
        raise ErrorCandidatura(409, "Solo se puede hacer mientras la candidatura está en borrador.")


def _borrador_desfasado(s, c: dict) -> bool:
    """Un borrador ya preparado con una versión del perfil anterior a la vigente (RF-5.1f)."""
    vigente = perfiles.vigente(s)
    return (c["estado"] == "borrador" and c["preparacion"] in ("lista", "pendiente_de_ti")
            and bool(c["perfil_version"]) and vigente is not None
            and c["perfil_version"] < vigente["version"])


def _con_respuestas_nuevas(s, c: dict) -> bool:
    """Un borrador preparado, con respuestas de su entrevista nuevas o cambiadas desde entonces (RF-16.26)."""
    return c["preparacion"] in ("lista", "pendiente_de_ti") and repo.hay_respuestas_nuevas(s, c["id"])


def _diseno(s, usuaria_id: int, pedido: str | None) -> str:
    """El diseño y el color del PDF (RF-13.26, RF-13.26b): lo que pide ella (y Horma lo recuerda), si no
    lo último que eligió. Siempre en su forma canónica, «n:color»."""
    if pedido is not None:
        canonico = elegir(pedido)
        if canonico is None:
            raise ErrorCandidatura(422, "Ese diseño o ese color no existe.")
        perfiles.fijar_diseno(s, usuaria_id, canonico)
        return canonico
    return elegir(perfiles.diseno_pdf(s)) or DISENO_POR_DEFECTO


def _preparada(c: dict) -> None:
    if c["preparacion"] not in ("lista", "pendiente_de_ti"):
        raise ErrorCandidatura(409, "La candidatura aún no está preparada.")


def _transicionar(s, usuaria_id: int, c: dict, destino: str, **datos) -> None:
    """Valida con `transicion()` (409 si no es legal) y deja el evento; el cambio lo hace quien llama."""
    try:
        transicion(c["estado"], destino, datos.get("motivo"), fecha=datos.get("fecha"),
                   canal=datos.get("canal"), canal_otro=datos.get("canal_otro"))
    except TransicionInvalida as e:
        raise ErrorCandidatura(409, str(e)) from e
    repo.registrar_evento(s, usuaria_id, c["id"], de=c["estado"], a=destino, motivo=datos.get("motivo"),
                          canal=datos.get("canal"))


MOTIVO_CERRADA = "La oferta ya no está abierta: no se ha gastado nada."
MOTIVO_PEGAR = ("No se ha podido leer la oferta original. Pega el texto o la dirección de la original, "
                "o sigue con lo que hay.")
MOTIVO_PEGAR_ALERTA = ("La alerta solo trae un resumen de la oferta. Pega el texto entero, o sigue con lo "
                       "que hay.")


def _texto_parcial(o: dict | None) -> str | None:
    """Qué le falta a la oferta de la candidatura (RF-13.36c): «extracto» o «sin_texto» («sin copiar»)."""
    if not o or not o["sin_texto_completo"]:
        return None
    return "sin_texto" if o["sin_copiar"] else "extracto"


def _url_legible(engine: Engine, o: dict) -> str | None:
    """La dirección de la original si Horma puede leerla sola (RF-13.36): https público, portal no vetado
    (`validar_url`) y que no vuelva a la misma fuente de extracto. Si no, None."""
    url = (o["url"] or "").strip()
    if not url or validar_url(url) is not None:
        return None
    with sesion_sistema(engine) as s:
        hosts = repo_ingesta.hosts_de_extracto(s)
    host = (urlsplit(url).hostname or "").casefold()
    if any(host == h or host.endswith(f".{h}") for h in hosts):
        return None
    return url


# --- crear, tablero y detalle ------------------------------------------------------------------
def _leer_original(engine: Engine, usuaria_id: int, oferta_id: int, url: str,
                   sin_carta: bool = False) -> dict:
    """Pide la lectura de la original por la vía de «Por URL» y guarda una copia privada y entera
    (RF-13.36). Si ya hay una copia con esa dirección, la usa: si está analizada, prepara sobre ella."""
    canonica = url_canonica(url)
    with sesion_de(engine, usuaria_id) as s:
        previa = next((x for x in repo_ofertas.propias_con_url(s, usuaria_id)
                       if url_canonica(x["url"]) == canonica), None)
        lista = bool(previa) and repo.oferta_procesada(s, previa["id"])
    if previa and lista:
        return crear(engine, usuaria_id, previa["id"], sin_carta=sin_carta)
    if previa:
        return {"leer": {"oferta_id": previa["id"]}}
    r = servicio_ofertas.pedir_lectura_url(engine, usuaria_id, url)
    return {"leer": {"importacion_id": r["id"]}}


def crear(engine: Engine, usuaria_id: int, oferta_id: int, repetir: bool = False,
          con_extracto: bool = False, sin_carta: bool = False, esperar: bool = False) -> dict:
    """Con una oferta «sin texto completo» (RF-14.16) intenta antes leer la original (RF-13.36): devuelve
    `leer` (lectura en marcha) o `pedir_texto` (que lo pegue, RF-13.36b); con `con_extracto` sigue sin él.
    Sin margen lanza `SinPresupuesto` y no crea nada; con `esperar` («Preparar mañana», «Guardar oferta»)
    queda en espera (RF-17.20 y 17.21)."""
    a = ajustes()
    url = None
    with sesion_de(engine, usuaria_id) as s:
        if not repo.oferta_procesada(s, oferta_id):
            raise ErrorCandidatura(404, "No existe esa oferta")
        if perfiles.vigente(s) is None:
            raise ErrorCandidatura(409, "Aún no tienes un perfil: sube un CV primero.")
        if repo.hay_viva(s, oferta_id):
            raise ErrorCandidatura(409, "Ya tienes una candidatura abierta para esta oferta.")
        previa = None if repetir else repo.cerrada_previa(s, oferta_id)
        if previa:
            motivo = f" (motivo: {previa['motivo_cierre']})" if previa["motivo_cierre"] else ""
            raise ErrorCandidatura(409, f"Ya preparaste el CV y la carta para esta oferta el "
                                        f"{previa['actualizado_en']:%d/%m/%Y} y se cerró{motivo}. "
                                        "Revisa Candidaturas > Cerradas o confirma para preparar otra.")
        o = None if con_extracto else repo_ofertas.para_original(s, oferta_id)
        if o and o["sin_texto_completo"] and (not o["propia"] or o["de_alerta"]):
            if o["cerrada"]:   # RF-13.37: sin llamar al modelo
                raise ErrorCandidatura(409, MOTIVO_CERRADA)
            if o["de_alerta"]:   # RF-11.36f: se pide el texto; el portal no se lee nunca
                return {"pedir_texto": MOTIVO_PEGAR_ALERTA}
            url = _url_legible(engine, o) or ""
    if url is not None:
        if not url:
            return {"pedir_texto": MOTIVO_PEGAR}
        try:
            return _leer_original(engine, usuaria_id, oferta_id, url, sin_carta)
        except presupuesto.SinPresupuesto as e:
            if not esperar or isinstance(e, presupuesto.CuentaCerrada):
                raise
            # Sin margen no se puede leer la original: se guarda con el texto que hay (y su aviso).
    with sesion_de(engine, usuaria_id) as s:
        try:
            with s.begin_nested():
                # RF-10.15b: la información de la corrección de esta oferta viaja con la candidatura nueva.
                candidatura_id = repo.crear(s, usuaria_id, oferta_id,
                                            repo_matches.informacion_de(s, oferta_id), sin_carta)
        except IntegrityError as e:  # dos peticiones a la vez: el índice único parcial manda
            raise ErrorCandidatura(409, "Ya tienes una candidatura abierta para esta oferta.") from e
        try:
            tarea = presupuesto.encolar(s, usuaria_id, "candidatura", candidatura_id,
                                        a.tope_coste_candidatura, a.tope_reintentos_tarea)
        except presupuesto.SinPresupuesto as e:
            if not esperar or isinstance(e, presupuesto.CuentaCerrada):
                raise   # la transacción se deshace: nunca se guarda sin que ella pulse
            espera = _poner_en_espera(s, usuaria_id, candidatura_id, e.motivo)
            return {"id": candidatura_id, "tarea_id": None, "espera": espera, "vuelve": e.vuelve}
    return {"id": candidatura_id, "tarea_id": tarea}


# --- sin margen (spec 017, E) -------------------------------------------------------------------
MOTIVO_NO_ABIERTA = "Esta oferta ya no está abierta: no hemos preparado la candidatura."


def _poner_en_espera(s, usuaria_id: int, candidatura_id: int, motivo: str) -> str:
    """«mañana» si falta el día; «guardada» si falta el periodo o el cupo."""
    espera = "manana" if motivo == "dia" else "guardada"
    repo.esperar(s, candidatura_id, espera, presupuesto.periodo(s, usuaria_id).desde)
    return espera


def aplazar(s, usuaria_id: int, candidatura_id: int, motivo: str) -> None:
    """La que empieza sin margen. Si ya estaba preparada, se queda como estaba: «Quitar» la borraría."""
    c = _cargar(s, candidatura_id)
    if c["contada_en"] is None:
        _poner_en_espera(s, usuaria_id, candidatura_id, motivo)
    else:
        repo.sacar_de_espera(s, candidatura_id,
                             "pendiente_de_ti" if hay_aviso_pendiente(c["avisos"]) else "lista")


def _poner_en_marcha(s, usuaria_id: int, c: dict) -> bool:
    """Encola una en espera. False si su oferta ya no está abierta: se cierra (RF-17.21b). Sin margen,
    `SinPresupuesto` y no cambia nada."""
    if repo_ofertas.vigencia_para_redactar(s, c["oferta_id"])["cerrada"]:
        _transicionar(s, usuaria_id, c, "cerrada", motivo="retirada")
        repo.cambiar_estado(s, c["id"], "cerrada", "retirada")
        repo.sacar_de_espera(s, c["id"], "error", MOTIVO_NO_ABIERTA)
        return False
    a = ajustes()
    presupuesto.encolar(s, usuaria_id, "candidatura", c["id"], a.tope_coste_candidatura,
                        a.tope_reintentos_tarea)
    repo.sacar_de_espera(s, c["id"], "en_curso")
    return True


def preparar_en_espera(engine: Engine) -> int:
    """Prepara las de «mañana» según vuelve el margen, por orden de llegada (RF-17.20). La que llega a su
    turno en otro periodo, o ya sin cupo o sin margen del periodo, pasa a guardada. Lo llama el worker."""
    with sesion_sistema(engine) as s:
        esperando = repo.en_espera_de_manana(s)
    n = 0
    for usuaria_id, candidatura_id in esperando:
        try:
            with sesion_de(engine, usuaria_id) as s:
                c = repo.en_espera_para_preparar(s, candidatura_id)
                if c is None or c["espera"] != "manana":
                    continue
                if c["espera_desde"] != presupuesto.periodo(s, usuaria_id).desde:
                    repo.guardada(s, candidatura_id)
                    continue
                try:
                    n += _poner_en_marcha(s, usuaria_id, c)
                except presupuesto.CuentaCerrada:
                    continue
                except presupuesto.SinPresupuesto as e:
                    if e.motivo != "dia":
                        repo.guardada(s, candidatura_id)
        except Exception as e:  # noqa: BLE001 - una que falle no deja sin turno a las demás
            log.error("candidatura %s: sigue en espera (%s)", candidatura_id, type(e).__name__)
    return n


def preparar_guardada(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        _cargar(s, candidatura_id)   # 404 si no existe o es de otra
        c = repo.en_espera_para_preparar(s, candidatura_id)
        if c is None or c["espera"] != "guardada":
            raise ErrorCandidatura(409, "Esa candidatura no está guardada.")
        abierta = _poner_en_marcha(s, usuaria_id, c)
    if not abierta:   # fuera de la sesión: el cierre se queda guardado
        raise ErrorCandidatura(409, MOTIVO_NO_ABIERTA)
    return {"id": candidatura_id}


def preparar_guardadas(engine: Engine, usuaria_id: int) -> dict:
    """«Preparar las N» (RF-17.21): hasta donde llegue el margen."""
    with sesion_de(engine, usuaria_id) as s:
        ids = repo.guardadas(s)
    r = {"preparadas": 0, "cerradas": 0, "motivo": None, "vuelve": None}
    for candidatura_id in ids:
        with sesion_de(engine, usuaria_id) as s:
            c = repo.en_espera_para_preparar(s, candidatura_id)
            if c is None:
                continue
            try:
                r["preparadas" if _poner_en_marcha(s, usuaria_id, c) else "cerradas"] += 1
            except presupuesto.SinPresupuesto as e:
                r.update(motivo=e.motivo, vuelve=e.vuelve)
                break
    return r


def te_toca(engine: Engine, usuaria_id: int) -> int:
    with sesion_de(engine, usuaria_id) as s:
        return repo.te_toca(s)


def tablero(engine: Engine, usuaria_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        filas = repo.tablero(s)
    columnas = {e: [] for e in ESTADOS}
    for f in filas:
        columnas[f["estado"]].append({
            "id": f["id"], "oferta_id": f["oferta_id"], "titulo": f["titulo"], "empresa": f["empresa"],
            "estado": f["estado"], "preparacion": f["preparacion"], "espera": f["espera"],
            "motivo_cierre": f["motivo_cierre"],
            "actualizado_en": f["actualizado_en"],
            "te_toca_revisar": f["preparacion"] == "pendiente_de_ti"})
    return {"total": len(filas), "columnas": [{"estado": e, "candidaturas": columnas[e]} for e in ESTADOS]}


def detalle(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        f = repo.detalle(s, candidatura_id)
        if f is None:
            raise ErrorCandidatura(404, "No existe esa candidatura")
        eventos = repo.eventos(s, candidatura_id)
        releyendo = tareas.sin_terminar(s, "releer", candidatura_id)
        perfil = perfiles.por_version(s, f["perfil_version"]) if f.get("perfil_version") else None
        oferta = repo_ofertas.completas(s, [f["oferta_id"]]).get(f["oferta_id"])
        parcial = _texto_parcial(repo_ofertas.para_original(s, f["oferta_id"]))
        contacto, nombre = servicio_contacto.para_pdf(s)
        compuesta = _compuesta(s, f)
        nombre_en_pdf = {k: entidades.lleva_nombre(s, f[k]) for k in ("cv_contenido", "carta_contenido")}
    # RF-13.22: lo eliminatorio sale arriba y no se repite en «No consta en tu CV»; avisa y no frena.
    elim = (eliminatorios(oferta, (perfil or {}).get("datos"), (perfil or {}).get("cv_maestro") or "")
            if oferta else [])
    union = ("oferta_titulo", "oferta_empresa", "cv_base_nombre", "cv_base_desfasado", "cv_pdf",
             "carta_pdf", "lectura_ia", "preguntas_persona", "editada")
    maestro = (perfil or {}).get("cv_maestro") or ""
    return {**{k: v for k, v in f.items() if k not in union}, "desfasada": bool(f["desfasada"]),
            "respuestas_nuevas": bool(f["respuestas_nuevas"]),
            "eliminatorios": elim, "texto_parcial": parcial, "nombre_en_pdf": nombre_en_pdf,
            "como_lo_leeran": _como_lo_leeran(compuesta, f["oferta_titulo"], contacto, nombre,
                                              entidades.sin_numeros(maestro)),
            "releyendo": releyendo,
            "huecos": sin_eliminatorios(f.get("huecos") or [], elim),
            "oferta": {"id": f["oferta_id"], "titulo": f["oferta_titulo"], "empresa": f["oferta_empresa"]},
            "cv_base": ({"id": f["cv_base_id"], "nombre": f["cv_base_nombre"],
                         "desfasado": bool(f["cv_base_desfasado"])} if f["cv_base_id"] else None),
            "eventos": eventos}


def _fallos_del_pdf(f: dict, titulo: str | None, contacto, nombre) -> list[tuple[str, str, str]] | None:
    """Lo que dice el lector de programas del PDF que saldría hoy, del texto actual (RF-13.19). Sin modelo.
    None si aún no hay texto o no se pudo componer."""
    if f["preparacion"] not in ("lista", "pendiente_de_ti") or not (f["cv_contenido"] or "").strip():
        return None
    titulo = titulo or "oferta"
    linea = contacto.linea() or None
    try:
        fallos = [("cv", x.clave, x.mensaje) for x in leer_pdf(
            generar_pdf(f["cv_contenido"], f"CV · {titulo}", contacto=linea, nombre=nombre),
            f["cv_contenido"], contacto, nombre, "cv")]
        if (f["carta_contenido"] or "").strip():
            fallos += [("carta", x.clave, x.mensaje) for x in leer_pdf(
                generar_pdf(f["carta_contenido"], f"Carta de presentación · {titulo}", "carta",
                            contacto=linea, nombre=nombre),
                f["carta_contenido"], contacto, nombre, "carta") if x.clave != "sin_telefono"]
        return fallos
    except Exception as e:  # noqa: BLE001 - la línea es informativa: no tumba la pantalla
        log.warning("candidatura %s: no se pudo leer el PDF (%s)", f["id"], type(e).__name__)
        return None


def _como_lo_leeran(f: dict, titulo: str | None, contacto, nombre, maestro: str) -> dict | None:
    """«Cómo lo leerán» (RF-13.18): programas, IA y persona de selección, del texto final."""
    if f["preparacion"] not in ("lista", "pendiente_de_ti"):
        return None
    editada = bool(f["editada"])
    return {"programas": linea_programas(_fallos_del_pdf(f, titulo, contacto, nombre), editada),
            "ia": linea_ia(f["lectura_ia"] or [], [maestro], editada),
            "persona": linea_persona(f["preguntas_persona"] or [], editada)}


# --- edición -----------------------------------------------------------------------------------
def _avisos(s, c: dict, cv: str, carta: str) -> list[dict]:
    """Recalcula los avisos como el flujo y sin llamar al modelo: los errores de las herramientas de código
    (trazabilidad, rasgos personales, muletillas de IA, estructura del CV y ATS)
    y los problemas del juez cuya frase sigue en el texto (también los del documento que no se editó).
    Lo que ella escribe no tiene traza y sale como aviso para que lo revise (RF-3.8)."""
    perfil = perfiles.por_version(s, c["perfil_version"]) if c["perfil_version"] else None
    maestro = (perfil or {}).get("cv_maestro") or ""
    base = repo.contenido_cv_base(s, c["cv_base_id"])
    oferta = repo_ofertas.completas(s, [c["oferta_id"]]).get(c["oferta_id"])
    # La información que llevaba esta candidatura es una fuente más, como en el flujo (RF-10.15b).
    # Las mismas fuentes que al preparar (RF-13.19b): también sus respuestas y los resúmenes de sus otros CV.
    fuentes_cv = [x for x in (maestro_con_informacion(maestro, c.get("informacion"),
                                                      repo_entrevista.para_fuentes(s)), base,
                              *(perfiles.otros_resumenes(perfil) if perfil else [])) if x]
    fuentes_carta = [*fuentes_cv, *([texto_oferta(oferta)] if oferta else [])]
    errores_cv = [f"Formato del CV para ATS: {x}" for x in errores_ats(cv)]
    errores_cv += verificar_trazabilidad(cv, c["cv_traza"], fuentes_cv or [""])
    errores_cv += [f"Rasgo personal en el CV: {x}" for x in rasgos_personales(cv, de_ella=True)]
    errores_cv += errores_muletillas("cv", cv)
    errores_cv += [f"Estructura del CV: {x}" for x in validar_cv(cv, maestro or None)]
    # Como en el flujo: la carta puede citar el CV adaptado, y esa cita lleva a su línea en el maestro (D-331)
    traza_carta = citas_del_cv_adaptado(c["carta_traza"] or [], c["cv_traza"] or [], cv, fuentes_carta)
    errores_carta = verificar_trazabilidad(
        carta, traza_carta, fuentes_carta or [""], formulas_cortesia=FORMULAS_CORTESIA, por_frase=True)
    errores_carta += [f"Rasgo personal en la carta: {x}" for x in rasgos_personales(carta, de_ella=True)]
    errores_carta += errores_muletillas("carta", carta)
    de_la_oferta = aviso_de_oferta(oferta) if oferta else None
    avisos = [*([de_la_oferta] if de_la_oferta else []),
              *(aviso_de_error("cv", x, cv) for x in errores_cv),
              *(aviso_de_error("carta", x, carta) for x in errores_carta),
              *avisos_vigentes("cv", cv, c["problemas_juez"]),
              *avisos_vigentes("carta", carta, c["problemas_juez"])]
    unicos = {(a.documento, a.frase, a.mensaje): a for a in avisos}
    return [a.model_dump(mode="json") for a in unicos.values()]


def editar(engine: Engine, usuaria_id: int, candidatura_id: int, cv: str | None, carta: str | None) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _en_borrador(c)
        _preparada(c)
        cv_nuevo, del_cv = (c["cv_contenido"], []) if cv is None else neutralizar(cv)   # RF-15.47
        carta_nueva, de_carta = (c["carta_contenido"], []) if carta is None else neutralizar(carta)
        avisos = _avisos(s, c, cv_nuevo, carta_nueva)
        preparacion = "pendiente_de_ti" if hay_aviso_pendiente(avisos) else "lista"
        repo.guardar_edicion(s, candidatura_id, cv_nuevo, carta_nueva, avisos, preparacion)
    return {"id": candidatura_id, "avisos": avisos, "preparacion": preparacion,
            **({"nombre_cambiado": True} if del_cv or de_carta else {})}


# --- aprobar y transiciones --------------------------------------------------------------------
def aprobar(engine: Engine, usuaria_id: int, candidatura_id: int, diseno: str | None = None) -> dict:
    """Los avisos no bloquean: pulsar «Aprobar y descargar» cuenta como haberlos revisado (RF-3.8a).
    Primero se guarda la aprobación; después se reanuda el flujo (`entregar`) con el texto de la fila y se
    guardan los PDF. Si la reanudación falla, la aprobación sigue en pie y las descargas generan el PDF al
    momento (RF-4.3d)."""
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _en_borrador(c)
        _preparada(c)
        oferta = repo_ofertas.completas(s, [c["oferta_id"]]).get(c["oferta_id"])
        contacto, nombre = servicio_contacto.para_pdf(s)
        diseno = _diseno(s, usuaria_id, diseno)
        compuesta = _compuesta(s, c)
        lleva = entidades.lleva_nombre(s, c["cv_contenido"], c["carta_contenido"])
    _exigir_pdf_legible(engine, compuesta, oferta, contacto, nombre, diseno)   # RF-13.20: antes de aprobar
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _transicionar(s, usuaria_id, c, "aprobada")
        repo.aprobar(s, candidatura_id)
    if not lleva:   # RF-15.49: un PDF con un nombre no se guarda en claro; se compone al descargarlo
        _entregar(engine, usuaria_id, c, oferta, contacto, nombre, diseno)
    return {"id": candidatura_id, "estado": "aprobada"}


def _compuesta(s, c: dict) -> dict:
    """La candidatura como sale en sus PDF: con los nombres de entidad que ella pidió (RF-15.49)."""
    return {**c, **{k: entidades.con_nombres(s, c[k]) for k in ("cv_contenido", "carta_contenido")}}


def _titulo_oferta(oferta) -> str:
    return (oferta.titulo if oferta else None) or "oferta"


def _exigir_pdf_legible(engine: Engine, c: dict, oferta, contacto, nombre,
                        diseno: str = DISENO_POR_DEFECTO) -> None:
    """Compone los dos PDF como los compondrá `entregar` y los lee como un programa de selección. Un fallo
    grave no aprueba nada: responde con el motivo y avisa a la administradora (RF-13.20, S10)."""
    titulo = _titulo_oferta(oferta)
    linea = contacto.linea() or None
    try:
        servicio_pdf.exigir_legible(
            engine, generar_pdf(c["cv_contenido"], f"CV · {titulo}", contacto=linea, nombre=nombre,
                        diseno=diseno),
            c["cv_contenido"], contacto, nombre, "cv")
        if not (c["carta_contenido"] or "").strip():   # la oferta no pide carta (RF-13.12)
            return
        servicio_pdf.exigir_legible(
            engine, generar_pdf(c["carta_contenido"], f"Carta de presentación · {titulo}", "carta",
                                contacto=linea, nombre=nombre, diseno=diseno),
            c["carta_contenido"], contacto, nombre, "carta")
    except servicio_pdf.PdfIlegible as e:
        raise ErrorCandidatura(409, e.motivo) from e


def _entregar(engine: Engine, usuaria_id: int, c: dict, oferta, contacto, nombre,
              diseno: str = DISENO_POR_DEFECTO) -> None:
    """Reanuda con el texto de la fila (lo que la usuaria aprobó) y guarda los PDF. Nunca rompe la
    aprobación; en el log solo quedan el paso y el tipo del error, sin texto."""
    cid = c["id"]
    try:
        textos = {"cv_contenido": c["cv_contenido"], "carta_contenido": c["carta_contenido"]}
        estado = {**textos, "oferta": oferta.model_dump(mode="json") if oferta else {},
                  "en_pausa": "entregar", "contacto": contacto.linea() or None, "nombre_usuaria": nombre,
                  "diseno": diseno}
        r = crear_flujo("candidatura").reanudar(textos, estado=estado)
        with sesion_de(engine, usuaria_id) as s:
            repo.guardar_pdfs(s, cid, r["cv_pdf"], r["carta_pdf"])
    except Exception as e:  # noqa: BLE001 - la aprobación ya está guardada
        paso = getattr(e, "paso", "entregar")
        causa = getattr(e, "causa", e)
        log.warning("candidatura %s: falló la entrega en el paso %s (%s); los PDF se generan al descargar",
                    cid, paso, type(causa).__name__)


def reintentar(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict:
    """Vuelve a lanzar la preparación de esta misma candidatura, con el mismo tope de coste (RF-3.8e).
    Vale cuando la preparación ha fallado y, en un borrador, cuando se preparó con una versión anterior
    del perfil (RF-5.1f): se rehace con la vigente y se pierde lo que ella hubiera editado."""
    a = ajustes()
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        if c["preparacion"] != "error" and not _borrador_desfasado(s, c) and not _con_respuestas_nuevas(s, c):
            raise ErrorCandidatura(409, "Solo se puede volver a preparar cuando la preparación ha fallado, "
                                        "el borrador es de una versión anterior de tu perfil o tienes "
                                        "respuestas nuevas de tu entrevista.")
        if tareas.sin_terminar(s, "candidatura", candidatura_id):
            raise ErrorCandidatura(409, "Ya se está preparando.")
        repo.reiniciar_preparacion(s, candidatura_id)
        tarea = presupuesto.encolar(s, usuaria_id, "candidatura", candidatura_id, a.tope_coste_candidatura,
                               a.tope_reintentos_tarea)
    return {"id": candidatura_id, "tarea_id": tarea}


def releer(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict:
    """«Volver a leer» (D-314): la lectura de la IA y de la persona sobre el texto editado, solo al pulsarlo
    y dentro del tope diario."""
    a = ajustes()
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _en_borrador(c)
        _preparada(c)
        if not c["editada"]:
            raise ErrorCandidatura(409, "No has cambiado nada desde la última lectura.")
        if tareas.sin_terminar(s, "releer", candidatura_id):
            raise ErrorCandidatura(409, "Ya se está volviendo a leer.")
        tarea = presupuesto.encolar(s, usuaria_id, "releer", candidatura_id, a.tope_coste_releer,
                                    a.tope_reintentos_tarea)
    return {"id": candidatura_id, "tarea_id": tarea}


def borrar(engine: Engine, usuaria_id: int, candidatura_id: int) -> None:
    """RF-15.14: borra la candidatura con sus eventos y sus tareas. Sin deshacer."""
    with sesion_de(engine, usuaria_id) as s:
        _cargar(s, candidatura_id)   # 404 si no existe o es de otra
        s.execute(text("delete from tareas where tipo = 'candidatura' and entidad_id = :i"),
                  {"i": candidatura_id})
        s.execute(text("delete from candidaturas where id = :i"), {"i": candidatura_id})


def marcar_enviada(engine: Engine, usuaria_id: int, candidatura_id: int, fecha: date | None,
                   canal: str | None, canal_otro: str | None) -> dict:
    """Sin fecha, la de hoy; el canal es opcional (RF-3.8b)."""
    fecha = fecha or date.today()
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _transicionar(s, usuaria_id, c, "enviada", fecha=fecha, canal=canal, canal_otro=canal_otro)
        repo.marcar_enviada(s, candidatura_id, fecha, canal, canal_otro)
    return {"id": candidatura_id, "estado": "enviada"}


def pasar_a_entrevista(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _transicionar(s, usuaria_id, c, "entrevista")
        repo.cambiar_estado(s, candidatura_id, "entrevista")
    return {"id": candidatura_id, "estado": "entrevista"}


def cerrar(engine: Engine, usuaria_id: int, candidatura_id: int, motivo: str) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        c = _cargar(s, candidatura_id)
        _transicionar(s, usuaria_id, c, "cerrada", motivo=motivo)
        repo.cambiar_estado(s, candidatura_id, "cerrada", motivo)
    return {"id": candidatura_id, "estado": "cerrada", "motivo_cierre": motivo}


# --- descargas ---------------------------------------------------------------------------------
def _aprobada(s, c: dict) -> bool:
    return c["estado"] in ("aprobada", "enviada", "entrevista") or (
        c["estado"] == "cerrada" and repo.fue_aprobada(s, c["id"]))


def pdfs_sin_guardar(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict[str, bytes]:
    """Los PDF de una aprobada que no los tiene guardados, compuestos ahora (RF-10.19e): {«cv_pdf»: …}."""
    with sesion_de(engine, usuaria_id) as s:
        c = repo.detalle(s, candidatura_id)
        if c is None or not _aprobada(s, c):
            return {}
    return {f"{cual}_pdf": documento_pdf(engine, usuaria_id, candidatura_id, cual)
            for cual in ("cv", "carta")
            if c[f"{cual}_pdf"] is None and (c[f"{cual}_contenido"] or "").strip()}


def pdfs_en_el_ultimo_diseno(engine: Engine, usuaria_id: int, candidatura_id: int) -> dict[str, bytes]:
    """Los PDF de una aprobada compuestos ahora con el último diseño que eligió, para «Descargar mis datos».
    Lo guardado al aprobar no se toca y la copia de lo enviado a una empresa (`envios`) no cambia nunca."""
    with sesion_de(engine, usuaria_id) as s:
        c = repo.detalle(s, candidatura_id)
        if c is None or not _aprobada(s, c):
            return {}
        elegido = _diseno(s, usuaria_id, None)
        contacto, nombre = servicio_contacto.para_pdf(s)
        c = _compuesta(s, c)
    return {f"{cual}_pdf": generar_pdf(
                c[f"{cual}_contenido"],
                f"{'CV' if cual == 'cv' else 'Carta de presentación'} · {c['oferta_titulo'] or 'oferta'}",
                cual, contacto=contacto.linea() or None, nombre=nombre, diseno=elegido)
            for cual in ("cv", "carta") if (c[f"{cual}_contenido"] or "").strip()}


def documento_pdf(engine: Engine, usuaria_id: int, candidatura_id: int, cual: str,
                  diseno: str | None = None) -> bytes:
    """PDF del CV adaptado o de la carta. Solo desde que se aprobó (RF-3.8c). Con `diseno` se compone ahora
    en ese diseño (y Horma lo recuerda); sin él, el guardado al aprobar o, si falta, el último elegido."""
    with sesion_de(engine, usuaria_id) as s:
        c = repo.detalle(s, candidatura_id)
        if c is None:
            raise ErrorCandidatura(404, "No existe esa candidatura")
        aprobada = _aprobada(s, c)
        guardado = repo.pdf_guardado(s, candidatura_id, cual) if aprobada and diseno is None else None
        contacto, nombre = servicio_contacto.para_pdf(s)
        elegido = _diseno(s, usuaria_id, diseno)
        c = _compuesta(s, c)
    if not aprobada:
        raise ErrorCandidatura(403, "Los PDF se pueden descargar cuando apruebas la candidatura.")
    if guardado is not None:
        return guardado
    texto = c["cv_contenido"] if cual == "cv" else c["carta_contenido"]
    titulo = f"{'CV' if cual == 'cv' else 'Carta de presentación'} · {c['oferta_titulo'] or 'oferta'}"
    return generar_pdf(texto, titulo, "cv" if cual == "cv" else "carta", contacto=contacto.linea() or None,
                       nombre=nombre, diseno=elegido)


def vista_previa(engine: Engine, usuaria_id: int, candidatura_id: int, cual: str,
                 diseno: str | None) -> bytes:
    """El PDF de hoy con el diseño pedido, para verlo antes de aprobar (RF-13.26c, D-302). No aprueba, no
    guarda el PDF ni recuerda el diseño, y no llama al modelo."""
    canonico = elegir(diseno) if diseno else None
    if diseno and canonico is None:
        raise ErrorCandidatura(422, "Ese diseño o ese color no existe.")
    with sesion_de(engine, usuaria_id) as s:
        c = repo.detalle(s, candidatura_id)
        if c is None:
            raise ErrorCandidatura(404, "No existe esa candidatura")
        _preparada(c)
        contacto, nombre = servicio_contacto.para_pdf(s)
        c = _compuesta(s, c)
        canonico = canonico or elegir(perfiles.diseno_pdf(s)) or DISENO_POR_DEFECTO
    texto = c["cv_contenido"] if cual == "cv" else c["carta_contenido"]
    if not (texto or "").strip():
        raise ErrorCandidatura(404, "Esta candidatura no tiene carta.")
    titulo = f"{'CV' if cual == 'cv' else 'Carta de presentación'} · {c['oferta_titulo'] or 'oferta'}"
    return generar_pdf(texto, titulo, cual, contacto=contacto.linea() or None, nombre=nombre, diseno=canonico)


def _slug(texto: str | None, maximo: int = 40) -> str:
    plano = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plano.lower()).strip("-")[:maximo].strip("-")


def nombre_descarga(engine: Engine, usuaria_id: int, candidatura_id: int, cual: str) -> str:
    """Nombre del PDF al descargarlo (RF-10.4e): tipo, nombre de la usuaria, puesto y empresa, separados
    por «_» («cv_ana-prueba_data-analyst_empresa-ejemplo.pdf»). Así la persona que selecciona la
    encuentra por su nombre y ella ve al final para qué puesto y empresa es. Lo que falte no sale."""
    with sesion_de(engine, usuaria_id) as s:
        c = repo.detalle(s, candidatura_id)
        perfil = perfiles.vigente(s)
    if c is None:
        raise ErrorCandidatura(404, "No existe esa candidatura")
    nombre = ((perfil or {}).get("datos") or {}).get("nombre")
    partes = [cual, _slug(nombre), _slug(c["oferta_titulo"]), _slug(c["oferta_empresa"])]
    return "_".join(p for p in partes if p) + ".pdf"
