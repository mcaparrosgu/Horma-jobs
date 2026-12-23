"""Servicio de ingesta: fuentes, calificaciones, ejecuciones y claves (RF-1.1, RF-1.7, RF-1.8)."""
from statistics import median

from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError

from horma.config import ajustes
from horma.schemas.fuente import CalificacionFuente, Fuente
from horma.tools import candidatura_url, dominio
from horma.web import alertas
from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo
from horma.web.repositories import lotes as repo_lotes
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import tareas
from horma.web.repositories import vigencia as repo_vigencia
from horma.web.repositories import vigia as repo_vigia

TIPO_CALIFICAR = "calificar_fuente"
PASADAS_PARA_PAUSAR = 3


class Conflicto(Exception):
    """La operación choca con el estado actual (409)."""


class NoValida(Exception):
    """Los datos no se aceptan por regla (422)."""


class NoEncontrada(Exception):
    """No existe (404)."""


def es_apta(s, f: dict) -> bool:
    """Última calificación del dominio apta, o dato abierto con licencia expresa (D-104, D-177)."""
    if f["licencia_abierta"]:
        return True
    c = repo.ultima_calificacion(s, dominio.de_calificacion(f["web"]) or "")
    return bool(c and c["apta"])


def sin_copiar(s, f: dict) -> bool:
    """Sus condiciones solo prohíben copiar: se analiza entera y no se guarda el texto (RF-14.16b)."""
    if f["licencia_abierta"]:
        return False
    c = repo.ultima_calificacion(s, dominio.de_calificacion(f["web"]) or "")
    return bool(c and c["apta"] and c["prohibe_copiar"])


def solo_extracto(s, f: dict) -> bool:
    """La fuente declara extracto (RF-14.16). «Sin copiar» manda: ahí se lee entera y no se guarda."""
    return f["extracto"] and not sin_copiar(s, f)


def a_permiso(s, f: dict) -> bool:
    """Sus condiciones limitan el uso y no hay un «sí» anotado (RF-14.16c)."""
    if es_apta(s, f):
        return False
    c = repo.ultima_calificacion(s, dominio.de_calificacion(f["web"]) or "")
    return bool(c) and CalificacionFuente.model_validate(c).resultado == "a_permiso"


def aplicar_calificacion(s, dominio_: str) -> None:
    """Lo que cambia en las fuentes de un dominio tras calificarlo (RF-14.16b y 14.16c)."""
    suyas = [f for f in repo.fuentes(s) if dominio.de_calificacion(f["web"]) == dominio_]
    c = repo.ultima_calificacion(s, dominio_)
    if ids := [f["id"] for f in suyas if sin_copiar(s, f)]:
        repo_ofertas.aplicar_sin_copiar(s, ids)
    elif c and c["permiso_fecha"] and suyas:
        repo_ofertas.devolver_texto(s, [f["id"] for f in suyas])
        repo_vigencia.reabrir_fuente(s, [f["id"] for f in suyas])
    for f in suyas:
        if f["activa"] and a_permiso(s, f):
            repo.desactivar(s, f["id"])
            repo_vigencia.retirar_fuente(s, f["id"])


def _comprobar_fuente(s, f: Fuente) -> None:
    for url in (f.web, f.url):
        if (portal := dominio.excluida_por_regla(url)):
            raise NoValida(f"Excluida por regla: {portal} nunca se usa como fuente.")
    if f.activa and not es_apta(s, f.model_dump()):
        if a_permiso(s, f.model_dump()):
            raise Conflicto("Necesita un «sí» escrito o su feed.")
        raise Conflicto("Solo se activa una fuente con una calificación apta de su dominio.")


def crear_fuente(engine: Engine, f: Fuente) -> int:
    try:
        with sesion_sistema(engine) as s:
            _comprobar_fuente(s, f)
            return repo.crear_fuente(s, f)
    except IntegrityError as e:
        raise Conflicto(f"Ya existe una fuente llamada {f.nombre}.") from e


def actualizar_fuente(engine: Engine, fuente_id: int, f: Fuente) -> None:
    try:
        with sesion_sistema(engine) as s:
            _comprobar_fuente(s, f)
            if not repo.actualizar_fuente(s, fuente_id, f):
                raise NoEncontrada(fuente_id)
    except IntegrityError as e:
        raise Conflicto(f"Ya existe una fuente llamada {f.nombre}.") from e


