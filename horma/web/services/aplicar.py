"""Los pasos de un envío (spec 011, bloque D: RF-11.11 a 11.16b). Su estado vive solo en la fila de `envios`
(D-004): cada paso la lee, avanza y la guarda, y lanzarlo dos veces no repite nada.

`preparar` corre en la cola (lleva la única llamada al modelo): `cargar` → `ejecutar` → `guardar`. `enviar` lo
lanza el programador del worker, con un cerrojo por envío."""
import logging
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.config import ajustes
from horma.flows import aplicar as flujo_aplicar
from horma.llm.proveedor import Proveedor
from horma.schemas.envio import Formulario, Pausa, Respuesta, transicion_envio
from horma.tools import eliminatorios as elim
from horma.tools import sigue_abierta
from horma.tools.generar_pdf import DISENO_POR_DEFECTO, elegir, generar_pdf
from horma.tools.horario_tanda import local
from horma.tools.leer_pdf import fallos_graves, leer_pdf
from horma.tools.puerta_envio import Freno, Puerta, puerta
from horma.tools.responder_formulario import Datos
from horma.web import entidades, legal
from horma.web.canales.base import Canal, Captcha, FalloDeRed
from horma.web.canales.mentira import CanalDeMentira
from horma.web.canales.navegador import CanalNavegador
from horma.web.cifrado import descifrar
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import entrevista as repo_entrevista
from horma.web.repositories import envios as repo
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import perfiles, tareas
from horma.web.services import envios as servicio_envios
from horma.web.services import portales, presupuesto

log = logging.getLogger("horma.envios")
CERROJO = 1800120
SIN_RED = "El portal no respondió. No se ha enviado nada."
SIN_PREPARAR = "No se ha podido preparar este envío."
CAPTCHA = "El portal pide un captcha: este envío lo haces tú."
SIN_SOPORTE = "El formulario pide algo que Horma no sabe rellenar: este envío lo haces tú."


class Parado(Exception):
    """Lo paró ella o el apagado general justo antes de pulsar."""


def canal(engine: Engine, usuaria_id: int, envio_id: int) -> Canal:
    """Con clave de envío hay contenedor de navegador; sin ella, el portal de mentira se lee sin red."""
    if ajustes().horma_clave_envio:
        return CanalNavegador(engine, usuaria_id, envio_id)
    return CanalDeMentira()


def _portal_del_envio(envio: dict) -> str:
    """El portal que quedó anotado en el envío (RF-11.41); sin anotar o desconocido, el de mentira."""
    return envio.get("portal") if envio.get("portal") in portales.COPIAS else portales.MENTIRA


def _portal_de_la_oferta(engine: Engine, estado: dict) -> str:
    """Por la dirección y por la fuente que leyó la oferta (RF-11.41b). `fuentes` solo la lee el sistema."""
    with sesion_sistema(engine) as s:
        conector = repo_ofertas.conector_de(s, estado["candidatura"]["oferta_id"])
    return portales.portal_de(estado["url"] or str(estado["oferta"].url or ""), conector)


def _apagado(engine: Engine) -> bool:
    with sesion_sistema(engine) as s:
        return repo.apagado_general(s)


def _pausa(campo: str, texto: str, motivo: str) -> dict:
    return Pausa(campo=campo, etiqueta=texto, motivo=motivo).model_dump()


def _cambiar(s: Session, envio: dict, estado: str, **campos) -> None:
    if envio["estado"] != estado:
        transicion_envio(envio["estado"], estado)
    repo.actualizar(s, envio["id"], estado=estado, **campos)
    if estado in ("enviada", "sin_confirmar", "fallida", "cancelada", "enviala_tu"):
        repo.borrar_datos_de(s, envio["id"])   # lo de un solo uso, salga como salga (RF-11.9)
    envio["estado"] = estado


# --- encolar y encadenar ------------------------------------------------------------------------------------
def encolar(s: Session, usuaria_id: int, envio_id: int) -> None:
    """Una sola tarea viva por envío. Sin presupuesto hoy, lo vuelve a intentar el programador."""
    if tareas.pendiente(s, "envio", envio_id):
        return
    try:
        presupuesto.encolar(s, usuaria_id, "envio", envio_id, ajustes().tope_coste_envio,
                            ajustes().tope_reintentos_tarea)
    except presupuesto.SinPresupuesto:
        pass


def tras_candidatura(s: Session, usuaria_id: int, candidatura_id: int) -> None:
    """El envío nace con «Envíala por mí» o la regla y sigue cuando su CV y su carta están (RF-11.11)."""
    if (envio_id := repo.por_preparar_de(s, candidatura_id)) is not None:
        encolar(s, usuaria_id, envio_id)


# --- preparar -----------------------------------------------------------------------------------------------
def cargar(s: Session, envio_id: int) -> dict:
    """Lo que hace falta de la base, con la sesión de su dueña. `omitir`: no toca prepararlo ahora."""
    envio = repo.envio(s, envio_id)
    if envio is None:
        raise ValueError(f"no existe el envío {envio_id} en tu cuenta")
    c = repo.candidatura_de(s, envio_id)
    if envio["estado"] != "preparando" or c["preparacion"] in ("en_curso", "en_espera"):
        return {"omitir": True}
    oferta = repo_ofertas.completas(s, [c["oferta_id"]])[c["oferta_id"]]
    perfil = perfiles.por_version(s, c["perfil_version"]) if c["perfil_version"] else perfiles.vigente(s)
    perfil = perfil or {}
    regla = repo.ver(s) or {}
    contacto = repo_contacto.ver(s)
    direccion = repo.direccion(s)
    vigencia = repo_ofertas.vigencia_para_redactar(s, c["oferta_id"])
    return {
        "omitir": False, "envio": envio, "candidatura": c, "oferta": oferta, "contacto": contacto,
        # RF-15.49: los textos como salen en el PDF, y cuál lleva un nombre (su copia va cifrada).
        "compuesta": {k: entidades.con_nombres(s, c[k]) for k in ("cv_contenido", "carta_contenido")},
        "lleva_nombre": {k: entidades.lleva_nombre(s, c[f"{k}_contenido"]) for k in ("cv", "carta")},
        "titulo": oferta.titulo or "oferta", "cv_maestro": perfil.get("cv_maestro") or "",
        "diseno": elegir(perfiles.diseno_pdf(s)) or DISENO_POR_DEFECTO,
        "cerrada": bool(vigencia["cerrada"]), "url": vigencia["url"],
        "eliminatorios": [e["requisito"] for e in elim.eliminatorios(
            oferta, perfil.get("datos"), perfil.get("cv_maestro") or "")],
        "regla": regla,
        "consentido": repo.consentido(s, "envio", legal.VERSION_ENVIO),
        "datos": Datos(
            contacto=contacto,
            direccion=f"{direccion}@{ajustes().horma_dominio_correo}" if direccion else None,
            permiso=regla.get("permiso_trabajo") or {},
            datos={t: descifrar(v) for t, v in repo.datos_de(s, envio_id).items()},
            guardadas=repo_entrevista.respuestas(s),
            reutilizar=regla.get("reutilizar") or []),
    }


def cumple_regla(engine: Engine, usuaria_id: int, estado: dict) -> bool:
    oferta_id = estado["candidatura"]["oferta_id"]
    entran = servicio_envios.que_entraria(engine, usuaria_id, solo=oferta_id)
    return any(o["id"] == oferta_id for o in entran)