def resumen(engine: Engine) -> dict:
    with sesion_sistema(engine) as s:
        lista = repo.fuentes(s)
        datos = repo.datos_por_fuente(s)
        for f in lista:
            f["datos_oferta"] = datos.get(f["id"])
            f["calificacion"] = repo.ultima_calificacion(s, dominio.de_calificacion(f["web"]) or "")
            f["apta"], f["solo_extracto"] = es_apta(s, f), solo_extracto(s, f)
            f["sin_copiar"], f["a_permiso"] = sin_copiar(s, f), a_permiso(s, f)
        return {"fuentes": lista, "ofertas_por_estado": repo_ofertas.por_estado(s),
                "gasto_hoy_usd": round(repo_lotes.gasto_de_hoy(s), 4),
                "ajustes": repo.ajustes_sistema(s), "exclusiones": repo.excluidos(s),
                "errores": repo_ofertas.errores_recientes(s),
                "ejecuciones_con_error": repo.ejecuciones_con_error(s), "vigia": repo_vigia.ultimo_informe(s)}


def _exigir_apta(s, f: dict) -> None:
    """RT-15: activa y con la última calificación de su dominio apta."""
    if not f["activa"]:
        raise Conflicto("La fuente no está activa.")
    if not es_apta(s, f):
        raise Conflicto("La fuente no tiene una calificación apta.")


def _fuente_activa(s, *, fuente_id=None, nombre=None) -> dict:
    f = repo.fuente(s, fuente_id=fuente_id, nombre=nombre)
    if not f:
        raise NoEncontrada(fuente_id or nombre)
    _exigir_apta(s, f)
    if f["cada_horas"] and repo.ejecucion_reciente(s, f["id"], f["cada_horas"]):
        raise Conflicto(f"La fuente se consulta como mucho cada {f['cada_horas']} h (RF-5.5d).")
    return f


def pedir_ejecucion(engine: Engine, fuente_id: int, limite: int) -> dict:
    """El botón del dashboard: deja la ejecución pendiente; la ejecuta el ingestor (sin BD)."""
    with sesion_sistema(engine) as s:
        _fuente_activa(s, fuente_id=fuente_id)
        return repo.crear_ejecucion(s, fuente_id, limite)


def _con_fuente(s, ejecucion: dict) -> dict:
    f = repo.fuente(s, fuente_id=ejecucion["fuente_id"])
    f = {**f, "extracto": solo_extracto(s, f)}
    return {"ejecucion": ejecucion, "fuente": Fuente.model_validate(f).model_dump(),
            "excluidos": repo.excluidos(s), "antiguedad_dias": repo.ajuste(s, "antiguedad_dias")}


def empezar_ejecucion(engine: Engine, nombre: str, limite: int) -> dict:
    """La consola: crea la ejecución ya en curso y devuelve la configuración de la fuente."""
    with sesion_sistema(engine) as s:
        f = _fuente_activa(s, nombre=nombre)
        return _con_fuente(s, repo.crear_ejecucion(s, f["id"], limite, en_curso=True))


def reclamar_ejecucion(engine: Engine, navegador: bool = False) -> dict | None:
    with sesion_sistema(engine) as s:
        while c := repo.reclamar_ejecucion(s, navegador):
            try:
                _exigir_apta(s, repo.fuente(s, fuente_id=c["fuente_id"]))
            except Conflicto as e:  # dejó de ser apta con la ejecución pendiente
                repo.cerrar_ejecucion(s, c["id"], recibidas=0, nuevas=0, repetidas=0, errores=0,
                                      motivo=str(e))
                continue
            return _con_fuente(s, c)
    return None


def _id_fuente(s, nombre: str) -> int:
    f = repo.fuente(s, nombre=nombre)
    if not f:
        raise NoEncontrada(nombre)
    return f["id"]


def conocidas(engine: Engine, nombre: str) -> dict:
    with sesion_sistema(engine) as s:
        return repo.conocidas(s, _id_fuente(s, nombre))


def guardar_estado(engine: Engine, nombre: str, estado: dict) -> None:
    with sesion_sistema(engine) as s:
        repo.guardar_estado(s, _id_fuente(s, nombre), estado)