def _pdfs(estado: dict) -> tuple[str, bytes | None, bytes | None]:
    """Los dos PDF como saldrían y si un programa de selección los lee (RF-11.12, punto 3)."""
    c, contacto = estado["candidatura"], estado["contacto"]
    if c["estado"] == "aprobada" and c["cv_pdf"]:   # los que ella aprobó ya pasaron la lectura
        return "comprobado", bytes(c["cv_pdf"]), bytes(c["carta_pdf"]) if c["carta_pdf"] else None
    linea = contacto.linea() or None
    textos = estado["compuesta"]
    documentos = [("cv", textos["cv_contenido"], f"CV · {estado['titulo']}")]
    if (textos["carta_contenido"] or "").strip():
        documentos.append(("carta", textos["carta_contenido"], f"Carta de presentación · {estado['titulo']}"))
    hechos: dict[str, bytes] = {}
    resultado = "comprobado"
    try:
        for tipo, texto, titulo in documentos:
            extra = ("carta",) if tipo == "carta" else ()
            hechos[tipo] = generar_pdf(texto, titulo, *extra, contacto=linea, nombre=contacto.nombre,
                                       diseno=estado["diseno"])
            try:
                if fallos_graves(leer_pdf(hechos[tipo], texto, contacto, contacto.nombre, tipo)):
                    resultado = "ilegible"
            except Exception as e:  # noqa: BLE001 - sin comprobar: bloquea solo el modo real
                log.warning("envío: no se pudo leer el PDF (%s)", type(e).__name__)
                resultado = "sin_comprobar" if resultado == "comprobado" else resultado
    except Exception as e:  # noqa: BLE001
        log.warning("envío: no se pudo componer el PDF (%s)", type(e).__name__)
        resultado = "ilegible"
    return resultado, hechos.get("cv"), hechos.get("carta")


def _leer_formulario(por: Canal, portal: str) -> Formulario | None:
    """Con un solo reintento antes de enviar (RF-11.14); None si el portal no responde."""
    for _ in range(2):
        try:
            return por.leer_formulario(portales.url_del(portal))
        except FalloDeRed:
            continue
    return None


def ejecutar(estado: dict, proveedor: Proveedor | None = None, por: Canal | None = None) -> dict:
    """Fuera de la base: «¿sigue abierta?», los PDF, el formulario y sus respuestas."""
    if estado["omitir"]:
        return estado
    c = estado["candidatura"]
    if c["preparacion"] == "error" or c["estado"] in ("enviada", "entrevista", "cerrada"):
        return estado
    if estado["cerrada"] or (estado["url"] and sigue_abierta.motivo_cierre(estado["url"])):
        return {**estado, "cerrada": True}
    pdf, cv, carta = _pdfs(estado)
    estado = {**estado, "pdf": pdf, "cv_pdf": cv, "carta_pdf": carta}
    formulario = _leer_formulario(por or CanalDeMentira(), estado.get("portal", portales.MENTIRA))
    if formulario is None:
        return {**estado, "sin_red": True}
    if formulario.captcha:
        return {**estado, "captcha": True}
    if formulario.sin_soporte:
        return {**estado, "sin_soporte": True}
    estado["datos"].documentos = {k: f"{k}.pdf" for k, v in (("cv", cv), ("carta", carta)) if v}
    if carta:   # la misma carta, para un portal que la pide escrita (RF-11.39)
        estado["datos"].documentos["carta_texto"] = c["carta_contenido"].strip()
    hechas = [Respuesta.model_validate(r) for r in estado["envio"]["respuestas"] if r["origen"] == "tuya"]
    salida = flujo_aplicar.crear(proveedor=proveedor).run(
        {"formulario": formulario, "datos": estado["datos"], "cv": estado["cv_maestro"], "hechas": hechas})
    return {**estado, "formulario": formulario,
            "respuestas": salida["respuestas"], "pausas": salida["pausas"]}


def _puerta(s: Session, envio: dict, *, estado: dict, enviados_hoy: int) -> list[Freno]:
    regla = estado["regla"]
    por_regla = envio["origen"] == "regla"
    portal = repo.portales(s).get(estado.get("portal", portales.MENTIRA), {})
    oferta = estado["oferta"]
    return puerta(Puerta(
        origen=envio["origen"], modo=envio["modo"], cumple_regla=estado.get("cumple_regla", True),
        candidatura_lista=estado["candidatura"]["preparacion"] == "lista",
        pdf=estado["pdf"] or "sin_comprobar", eliminatorios=tuple(estado["eliminatorios"]),
        sin_responder=tuple(estado["sin_responder"]),
        instrucciones_o_fraude=bool(oferta.instrucciones_embebidas
                                    or (oferta.auditoria and oferta.auditoria.fraude)),
        abierta=not estado["cerrada"], portal_admitido=portal.get("admitido", False),
        portal_en_pausa=portal.get("en_pausa", False), enviados_hoy=enviados_hoy,
        tope_diario=regla.get("tope_diario", 3), presupuesto_ok=True,
        encendido=not por_regla or bool(regla.get("activo") and not regla.get("pausado")),
        consentimiento=estado["consentido"]))


def guardar(s: Session, usuaria_id: int, estado: dict) -> None:
    """Deja lo preparado en la fila y decide: tanda, «Pendientes de ti» o «Envíala tú»."""
    if estado["omitir"]:
        return
    envio = repo.envio(s, estado["envio"]["id"])
    if envio is None or envio["estado"] != "preparando":   # lo paró mientras se preparaba
        return
    c = estado["candidatura"]
    comunes = {"coste": repo.coste_de(s, envio["id"]), "portal": estado.get("portal", portales.MENTIRA)}
    if c["estado"] in ("enviada", "entrevista", "cerrada"):
        return _cambiar(s, envio, "cancelada", motivo="La candidatura ya no está por enviar.", **comunes)
    if c["preparacion"] == "error":
        return _cambiar(s, envio, "pendiente_de_ti", pendientes=[_pausa(
            "puerta_2", "No se pudieron preparar el CV y la carta.", "aviso")], **comunes)
    if estado["cerrada"]:
        return _cambiar(s, envio, "enviala_tu", motivo="La oferta ya no está abierta.", pendientes=[],
                        **comunes)
    comunes |= {"pdf": estado["pdf"],
                **{f"{k}_pdf": entidades.proteger(estado[f"{k}_pdf"], estado["lleva_nombre"][k])
                   for k in ("cv", "carta")},
                "preparado_en": repo.hora_de_la_base(s)}
    if estado.get("captcha"):
        return _cambiar(s, envio, "enviala_tu", motivo=CAPTCHA, pendientes=[], **comunes)
    if estado.get("sin_soporte"):
        return _cambiar(s, envio, "enviala_tu", motivo=SIN_SOPORTE, pendientes=[], **comunes)
    if estado.get("sin_red"):
        return _cambiar(s, envio, "pendiente_de_ti", pendientes=[_pausa("red", SIN_RED, "aviso")], **comunes)

    # Los datos de RF-11.9 no se copian en claro a la fila: se vuelven a descifrar al enviar.
    etiquetas = {x.id: x.etiqueta for x in estado["formulario"].campos}
    for r in estado["respuestas"]:   # en un formulario, el texto neutro y sin número (RF-15.49)
        if isinstance(r.valor, str):
            r.valor = entidades.sin_numeros(r.valor)
    respuestas = [{**r.model_dump(), "etiqueta": etiquetas.get(r.campo),
                   "valor": None if r.origen == "datos" else r.valor} for r in estado["respuestas"]]
    pausas = [p.model_dump() for p in estado["pausas"]]
    frenos = _puerta(s, envio, estado={**estado, "sin_responder": [p["etiqueta"] for p in pausas]},
                     enviados_hoy=0)   # el tope se mira al salir, no al entrar en la tanda
    comunes |= {"respuestas": respuestas,
                "enlace_politica": next((x.enlace for x in estado["formulario"].campos if x.enlace), None)}
    if fuera := next((f for f in frenos if f.destino == "enviala_tu"), None):
        return _cambiar(s, envio, "enviala_tu", motivo=fuera.texto, pendientes=[], **comunes)
    pausas += [_pausa(f"puerta_{f.condicion}", f.texto, f.motivo) for f in frenos
               if f.destino == "pendiente_de_ti" and f.condicion != 5]
    _cambiar(s, envio, "pendiente_de_ti" if pausas else "en_tanda", pendientes=pausas, motivo=None, **comunes)