def parar_fuente(engine: Engine, nombre: str, motivo: str) -> None:
    with sesion_sistema(engine) as s:
        repo.parar_fuente(s, _id_fuente(s, nombre), motivo)


def _vigilar(s, fuente: dict, ejecucion_id: int, descubiertas: int) -> bool:
    """RF-14.11: un cero donde había, o una caída de más de la mitad, avisa y no retira nada."""
    antes = repo.pasadas_buenas(s, fuente["id"], ejecucion_id)
    cero = descubiertas == 0 and len(antes) >= 3 and all(antes[:3])
    caida = len(antes) >= 3 and descubiertas < 0.5 * median(antes)
    if not (cero or caida):
        if fuente["estado"] == "aviso":
            repo.marcar_estado(s, fuente["id"], "activa", None)
        return False
    referencia = median(antes)
    repo.marcar_estado(s, fuente["id"], "aviso",
                       f"Trajo {descubiertas} ofertas y venía trayendo {referencia:.0f}.")
    alertas.avisar_ingesta(s, "ingesta_caida", fuente["nombre"], descubiertas, referencia)
    return True


def cerrar_ejecucion(engine: Engine, ejecucion_id: int, *, completa: bool = False, sin_cambios: bool = False,
                     embudo: dict | None = None, peticiones: dict | None = None,
                     vistos: list[str] | None = None, tablones: dict | None = None,
                     retiradas: list[str] | None = None, **numeros) -> None:
    """Cierra la ejecución y aplica la vigencia: lo visto, los avisos, la pausa y lo que caduca."""
    embudo, vistos = dict(embudo or {}), vistos or []
    with sesion_sistema(engine) as s:
        completa = completa and not numeros.get("motivo")
        fuente_id = repo.cerrar_ejecucion(s, ejecucion_id, completa=completa, peticiones=peticiones,
                                          **numeros)
        if fuente_id is None:
            raise Conflicto("La ejecución no existe o no está en curso.")
        fuente = repo.fuente(s, fuente_id=fuente_id)
        repo_vigencia.vistas(s, fuente_id, vistos)
        cerradas = repo_vigencia.con_410(s, fuente_id, retiradas or [])
        if fuente["via"] == "apify":  # solo da lo nuevo: cierra a los 30 días sin verse (D-249)
            cerradas += repo_vigencia.sin_verse(s, fuente_id)
        if tablones is not None:  # por tablones: se retira según lo leído en cada pasada (D-175)
            leidos, saltados = tablones.get("leidos", []), tablones.get("saltados", [])
            aviso = completa and _vigilar(s, fuente, ejecucion_id, embudo.get("descubiertas", 0))
            cerradas += repo_vigencia.tablones_saltados(s, fuente_id, saltados)
            if not aviso:
                cerradas += repo_vigencia.pasada_completa(s, fuente_id, vistos, tablones=leidos)
            embudo.update({"tablones": len(leidos), "tablones_saltados": len(saltados)})
            embudo.update({"aviso": True} if aviso else {})
        elif completa:
            aviso = not sin_cambios and _vigilar(s, fuente, ejecucion_id, embudo.get("descubiertas", 0))
            if sin_cambios:
                repo_vigencia.sin_cambios(s, fuente_id)
            elif not aviso:
                cerradas += repo_vigencia.pasada_completa(s, fuente_id, vistos)
            embudo.update({"aviso": aviso} if aviso else {})
            embudo.update({"sin_cambios": True} if sin_cambios else {})
        if repo.ultimos_estados(s, fuente_id) == ["error"] * PASADAS_PARA_PAUSAR:
            repo.marcar_estado(s, fuente_id, "pausada", numeros.get("motivo"))
            alertas.avisar_ingesta(s, "ingesta_pausa", fuente["nombre"], PASADAS_PARA_PAUSAR,
                                   PASADAS_PARA_PAUSAR)
        if sin_copiar(s, fuente):  # lo guardado antes de la regla (RF-14.16b)
            repo_ofertas.aplicar_sin_copiar(s, [fuente_id])
        cerradas += repo_vigencia.cerrar_caducadas(s)
        repo_vigencia.borrar_cerradas(s)
        repo.guardar_embudo(s, ejecucion_id, {**embudo, "retiradas": cerradas,
                                              "repetidas": repo_ofertas.agrupadas(s, fuente_id)})