def preparar(engine: Engine, usuaria_id: int, envio_id: int, proveedor: Proveedor | None = None) -> None:
    """Los tres tiempos de la cola, seguidos."""
    with sesion_de(engine, usuaria_id) as s:
        estado = cargar(s, envio_id)
    if not estado["omitir"] and estado["envio"]["origen"] == "regla":
        estado["cumple_regla"] = cumple_regla(engine, usuaria_id, estado)
    if not estado["omitir"]:
        estado["portal"] = _portal_de_la_oferta(engine, estado)
    estado = ejecutar(estado, proveedor, canal(engine, usuaria_id, envio_id))
    with sesion_de(engine, usuaria_id) as s:
        guardar(s, usuaria_id, estado)


def no_preparado(s: Session, envio_id: int) -> None:
    """La tarea agotó sus reintentos."""
    envio = repo.envio(s, envio_id)
    if envio and envio["estado"] == "preparando":
        _cambiar(s, envio, "pendiente_de_ti", pendientes=[_pausa("tarea", SIN_PREPARAR, "aviso")])


# --- enviar -------------------------------------------------------------------------------------------------
@contextmanager
def _cerrojo(engine: Engine, envio_id: int):
    """Uno por envío, en una conexión propia: si el `worker` muere, Postgres lo suelta."""
    clave = {"k": CERROJO, "i": envio_id}
    with engine.connect() as c:
        libre = c.execute(text("select pg_try_advisory_lock(:k, :i)"), clave).scalar_one()
        try:
            yield libre
        finally:
            if libre:
                c.execute(text("select pg_advisory_unlock(:k, :i)"), clave)
            c.commit()


def enviar(engine: Engine, usuaria_id: int, envio_id: int) -> str | None:
    """De la tanda al portal. Devuelve el estado en que queda; None si otro lo tiene entre manos."""
    with _cerrojo(engine, envio_id) as libre:
        return _enviar(engine, usuaria_id, envio_id) if libre else None