# Mínimo y máximo de cada ajuste (RF-14.35): los topes admiten 0 (no gastar); la antigüedad, no.
LIMITES_AJUSTE = {"tope_ingesta_usd": (0, 50), "tope_vigia_usd": (0, 5), "antiguedad_dias": (1, 365)}


def guardar_ajuste(engine: Engine, clave: str, valor: float) -> None:
    if clave not in LIMITES_AJUSTE:
        raise NoEncontrada(clave)
    minimo, maximo = LIMITES_AJUSTE[clave]
    if not minimo <= valor <= maximo:
        raise NoValida(f"Escribe un valor entre {minimo} y {maximo}.")
    with sesion_sistema(engine) as s:
        repo.guardar_ajuste(s, clave, valor)


def excluir_dominio(engine: Engine, texto: str, motivo: str) -> dict:
    """RF-14.22: el dominio no se pide más y sus ofertas se borran."""
    dominio_ = candidatura_url.dominio_limpio(texto)
    if not dominio_:
        raise NoValida("Escribe un dominio, como «empresa.es».")
    with sesion_sistema(engine) as s:
        repo.excluir_dominio(s, dominio_, motivo)
        return {"dominio": dominio_, "borradas": repo_vigencia.excluir(s, dominio_)}


def incluir_dominio(engine: Engine, dominio_: str) -> None:
    """D-193: el dominio se puede volver a leer; sus ofertas vuelven en la próxima pasada."""
    with sesion_sistema(engine) as s:
        if not repo.incluir_dominio(s, dominio_):
            raise NoEncontrada
        repo_vigencia.incluir(s, dominio_)


def excluidos(engine: Engine) -> list[str]:
    with sesion_sistema(engine) as s:
        return repo.excluidos(s)


def pedir_calificacion(engine: Engine, url: str, condiciones_url: str | None = None) -> dict:
    with sesion_sistema(engine) as s:
        cid = repo.crear_calificacion(s, url, dominio.de_calificacion(url) or url, condiciones_url)
        a = ajustes()
        tareas.encolar(s, None, TIPO_CALIFICAR, cid, a.tope_coste_tarea, a.tope_reintentos_tarea)
        return {"id": cid, "estado": "pendiente"}


def calificar_a_mano(engine: Engine, url: str, motivo: str, prohibe_copiar: bool = False,
                     permiso: dict | None = None) -> dict:
    """La administradora anota una calificación apta con su motivo (D-225): un «sí» por escrito o una
    web sin condiciones. No salta la exclusión por regla; el `robots.txt` lo sigue mirando el ingestor."""
    if (portal := dominio.excluida_por_regla(url)):
        raise NoValida(f"Excluida por regla: {portal} nunca se usa como fuente.")
    with sesion_sistema(engine) as s:
        cid = repo.crear_calificacion_manual(
            s, url, dominio.de_calificacion(url) or url,
            f"Calificación manual de la administradora: {motivo.strip()}",
            prohibe_copiar and not permiso, permiso)  # con un «sí», texto completo
        aplicar_calificacion(s, dominio.de_calificacion(url) or url)
        return {"id": cid, "estado": "hecha"}


def ver_calificacion(engine: Engine, calificacion_id: int) -> dict:
    with sesion_sistema(engine) as s:
        c = repo.calificacion(s, calificacion_id)
    if not c:
        raise NoEncontrada(calificacion_id)
    return c


def crear_clave(engine: Engine, nombre: str, alcance: str) -> dict:
    with sesion_sistema(engine) as s:
        cid, clave, prefijo = repo.crear_clave(s, nombre, alcance)
    return {"id": cid, "clave": clave, "prefijo": prefijo, "alcance": alcance}


def claves(engine: Engine) -> list[dict]:
    with sesion_sistema(engine) as s:
        return repo.claves(s)


def revocar_clave(engine: Engine, clave_id: int) -> None:
    with sesion_sistema(engine) as s:
        if not repo.revocar_clave(s, clave_id):
            raise NoEncontrada(clave_id)


def validar_clave(engine: Engine, clave: str) -> dict | None:
    with sesion_sistema(engine) as s:
        return repo.buscar_clave(s, clave)