def _enviar(engine: Engine, usuaria_id: int, envio_id: int) -> str | None:
    with sesion_de(engine, usuaria_id) as s:
        envio = repo.envio(s, envio_id)
        if envio is None:
            return None
        if envio["estado"] == "enviando":   # quien lo enviaba murió: no se sabe si salió, no se repite
            _cambiar(s, envio, "sin_confirmar", motivo="Horma se paró al enviarla.")
        if envio["estado"] != "en_tanda":
            return envio["estado"]
        listo = _listo(s, envio)
        portal = _portal_del_envio(envio)
    if isinstance(listo, str):
        return listo
    respuestas, ficheros = listo
    pulsado = False

    def al_pulsar() -> None:
        nonlocal pulsado
        apagado = _apagado(engine)
        with sesion_de(engine, usuaria_id) as s:
            fila = repo.envio(s, envio_id)
            if apagado or fila["estado"] != "en_tanda":   # no se pulsa (RF-11.22b)
                raise Parado
            _cambiar(s, fila, "enviando", enviado_en=datetime.now(UTC))
        pulsado = True

    por, captura, motivo, destino = canal(engine, usuaria_id, envio_id), None, None, None
    for intento in (1, 2):
        try:
            url = portales.url_del(portal)
            formulario = por.leer_formulario(url)
            if formulario.captcha:
                destino, motivo = "enviala_tu", CAPTCHA
                break
            if formulario.sin_soporte:
                destino, motivo = "enviala_tu", SIN_SOPORTE
                break
            if _faltan(formulario, respuestas):
                destino = "preparando"   # el formulario ha cambiado: se vuelve a rellenar
                break
            captura = por.confirmar(por.enviar(url, formulario, respuestas, ficheros, al_pulsar))
            destino = "enviada" if captura else "sin_confirmar"
            break
        except Captcha:
            destino, motivo = "enviala_tu", CAPTCHA
            break
        except Parado:
            with sesion_de(engine, usuaria_id) as s:
                return repo.envio(s, envio_id)["estado"]
        except FalloDeRed:
            if pulsado:   # dudoso: sin reintento (RF-11.14)
                destino, motivo = "sin_confirmar", "Se cortó al enviarla: compruébalo en la empresa."
                break
            if intento == 2:
                destino = "pendiente_de_ti"

    with sesion_de(engine, usuaria_id) as s:
        fila = repo.envio(s, envio_id)
        if fila["estado"] not in ("en_tanda", "enviando"):   # lo paró entretanto
            return fila["estado"]
        extra = {"pendientes": [_pausa("red", SIN_RED, "aviso")]} if destino == "pendiente_de_ti" else {}
        _cambiar(s, fila, destino, motivo=motivo, captura=captura, **extra)
    if destino in ("enviada", "sin_confirmar", "pendiente_de_ti"):   # RF-11.23: dos fallos seguidos, pausa
        portales.resultado(engine, portal, bien=destino == "enviada")
    return destino


def _faltan(formulario: Formulario, respuestas: list[Respuesta]) -> bool:
    respondidos = {r.campo for r in respuestas if r.valor}
    return any(c.obligatorio and c.id not in respondidos for c in formulario.campos)


def _listo(s: Session, envio: dict) -> str | tuple[list[Respuesta], dict[str, bytes]]:
    """La puerta otra vez, justo antes de salir. Un texto: no sale ahora y ese es su estado."""
    c = repo.candidatura_de(s, envio["id"])
    if c["estado"] in ("enviada", "entrevista", "cerrada"):
        _cambiar(s, envio, "cancelada", motivo="La candidatura ya no está por enviar.")
        return "cancelada"
    if not envio["cv_pdf"] or c["actualizado_en"] > envio["preparado_en"]:
        _cambiar(s, envio, "preparando")   # no salen textos que ella cambió después
        return "preparando"
    regla = repo.ver(s) or {}
    vigencia = repo_ofertas.vigencia_para_redactar(s, c["oferta_id"])
    cerrada = bool(vigencia["cerrada"]) or bool(
        vigencia["url"] and sigue_abierta.motivo_cierre(vigencia["url"]))
    oferta = repo_ofertas.completas(s, [c["oferta_id"]])[c["oferta_id"]]
    frenos = _puerta(
        s, envio, enviados_hoy=repo.enviados_hoy(s, regla.get("huso") or "Europe/Madrid"),
        estado={"regla": regla, "oferta": oferta, "candidatura": c, "pdf": envio["pdf"], "cerrada": cerrada,
                "eliminatorios": [], "sin_responder": [],   # ya se miraron al entrar en la tanda
                "consentido": repo.consentido(s, "envio", legal.VERSION_ENVIO)})
    if fuera := next((f for f in frenos if f.destino == "enviala_tu"), None):
        _cambiar(s, envio, "enviala_tu", motivo=fuera.texto)
        return "enviala_tu"
    if parados := [f for f in frenos if f.destino == "pendiente_de_ti"]:
        _cambiar(s, envio, "pendiente_de_ti",
                 pendientes=[_pausa(f"puerta_{f.condicion}", f.texto, f.motivo) for f in parados])
        return "pendiente_de_ti"
    if frenos:
        return "en_tanda"   # tope o envío apagado: espera su momento
    return para_enviar(s, envio)


def para_enviar(s: Session, envio: dict) -> tuple[list[Respuesta], dict[str, bytes]]:
    """Lo que se escribe en el formulario, con los datos de RF-11.9 descifrados solo en memoria."""
    datos = {t: descifrar(v) for t, v in repo.datos_de(s, envio["id"]).items()}
    respuestas = [Respuesta.model_validate(r) for r in envio["respuestas"]]
    respuestas = [r.model_copy(update={"valor": datos.get(r.dato)}) if r.origen == "datos" else r
                  for r in respuestas]
    ficheros = {k: entidades.abrir(v)
                for k, v in (("cv", envio["cv_pdf"]), ("carta", envio["carta_pdf"])) if v}
    return respuestas, ficheros


# --- registro -----------------------------------------------------------------------------------------------
DOCUMENTOS = {"cv": "cv_pdf", "carta": "carta_pdf", "captura": "captura"}


def registro(engine: Engine, usuaria_id: int) -> list[dict]:
    """Cada envío con lo que salió (o va a salir) y de dónde sale cada respuesta (RF-11.13)."""
    with sesion_de(engine, usuaria_id) as s:
        filas = repo.registro(s)
    for f in filas:
        f["coste"] = float(f["coste"])
        tiene = {k: f.pop(f"tiene_{k}") for k in DOCUMENTOS}
        f["documentos"] = [k for k, v in tiene.items() if v]
    return filas


def documento(engine: Engine, usuaria_id: int, envio_id: int, cual: str) -> bytes | None:
    with sesion_de(engine, usuaria_id) as s:
        return entidades.abrir(repo.fichero(s, envio_id, DOCUMENTOS[cual]))


# --- programador --------------------------------------------------------------------------------------------
def avanzar(engine: Engine, ahora: datetime | None = None) -> None:
    """Lo que no espera a nadie: encola lo que se puede preparar, envía lo que está en la tanda de hoy
    (RF-11.21) y retoma lo parado por un aviso que ella ya arregló (RF-11.10)."""
    ahora = ahora or datetime.now(UTC)
    with sesion_sistema(engine) as s:
        filas = repo.por_avanzar(s)
    for f in filas:
        try:
            _avanzar_uno(engine, f["usuaria_id"], f["id"], f["estado"], ahora)
        except Exception as e:  # noqa: BLE001 - un envío que falla no para a los demás
            log.error("envío %s no avanzado (%s)", f["id"], type(e).__name__)


def _en_la_tanda_de_hoy(engine: Engine, usuaria_id: int, envio_id: int, ahora: datetime) -> bool:
    if _apagado(engine):
        return False
    with sesion_de(engine, usuaria_id) as s:
        envio = repo.envio(s, envio_id)
        huso = (repo.ver(s) or {}).get("huso") or "Europe/Madrid"
    return envio["tanda_fecha"] == local(ahora, huso).date()


def _avanzar_uno(engine: Engine, usuaria_id: int, envio_id: int, estado: str, ahora: datetime) -> None:
    if estado == "enviando" or (estado == "en_tanda"
                                and _en_la_tanda_de_hoy(engine, usuaria_id, envio_id, ahora)):
        enviar(engine, usuaria_id, envio_id)
        return
    if estado == "en_tanda":
        return
    with sesion_de(engine, usuaria_id) as s:
        envio = repo.envio(s, envio_id)
        c = repo.candidatura_de(s, envio_id)
        if envio["estado"] == "pendiente_de_ti":
            avisos = envio["pendientes"] and all(p["campo"] == "puerta_2" for p in envio["pendientes"])
            if not (avisos and c["preparacion"] == "lista"):
                return
            _cambiar(s, envio, "preparando", pendientes=[])
        if envio["estado"] == "preparando" and c["preparacion"] not in ("en_curso", "en_espera"):
            encolar(s, usuaria_id, envio_id)
