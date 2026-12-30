"""Worker: ejecuta las tareas de la cola con tope de coste y de reintentos (RT-14).

Tipos de tarea (la carga es siempre un id, nunca texto):
- `procesar_oferta` (catálogo, modo sistema) y `calificar_fuente` (fase 1).
- `perfilar` (id de una versión nueva y pendiente del perfil), `clasificar_perfil` (id de una versión
  copiada y pendiente), `recomendar` (id de la versión del perfil con la que se
  trabaja). Las de una usuaria se ejecutan con su sesión (RLS); las demás, en modo sistema.
- `puntuar_propias` (fase 5; id de la usuaria): puntúa las ofertas que ella añadió.
- `puntuar_una` (fase 8; id de la oferta): «Puntuar ahora», puntúa solo esa oferta.
Fase 8 (RF-8.7): cada tarea sube su `progreso` (nunca baja) y `recomendar` guarda cada tanda al terminarla.
- `candidatura` (fase 3; id de la candidatura): CV y carta para una oferta.
- `leer_url` (fase 5; id de la importación): lee la página por capas (spec 014, RF-14.44) y crea la oferta
  propia.
- `analizar_estilo` (fase 5; id de la usuaria): guía de estilo con sus CV y cartas.
- `preparar_entrevista` (spec 016; id de la usuaria): las preguntas de su entrevista.
El tope de coste vale para cualquier tarea: se corta en la puerta única (`metricas.capturar(tope=…)`) y
una tarea que lo supera queda en `error` sin reintento y sin guardar su resultado.
Aparcadas (RF-10.11d): `generar_cv_base`, `regenerar_cv_base` y `extraer_oferta` ya no existen aquí.
"""
import logging
import signal
import threading
import time
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from horma.agents.matcher.agent import Matcher
from horma.agents.matcher.schemas import MAX_OFERTAS, EntradaMatcher, OfertaCandidata
from horma.agents.sinonimos_puestos.agent import SinonimosPuestos
from horma.agents.sinonimos_puestos.schemas import EntradaSinonimos
from horma.config import ajustes
from horma.flows import (
    analizar_estilo,
    calificar_fuente,
    clasificar_perfil,
    entrevista,
    perfilar,
    procesar_oferta,
    recomendar,
    releer,
)
from horma.flows.candidatura import maestro_con_informacion
from horma.flows.registry import crear_flujo
from horma.llm import contexto, metricas
from horma.llm import lotes as lotes_llm
from horma.llm.proveedor import Proveedor
from horma.logs import configurar_logs, motivo_seguro
from horma.schemas.estilo import GuiaEstilo
from horma.schemas.fuente import CalificacionFuente
from horma.schemas.oferta import Oferta
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.tools import descargar, dominio, sigue_abierta
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.copia_ciega import copia_ciega
from horma.tools.datos_delicados import filtrar
from horma.tools.huella_perfil import huella_compatibilidad
from horma.tools.leer_enlace import leer_enlace
from horma.tools.leer_pagina import MENSAJE as MOTIVO_LECTURA
from horma.tools.validar_url import validar_url
from horma.web import alertas
from horma.web.cobro_stripe import crear_stripe
from horma.web.db import motor, sesion_de, sesion_sistema
from horma.web.queue import cola, lotes, programador
from horma.web.queue.latido import Latido
from horma.web.repositories import candidaturas as repo_candidaturas
from horma.web.repositories import descartes as repo_descartes
from horma.web.repositories import entrevista as repo_entrevista
from horma.web.repositories import estilo as repo_estilo
from horma.web.repositories import importaciones as repo_importaciones
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import matches as repo_matches
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import perfiles as repo_perfiles
from horma.web.repositories import tareas as repo_tareas
from horma.web.repositories import trazas as repo_trazas
from horma.web.repositories import vigencia as repo_vigencia
from horma.web.services import alertas as servicio_alertas
from horma.web.services import aplicar as servicio_aplicar
from horma.web.services import avisame as servicio_avisame
from horma.web.services import candidaturas as servicio_candidaturas
from horma.web.services import cobro as servicio_cobro
from horma.web.services import contacto as servicio_contacto
from horma.web.services import correo as servicio_correo
from horma.web.services import correo_ofertas as servicio_correo_ofertas
from horma.web.services import cuenta as servicio_cuenta
from horma.web.services import cv as servicio_cv
from horma.web.services import entrevista as servicio_entrevista
from horma.web.services import estilo as servicio_estilo
from horma.web.services import ingesta as servicio_ingesta
from horma.web.services import lotes_usuarias as servicio_lotes_usuarias
from horma.web.services import ofertas as servicio_ofertas
from horma.web.services import presupuesto, recalcular_notas, vigia_candidatas
from horma.web.services import respuestas as servicio_respuestas
from horma.web.services import sinonimos as servicio_sinonimos
from horma.web.services import tanda as servicio_tanda
from horma.web.services import vigia as servicio_vigia

log = logging.getLogger("horma.worker")


MOTIVO_CERRADA = "La oferta ya no está abierta: no se ha gastado nada."
MOTIVO_CUENTA_CERRADA = "cuenta cerrada"


class OfertaCerrada(Exception):
    """La oferta ya no está abierta: la tarea se detiene sin reintentos y sin llamar al modelo."""


def _exigir_abierta(s, oferta_id: int) -> dict:
    v = repo_ofertas.vigencia_para_redactar(s, oferta_id)
    if v["cerrada"]:
        raise OfertaCerrada
    return v


@dataclass
class Dependencias:
    proveedor: Proveedor | None
    resolver: dominio.Resolvedor | None
    descargador: descargar.Descargador
    engine: Engine | None = None
    entidad_id: int | None = None
    lector: Callable[[str], str] = leer_enlace
    usuaria_id: int | None = None
    tarea_id: int | None = None
    avanzar: Callable[[int], None] | None = None  # RF-8.7: sube el avance de la tarea (nunca baja)
    cliente_lotes: lotes_llm.ClienteLotes | None = None  # el de Anthropic si no se da (spec 017, T23)
    restante: float | None = None  # USD que le caben a la tarea, entre su tope y su margen (RF-17.40)


def con_avance(flujo, d: Dependencias, desde: int = 0):
    """Avance por pasos hechos sobre pasos del flujo, hasta el 95 % (al terminar salta a 100). `desde` es el
    punto de partida (p. ej. 20 % cuando la lectura de la URL ya está hecha)."""
    if d.avanzar is None:
        return flujo
    total, hechos = max(1, len(flujo.pasos())), 0

    def al_paso(_paso: str) -> None:
        nonlocal hechos
        hechos += 1
        d.avanzar(desde + round(min(hechos, total) / total * (95 - desde)))

    flujo.al_paso = al_paso
    return flujo


class _ProcesarOferta:
    def cargar(self, s, tarea: dict) -> dict:
        return repo_ofertas.para_procesar(s, tarea["entidad_id"])

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        flujo = procesar_oferta.crear(proveedor=d.proveedor, resolver=d.resolver)
        return con_avance(flujo, d, desde=20 if estado.get("url") else 0).run(estado)  # con URL, leerla fue el 20 %  # noqa: E501

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_ofertas.guardar(s, tarea["entidad_id"], Oferta.model_validate(estado["oferta"]),
                             [tuple(o) for o in estado["origenes"]])
        _encadenar(s, "procesar_oferta", tarea)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_ofertas.marcar_error(s, tarea["entidad_id"], motivo)


def _encolar_puntuar_propias(s, usuaria_id: int) -> None:
    """Una sola tarea pendiente por usuaria: recoge todas las propias sin nota para su perfil vigente
    (RF-5.3d). La carga es el id de la usuaria porque el worker, en modo sistema, no ve su perfil."""
    if (presupuesto.puede_puntuar(s, usuaria_id)
            and not repo_tareas.pendiente(s, "puntuar_propias", usuaria_id)):
        a = ajustes()
        try:
            presupuesto.encolar(s, usuaria_id, "puntuar_propias", usuaria_id, a.tope_coste_puntuar_propias,
                                a.tope_reintentos_tarea)
        except presupuesto.SinPresupuesto:
            pass  # sin presupuesto no se puntúa hoy (RF-10.9c)


def _propia_procesada(s, tarea: dict) -> None:
    """Una oferta propia recién analizada se puntúa sola (RF-5.3d) y su puesto entra en «Qué buscas» si no
    estaba (RF-10.6h). Las preferencias solo se ven con la sesión de ella (RLS): otra transacción."""
    if (usuaria := repo_ofertas.dueña(s, tarea["entidad_id"])) is not None:
        _encolar_puntuar_propias(s, usuaria)
        titulo, familia = repo_ofertas.titulo_y_familia(s, tarea["entidad_id"])
        with sesion_de(s.get_bind(), usuaria) as su:
            if repo_perfiles.anadir_puesto_de_oferta(su, usuaria, titulo, familia):
                recalcular_notas.recalcular(su)


def _puntuar_si_hay_propias(s, tarea: dict) -> None:
    """Perfil nuevo: las ofertas propias añadidas antes se puntúan con su versión."""
    if repo_ofertas.hay_propias(s):
        _encolar_puntuar_propias(s, tarea["usuaria_id"])


def _estilo_la_primera_vez(s, tarea: dict) -> None:
    servicio_estilo.encolar_si_no_hay_guia(s, tarea["usuaria_id"])  # RF-5.6d


def _sinonimos(s, tarea: dict) -> None:
    servicio_sinonimos.encolar_si_faltan(s, tarea["usuaria_id"])  # RF-12.4c


# Qué se encola al terminar cada tarea, en un solo sitio (RF-10.11). Cada paso decide si le toca.
ENCADENADOS = {
    "procesar_oferta": [_propia_procesada],
    "perfilar": [_puntuar_si_hay_propias, _estilo_la_primera_vez, _sinonimos],
    "clasificar_perfil": [_puntuar_si_hay_propias, _sinonimos],
    "candidatura": [lambda s, tarea: _envio_tras_candidatura(s, tarea)],
}


def _encadenar(s, tipo: str, tarea: dict) -> None:
    for siguiente in ENCADENADOS.get(tipo, []):
        siguiente(s, tarea)


class _CalificarFuente:
    def cargar(self, s, tarea: dict) -> dict:
        c = repo_ingesta.calificacion(s, tarea["entidad_id"])
        extra = {"condiciones_url": c["condiciones_url"]} if c["condiciones_url"] else {}
        return {"url": c["url"], **extra}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        flujo = calificar_fuente.crear(proveedor=d.proveedor, descargador=d.descargador)
        return con_avance(flujo, d).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_ingesta.guardar_calificacion(
            s, tarea["entidad_id"], CalificacionFuente.model_validate(estado["calificacion"]))
        servicio_ingesta.aplicar_calificacion(s, repo_ingesta.calificacion(s, tarea["entidad_id"])["dominio"])

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_ingesta.marcar_error_calificacion(s, tarea["entidad_id"], motivo)


def _perfil_de_la_tarea(s, tarea: dict, *, hecha: bool = False) -> dict:
    fila = repo_perfiles.perfil_fila(s, tarea["entidad_id"])
    if fila is None:
        raise ValueError(f"no existe el perfil {tarea['entidad_id']} en tu cuenta")
    if hecha and fila["estado"] != "hecha":
        raise ValueError(f"el perfil {fila['version']} no está listo (estado: {fila['estado']})")
    return fila


class _Perfilar:
    """Lee todos los CV de la usuaria y rellena la versión reservada: perfil, orígenes y las
    preferencias que salen del CV."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = _perfil_de_la_tarea(s, tarea)
        cvs = repo_perfiles.cvs_fuente(s)
        if not cvs:
            raise ValueError("no tienes ningún CV para crear tu perfil")
        return {"cvs": cvs, "_version": fila["version"],
                "de_usuaria": repo_perfiles.lo_de_la_usuaria(s, tarea["usuaria_id"])}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        flujo = con_avance(perfilar.crear(proveedor=d.proveedor), d)
        return {**flujo.run(estado), "_version": estado["_version"]}

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        perfil = Perfil.model_validate({**estado["perfil"], "version": estado["_version"]})
        repo_perfiles.guardar_perfil(s, tarea["usuaria_id"], tarea["entidad_id"], perfil,
                                     estado["cv_maestro"])
        repo_perfiles.aplicar_preferencias_del_cv(
            s, tarea["usuaria_id"], Preferencias.model_validate(estado["preferencias"]))
        recalcular_notas.recalcular(s)
        _encadenar(s, "perfilar", tarea)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_perfiles.marcar_error_perfil(s, tarea["entidad_id"], motivo)


class _ClasificarPerfil:
    """Vuelve a clasificar una versión copiada (tras una respuesta o corrección de la usuaria)."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = _perfil_de_la_tarea(s, tarea)
        return {"perfil": repo_perfiles.perfil_modelo(fila).model_dump(mode="json")}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        return con_avance(clasificar_perfil.crear(proveedor=d.proveedor), d).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        perfil = Perfil.model_validate({**estado["perfil"], "taxonomia": estado["taxonomia"]})
        repo_perfiles.guardar_perfil(s, tarea["usuaria_id"], tarea["entidad_id"], perfil)
        repo_perfiles.aplicar_puestos_del_cv(s, tarea["usuaria_id"], estado.get("puestos") or [])
        recalcular_notas.recalcular(s)
        _encadenar(s, "clasificar_perfil", tarea)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_perfiles.marcar_error_perfil(s, tarea["entidad_id"], motivo)


class _Recomendar:
    """Puntúa las ofertas que pasan el filtro y aún no tienen nota para esta versión del perfil."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = _perfil_de_la_tarea(s, tarea, hecha=True)
        perfil = repo_perfiles.perfil_modelo(fila)
        # Lo que se puntúa no depende de la vista (RF-8.4d): siempre 40-100 y de más a menos parecido.
        prefs = repo_perfiles.preferencias(s).model_copy(
            update={"rango_min": 40, "rango_max": 100, "orden": "compatibles"})
        huella = huella_compatibilidad(perfil)
        ya = repo_matches.puntuadas(s, huella)
        limite = min(recomendar.MAX_PUNTUADAS, tarea.get("limite") or recomendar.MAX_PUNTUADAS)
        if tarea["sola"] and (las_10 := presupuesto.las_del_gratuito(s, tarea["usuaria_id"])) is not None:
            limite = las_10   # RF-17.11b
        consulta = buscar_ofertas(prefs, perfil.taxonomia, excluir_ids=ya + repo_descartes.ids(s),  # RF-8.5d
                                  limite=limite)
        ids = repo_matches.ids_candidatas(s, consulta)
        ofertas = repo_ofertas.completas(s, ids)
        return {"perfil": perfil.model_dump(mode="json"), "preferencias": prefs.model_dump(mode="json"),
                "candidatas": [{"oferta_id": i, "oferta": ofertas[i].model_dump(mode="json")}
                               for i in ids if i in ofertas],
                "ya_puntuadas": ya, "_version": fila["version"], "_huella": huella}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        def al_tanda(nuevas: list[dict], hechas: int, previstas: int) -> None:
            """Cada tanda se guarda al terminarla, en su propia transacción, y la barra avanza (RF-8.7c-e):
            si una tanda posterior falla, lo ya guardado se queda."""
            with sesion_de(d.engine, d.usuaria_id) as s:
                repo_matches.guardar(s, d.usuaria_id, estado["_version"], nuevas, estado["_huella"])
                if nuevas:
                    repo_tareas.marcar_primeras_notas(s, d.tarea_id)
                repo_tareas.avanzar(s, d.tarea_id, min(99, round(hechas / max(1, previstas) * 100)))
        return recomendar.crear(proveedor=d.proveedor, al_tanda=al_tanda).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_matches.guardar(s, tarea["usuaria_id"], estado["_version"], estado["recomendaciones"],
                             estado["_huella"])
        if estado["recomendaciones"]:
            repo_tareas.marcar_primeras_notas(s, tarea["id"])

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: el motivo queda en la tarea. Si las 10 del gratuito no llegaron a puntuarse, la
        próxima vez se intenta otra vez."""
        if tarea["sola"] and presupuesto.las_del_gratuito(s, tarea["usuaria_id"]) is not None:
            s.execute(text("update usuarias set puntuadas_gratis_en = null where id = :u and not exists "
                           "(select 1 from matches where usuaria_id = :u)"), {"u": tarea["usuaria_id"]})


class _PuntuarPropias(_Recomendar):
    """Puntúa TODAS las ofertas propias de la usuaria sin nota para su perfil vigente, sin filtros ni
    rango (RF-5.3d, RF-5.3e). Por tandas de 30 con el mismo flujo que `recomendar`. Entidad = id de la
    usuaria. Sin perfil o sin ofertas pendientes no hace nada (y no llama al modelo)."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = repo_perfiles.vigente(s)
        if fila is None:
            return {"candidatas": []}
        perfil = repo_perfiles.perfil_modelo(fila)
        prefs = repo_perfiles.preferencias(s).model_copy(update={"rango_min": 0, "rango_max": 100})
        huella = huella_compatibilidad(perfil)
        ids = repo_ofertas.propias_sin_nota(s, tarea["usuaria_id"], huella,
                                            recomendar.MAX_PUNTUADAS)
        ofertas = repo_ofertas.completas(s, ids)
        return {"perfil": perfil.model_dump(mode="json"), "preferencias": prefs.model_dump(mode="json"),
                "candidatas": [{"oferta_id": i, "oferta": ofertas[i].model_dump(mode="json")}
                               for i in ids if i in ofertas],
                "ya_puntuadas": [], "_version": fila["version"], "_huella": huella}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        if not estado["candidatas"]:
            return {**estado, "recomendaciones": []}
        return super().ejecutar(estado, d)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        if estado["recomendaciones"]:
            super().guardar(s, tarea, estado)


class _PuntuarUna(_Recomendar):
    """«Puntuar ahora» (RF-8.5e): puntúa solo una oferta, la del catálogo o una propia (RLS).
    Entidad = id de la
    oferta. Va por el mismo flujo que `recomendar`, con una sola candidata."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = repo_perfiles.vigente(s)
        if fila is None:
            raise ValueError("todavía no tienes un perfil")
        oferta = repo_ofertas.completas(s, [tarea["entidad_id"]]).get(tarea["entidad_id"])
        if oferta is None:
            raise ValueError(f"la oferta {tarea['entidad_id']} no está procesada")
        _exigir_abierta(s, tarea["entidad_id"])
        prefs = repo_perfiles.preferencias(s).model_copy(update={"rango_min": 0, "rango_max": 100})
        perfil = repo_perfiles.perfil_modelo(fila)
        return {"perfil": perfil.model_dump(mode="json"),
                "preferencias": prefs.model_dump(mode="json"),
                "candidatas": [{"oferta_id": tarea["entidad_id"], "oferta": oferta.model_dump(mode="json")}],
                "ya_puntuadas": [], "_version": fila["version"],
                "_huella": huella_compatibilidad(perfil)}


class _PuntuarLote(_Recomendar):
    """Puntúa por lotes lo que Horma hace sola (RF-17.39): las ofertas que pasan «Qué buscas» sin nota,
    sin las que ya van en otro lote (RF-17.42), en peticiones de hasta 30 por la puerta única (RF-17.41). No
    llama al modelo: manda el lote y la tarea queda «en_lote» hasta que vuelva. Entidad = id de la usuaria."""

    estado_final = staticmethod(lambda estado: "en_lote" if estado.get("lote") else "hecha")

    def cargar(self, s, tarea: dict) -> dict:
        if repo_perfiles.vigente(s) is None:
            return {"candidatas": []}
        estado = super().cargar(s, tarea)
        en_lote = set(repo_tareas.ofertas_en_lote(s))
        estado["candidatas"] = [c for c in estado["candidatas"] if c["oferta_id"] not in en_lote]
        return estado

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        candidatas = estado["candidatas"][:recomendar.MAX_PUNTUADAS]
        if not candidatas:
            return {"lote": None}
        perfil = copia_ciega(Perfil.model_validate(estado["perfil"]), con_taxonomia=True)

        def armar(n: int) -> tuple[list[list[dict]], list[dict]]:
            tandas = [candidatas[i:min(i + MAX_OFERTAS, n)] for i in range(0, n, MAX_OFERTAS)]
            return tandas, [lotes_llm.peticion_de_usuaria(
                Matcher, EntradaMatcher(perfil=perfil,
                                        ofertas=[OfertaCandidata.model_validate(c) for c in t]),
                str(i)) for i, t in enumerate(tandas)]   # el identificador es el orden, nunca la usuaria

        def estimar(peticiones: list[dict]) -> float:
            return round(sum(lotes_llm.estimar(p) for p in peticiones), 6)

        # Solo las que caben (RF-17.40): las más parecidas primero; el estimado crece con cada oferta.
        n = len(candidatas)
        tandas, peticiones = armar(n)
        if d.restante is not None and estimar(peticiones) > d.restante:
            bajo, alto = 0, n   # `bajo` cabe (nada cabe siempre); `alto` no
            while alto - bajo > 1:
                medio = (bajo + alto) // 2
                if estimar(armar(medio)[1]) <= d.restante:
                    bajo = medio
                else:
                    alto = medio
            if bajo == 0:
                return {"lote": None}
            tandas, peticiones = armar(bajo)
        cliente = d.cliente_lotes or lotes.cliente_por_defecto()
        if cliente is None:
            raise RuntimeError("Falta ANTHROPIC_API_KEY para mandar el lote.")
        lote_id = cliente.enviar(peticiones)
        return {"lote": {"id": lote_id, "ofertas": [[c["oferta_id"] for c in t] for t in tandas],
                         "estimado": estimar(peticiones),
                         "version": estado["_version"], "huella": estado["_huella"],
                         "enviado": datetime.now(UTC).isoformat()}}

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        if estado.get("lote"):
            repo_tareas.poner_en_lote(s, tarea["id"], estado["lote"])

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        pass


class _PuntuarCorreo(_PuntuarPropias):
    """Antes del correo con tus ofertas nuevas (spec 015, RF-15.31): puntúa las que entrarían en él y aún no
    tienen nota. Es de lo que Horma hace sola (RF-17.12). Entidad = el día del envío."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = repo_perfiles.vigente(s)
        if fila is None:
            return {"candidatas": []}
        perfil = repo_perfiles.perfil_modelo(fila)
        prefs = repo_perfiles.preferencias(s).model_copy(update={"rango_min": 0, "rango_max": 100})
        ids = servicio_correo_ofertas.sin_puntuar(s, perfil)[:recomendar.MAX_PUNTUADAS]
        ofertas = repo_ofertas.completas(s, ids)
        return {"perfil": perfil.model_dump(mode="json"), "preferencias": prefs.model_dump(mode="json"),
                "candidatas": [{"oferta_id": i, "oferta": ofertas[i].model_dump(mode="json")}
                               for i in ids if i in ofertas],
                "ya_puntuadas": [], "_version": fila["version"], "_huella": huella_compatibilidad(perfil)}

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: las que no se puntuaron van en el correo sin nota."""


class _Candidatura:
    """Prepara CV y carta para una oferta (entidad = id de la candidatura): carga el perfil vigente, el
    CV maestro y la longitud elegida."""

    def cargar(self, s, tarea: dict) -> dict:
        c = repo_candidaturas.fila(s, tarea["entidad_id"])
        if c is None:
            raise ValueError(f"no existe la candidatura {tarea['entidad_id']} en tu cuenta")
        perfil = repo_perfiles.vigente(s)
        if perfil is None:
            raise ValueError("todavía no tienes un perfil")
        oferta = repo_ofertas.completas(s, [c["oferta_id"]]).get(c["oferta_id"])
        if oferta is None:
            raise ValueError(f"la oferta {c['oferta_id']} no está procesada")
        guia = repo_estilo.guia(s)
        url = _exigir_abierta(s, c["oferta_id"])["url"]
        return {"_oferta_id": c["oferta_id"], "_url": url, "usuaria_id": tarea["usuaria_id"],
                "perfil_version": perfil["version"],
                "oferta": oferta.model_dump(mode="json"), "cv_maestro": perfil["cv_maestro"],
                "otros_resumenes": repo_perfiles.otros_resumenes(perfil),
                "longitud_cv": repo_perfiles.longitud_cv(s),
                "sin_carta_pedida": bool(c.get("sin_carta")),
                "informacion_usuaria": c["informacion"],   # RF-10.15b: la que tenía al crearse
                "respuestas_entrevista": repo_entrevista.para_fuentes(s),   # RF-16.25
                "guia_estilo": guia["guia"] if guia else None}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        """Corre hasta la pausa (antes de `entregar`). No guarda puntos de control: si se corta, el siguiente
        intento empieza de cero (RF-10.19f)."""
        if estado["_url"] and sigue_abierta.motivo_cierre(estado["_url"]):  # RF-14.21
            with sesion_sistema(d.engine) as s:
                repo_vigencia.cerrar(s, estado["_oferta_id"], "su página ya no la ofrece")
            raise OfertaCerrada
        estado = {k: v for k, v in estado.items() if k not in ("_oferta_id", "_url")}
        return con_avance(crear_flujo("candidatura", proveedor=d.proveedor), d).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_candidaturas.guardar_preparacion(s, tarea["entidad_id"], estado["perfil_version"], estado)
        presupuesto.contar(s, tarea["usuaria_id"], tarea["entidad_id"])   # en la misma transacción (RF-17.9)
        _encadenar(s, "candidatura", tarea)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_candidaturas.marcar_error(s, tarea["entidad_id"], motivo)


class _Releer:
    """«Volver a leer» (D-314): la IA y la persona leen el texto editado (entidad = id de la candidatura)."""

    def cargar(self, s, tarea: dict) -> dict:
        c = repo_candidaturas.fila(s, tarea["entidad_id"])
        if c is None:
            raise ValueError(f"no existe la candidatura {tarea['entidad_id']} en tu cuenta")
        perfil = repo_perfiles.por_version(s, c["perfil_version"])
        oferta = repo_ofertas.completas(s, [c["oferta_id"]]).get(c["oferta_id"])
        guia = repo_estilo.guia(s)
        return {"usuaria_id": tarea["usuaria_id"], "oferta": oferta.model_dump(mode="json"),
                **{k: c[k] for k in ("cv_contenido", "cv_traza", "carta_contenido", "carta_traza")},
                "cv_maestro": maestro_con_informacion(
                    (perfil or {}).get("cv_maestro") or "", c["informacion"],
                    repo_entrevista.para_fuentes(s)),
                "cv_base_contenido": repo_candidaturas.contenido_cv_base(s, c["cv_base_id"]) or "",
                "guia_estilo": guia["guia"] if guia else None}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        # RF-15.5: lo que ella editó pasa el filtro en memoria; su texto no cambia.
        suyo = {k: estado[k] for k in ("cv_contenido", "carta_contenido")}
        limpio = {k: filtrar(v)[0] if v else v for k, v in suyo.items()}
        return {**con_avance(releer.crear(proveedor=d.proveedor), d).run({**estado, **limpio}), **suyo}

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_candidaturas.guardar_relectura(s, tarea["entidad_id"], estado)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: las filas siguen «Leído antes de tus cambios» y puede volver a pulsar."""


class _LeerUrl:
    """Lee la URL de una importación y entrega el texto a `recibir`, como una oferta pegada: privada de la
    usuaria y con su URL guardada (RF-5.3f). Entidad = id de la importación. Cualquier fallo deja un motivo
    fijo (la web pide pegar el texto) y no se reintenta: el respaldo cuesta."""

    def cargar(self, s, tarea: dict) -> dict:
        fila = repo_importaciones.fila(s, tarea["entidad_id"])
        if fila is None:
            raise ValueError(f"no existe la importación {tarea['entidad_id']} en tu cuenta")
        if (motivo := validar_url(fila["url"])) is not None:  # otra vez: pasó tiempo desde que se pidió
            raise ValueError(motivo)
        return {"url": fila["url"], "usuaria_id": tarea["usuaria_id"], "oferta_id": fila["oferta_id"]}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        texto = d.lector(estado["url"])
        if estado["oferta_id"] is not None:   # «Leer de nuevo»: se actualiza esa misma oferta (RF-11.29)
            r = servicio_ofertas.releer(d.engine, texto, estado["oferta_id"], estado["usuaria_id"])
            return {"oferta_id": r["id"]}
        r = servicio_ofertas.recibir(d.engine, texto, url=estado["url"], usuaria_id=estado["usuaria_id"])
        return {"oferta_id": r["id"]}

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_importaciones.marcar_leida(s, tarea["entidad_id"], estado["oferta_id"])

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        repo_importaciones.marcar_error(s, tarea["entidad_id"], MOTIVO_LECTURA)  # fijo: sin detalles


class _AnalizarEstilo:
    """Analiza cómo escribe la usuaria (entidad = id de la usuaria). Una llamada al modelo; solo se encola
    la primera vez o con el botón «Volver a analizar mi estilo» (RF-5.6d)."""

    def cargar(self, s, tarea: dict) -> dict:
        documentos = repo_estilo.documentos_con_entrevista(s)
        if not documentos:
            raise ValueError("no tienes documentos para analizar tu estilo")
        return {"documentos": documentos}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        return con_avance(analizar_estilo.crear(proveedor=d.proveedor), d).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        repo_estilo.guardar(s, tarea["usuaria_id"], GuiaEstilo.model_validate(estado["guia"]), "modelo")

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: el motivo queda en la tarea."""


class _PrepararEntrevista:
    """Prepara las preguntas de la entrevista (entidad = id de la usuaria; spec 016). Una llamada al modelo
    pequeño como mucho; un seguimiento sin novedades no llama y no guarda nada (RF-16.10)."""

    def cargar(self, s, tarea: dict) -> dict:
        estado = servicio_entrevista.datos_para_preparar(s)
        if estado is None:
            raise ValueError("no tienes un perfil para preparar tu entrevista")
        return estado

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        return con_avance(entrevista.crear(proveedor=d.proveedor), d).run(estado)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        servicio_entrevista.guardar_entrevista(s, tarea["usuaria_id"], estado)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: el motivo queda en la tarea y ella puede volver a pulsar «Empezar»."""


class _Sinonimos:
    """Las otras formas de los puestos marcados que aún no las tienen (entidad = id de la usuaria)."""

    def cargar(self, s, tarea: dict) -> dict:
        return {"puestos": servicio_sinonimos.pendientes(repo_perfiles.preferencias(s))}

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        if estado["puestos"]:
            r = SinonimosPuestos.run(EntradaSinonimos(puestos=estado["puestos"]), proveedor=d.proveedor)
            estado["otras"] = {x.puesto: x.otras for x in r.puestos}
        return estado

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        servicio_sinonimos.guardar(s, tarea["usuaria_id"], estado["puestos"], estado.get("otras", {}))

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Sin fila propia: la búsqueda sigue con la tabla y el motivo queda en la tarea."""


class _Envio:
    """Prepara un envío (entidad = id del envío): formulario, respuestas, PDF y puerta (spec 011)."""

    def cargar(self, s, tarea: dict) -> dict:
        return servicio_aplicar.cargar(s, tarea["entidad_id"])

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        if not estado["omitir"] and estado["envio"]["origen"] == "regla":
            estado["cumple_regla"] = servicio_aplicar.cumple_regla(d.engine, d.usuaria_id, estado)
        por = None if estado["omitir"] else servicio_aplicar.canal(
            d.engine, d.usuaria_id, estado["envio"]["id"])
        return servicio_aplicar.ejecutar(estado, d.proveedor, por)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        servicio_aplicar.guardar(s, tarea["usuaria_id"], estado)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        servicio_aplicar.no_preparado(s, tarea["entidad_id"])


class _EtiquetarCorreo:
    """Etiqueta un correo que casa con un envío y mueve lo que toque (spec 011, RF-11.19b). Entidad = id del
    correo."""

    def cargar(self, s, tarea: dict) -> dict:
        return servicio_respuestas.cargar(s, tarea["entidad_id"])

    def ejecutar(self, estado: dict, d: Dependencias) -> dict:
        return servicio_respuestas.clasificar(estado, d.proveedor)

    def guardar(self, s, tarea: dict, estado: dict) -> None:
        servicio_respuestas.aplicar(s, tarea["usuaria_id"], estado)

    def marcar_error(self, s, tarea: dict, motivo: str) -> None:
        """Queda sin etiqueta; ella ya tiene su copia."""


def _envio_tras_candidatura(s, tarea: dict) -> None:
    servicio_aplicar.tras_candidatura(s, tarea["usuaria_id"], tarea["entidad_id"])


MANEJADORES = {"envio": _Envio(), "sinonimos": _Sinonimos(),
               "etiquetar_correo": _EtiquetarCorreo(),
               "procesar_oferta": _ProcesarOferta(),
               "calificar_fuente": _CalificarFuente(), "perfilar": _Perfilar(),
               "clasificar_perfil": _ClasificarPerfil(),
               "recomendar": _Recomendar(), "puntuar_propias": _PuntuarPropias(),
               "puntuar_lote": _PuntuarLote(),
               "puntuar_una": _PuntuarUna(),
               "puntuar_correo": _PuntuarCorreo(),
               "candidatura": _Candidatura(), "releer": _Releer(), "leer_url": _LeerUrl(),
               "analizar_estilo": _AnalizarEstilo(), "preparar_entrevista": _PrepararEntrevista()}


def _margen_de_la_duena(engine: Engine, tarea: dict) -> presupuesto.Margen | None:
    """El margen de la dueña de la tarea al empezarla (RF-17.6, RF-18.10); None si no tiene dueña (catálogo,
    fuentes). Como solo corre una tarea por dueña (RF-18.1) y cada llamada ya está sumada, lo que ve es lo
    gastado por todas las anteriores."""
    with sesion_sistema(engine) as s:
        datos = {"u": tarea["usuaria_id"], "t": tarea["tipo"], "e": tarea["entidad_id"]}
        duena = s.execute(text("select duena_de_tarea(:u, :t, :e)"), datos).scalar_one()
    if duena is None:
        return None
    with sesion_de(engine, duena) as s:
        return presupuesto.margen(s, duena, tarea["tipo"], tarea["sola"],
                                  tarea["entidad_id"] if tarea["tipo"] == "candidatura" else None)


def _candidatura_trazada(engine: Engine, tarea: dict) -> int | None:
    """La candidatura cuyo texto se guarda al correr esta tarea (RF-17.53 y 17.54): la de una tarea
    `candidatura`, `releer` o `envio`, y solo si su dueña es administradora. Cualquier otra, ninguna."""
    usuaria = tarea["usuaria_id"]
    if not usuaria or tarea["tipo"] not in ("candidatura", "releer", "envio"):
        return None
    with sesion_de(engine, usuaria) as s:
        sub = s.execute(text("select google_sub from usuarias where id = :u"),
                        {"u": usuaria}).scalar_one_or_none()
        if not sub or sub not in ajustes().admins():
            return None
        if tarea["tipo"] == "envio":
            return s.execute(text("select candidatura_id from envios where id = :e"),
                             {"e": tarea["entidad_id"]}).scalar_one_or_none()
    return tarea["entidad_id"]


def procesar_una(engine: Engine, proveedor: Proveedor | None = None, *,
                 resolver: dominio.Resolvedor | None = dominio.resuelve,
                 descargador: descargar.Descargador = descargar.descargar_http,
                 lector: Callable[[str], str] = leer_enlace,
                 cliente_lotes: lotes_llm.ClienteLotes | None = None) -> str | None:
    """Procesa una tarea. Devuelve el estado final de la tarea o None si no había ninguna."""
    tarea = cola.reclamar(engine)
    if tarea is None:
        return None
    usuaria = tarea["usuaria_id"]

    def sesion():
        return sesion_de(engine, usuaria) if usuaria else sesion_sistema(engine)

    manejador = MANEJADORES.get(tarea["tipo"])
    error: Exception | None = None
    estado = None
    restante = float(tarea["tope_coste"]) - float(tarea["coste_acumulado"])
    margen = _margen_de_la_duena(engine, tarea)
    if margen is not None:
        restante = min(restante, margen.usd)
    sin_guardar: list = []  # llamadas cuyo guardado al terminar falló: se reintentan al final
    trazada = _candidatura_trazada(engine, tarea)

    def guardar_llamada(ll) -> None:
        """RF-18.7: el gasto de cada llamada queda escrito al terminarla, no al final de la tarea."""
        try:
            with sesion() as s:
                repo_tareas.registrar_llamadas(s, tarea["id"], [ll])
                repo_tareas.sumar_coste(s, tarea["id"], ll.coste)
                if trazada is not None and ll.textos is not None:
                    try:   # RF-17.59: si la traza falla, el gasto ya está y la candidatura sigue
                        with s.begin_nested():
                            repo_trazas.guardar(s, usuaria, trazada, *ll.textos)
                    except Exception as e:  # noqa: BLE001
                        log.error("no se pudo guardar la traza de una llamada (%s)", type(e).__name__)
        except Exception as e:  # noqa: BLE001 - no se pierde: se guarda al terminar
            log.error("no se pudo guardar el gasto de una llamada (%s)", type(e).__name__)
            sin_guardar.append(ll)

    captura = metricas.capturar(tope=restante, al_cerrar=guardar_llamada, con_textos=trazada is not None)
    with captura as llamadas, Latido(engine, tarea["id"]):
        try:
            if manejador is None:
                raise ValueError(f"tipo de tarea desconocido: {tarea['tipo']}")
            if margen is not None and margen.motivo:
                raise presupuesto.SinPresupuesto(presupuesto.mensaje(margen), margen.motivo, margen.vuelve)
            with sesion() as s:
                entrada = manejador.cargar(s, tarea)
                de_la_usuaria = servicio_contacto.para_el_modelo(s) if usuaria else None
            def avanzar(p: int) -> None:
                with sesion() as s2:
                    repo_tareas.avanzar(s2, tarea["id"], p)

            deps = Dependencias(proveedor, resolver, descargador, engine, tarea["entidad_id"], lector,
                                usuaria, tarea["id"], avanzar, cliente_lotes, restante)
            with contexto.de_usuaria(de_la_usuaria):   # RF-15.4: la puerta única tapa su nombre
                estado = manejador.ejecutar(entrada, deps)
        except Exception as e:  # noqa: BLE001 - cualquier fallo cuenta como intento fallido
            error = e
    coste = float(sum(ll.coste for ll in llamadas))
    acumulado = float(tarea["coste_acumulado"]) + coste

    with sesion() as s:  # el gasto ya está escrito llamada a llamada; aquí solo lo que no se pudo
        repo_tareas.registrar_llamadas(s, tarea["id"], sin_guardar)
        repo_tareas.sumar_coste(s, tarea["id"], float(sum(ll.coste for ll in sin_guardar)))
    return _cerrar_tarea(sesion, manejador, tarea, estado, error, acumulado)


def _cerrar_tarea(sesion, manejador, tarea: dict, estado, error, acumulado: float) -> str:
    if tarea["usuaria_id"]:   # F27 H5 (RF-15.10): si pidió la baja mientras corría, no se guarda nada suyo
        with sesion() as s:
            cerrada = s.execute(text("select cuenta_cerrada(:u)"), {"u": tarea["usuaria_id"]}).scalar_one()
        if cerrada:
            with sesion() as s:
                if manejador:
                    manejador.marcar_error(s, tarea, MOTIVO_CUENTA_CERRADA)
                repo_tareas.actualizar(s, tarea["id"], "error", 0.0, MOTIVO_CUENTA_CERRADA)
            return "error"
    motivo = None
    # Llegar al tope de lo que hace sola no es un fallo ni se avisa: lo puntuado ya está guardado (RF-17.13).
    # El flujo envuelve el corte en `ErrorDePaso`: se mira también lo gastado.
    if tarea["sola"] and error is not None and (acumulado > float(tarea["tope_coste"])
                                            or isinstance(error, metricas.TopeSuperado)):
        with sesion() as s:
            repo_tareas.actualizar(s, tarea["id"], "hecha")
        return "hecha"
    if (isinstance(error, presupuesto.SinPresupuesto) and tarea["tipo"] == "candidatura"
            and not isinstance(error, presupuesto.CuentaCerrada)):
        with sesion() as s:   # espera a mañana o guardada, sin error (RF-17.20)
            servicio_candidaturas.aplazar(s, tarea["usuaria_id"], tarea["entidad_id"], error.motivo)
            repo_tareas.actualizar(s, tarea["id"], "hecha")
        return "hecha"
    if isinstance(error, presupuesto.SinPresupuesto):
        motivo = str(error)
    elif isinstance(error, metricas.TopeSuperado) or (acumulado > float(tarea["tope_coste"])
                                                      and not tarea["sola"]):
        motivo = f"tope de coste superado ({acumulado:.6f} > {float(tarea['tope_coste']):.6f})"
    elif error is None:
        try:
            with sesion() as s:
                manejador.guardar(s, tarea, estado)
                final = manejador.estado_final(estado) if hasattr(manejador, "estado_final") else "hecha"
                if final == "hecha":   # «en_lote» ya lo dejó `guardar`; espera a que vuelva (spec 017, T23)
                    repo_tareas.actualizar(s, tarea["id"], "hecha")
            return final
        except Exception as e:  # noqa: BLE001 - un fallo al guardar no tumba al worker (RF-18.7)
            error = e
            motivo = f"no se pudo guardar el resultado: {motivo_seguro(e)}"
    elif isinstance(error, OfertaCerrada):
        motivo = MOTIVO_CERRADA
    elif tarea["intentos"] >= tarea["tope_reintentos"] or manejador is None:
        motivo = f"reintentos agotados ({tarea['intentos']}): {motivo_seguro(error)}"
    with sesion() as s:
        if motivo:
            motivo = motivo[:500]
            if manejador:
                manejador.marcar_error(s, tarea, motivo)
            repo_tareas.actualizar(s, tarea["id"], "error", 0.0, motivo)
            log.warning("tarea %s detenida: %s", tarea["id"], motivo)
            return "error"
        repo_tareas.actualizar(s, tarea["id"], "pendiente")
        return "pendiente"


@contextmanager
def periodica(engine: Engine, nombre: str):
    """Cerrojo de sesión de Postgres en una conexión propia (sin pooler): `True` si esta periódica puede
    correr aquí; `False` si otro `worker` la tiene. Si el `worker` muere, Postgres lo suelta al cerrar
    la conexión."""
    clave = {"k": CERROJOS[nombre]}
    with engine.connect() as c:
        libre = c.execute(text("select pg_try_advisory_lock(:k)"), clave).scalar_one()
        try:
            yield libre
        finally:
            if libre:
                c.execute(text("select pg_advisory_unlock(:k)"), clave)
            c.commit()


def _reloj() -> datetime:
    return datetime.now(UTC)


def _alertas(engine: Engine, reloj: Callable[[], datetime]) -> None:
    alertas.comprobar(engine, ajustes())


def _aplazadas(engine: Engine, reloj: Callable[[], datetime]) -> None:
    servicio_ofertas.encolar_propias_aplazadas(engine)
    servicio_cv.rehacer_aplazados(engine)
    servicio_candidaturas.preparar_en_espera(engine)


def _programadas(engine: Engine, reloj: Callable[[], datetime]) -> None:
    if n := programador.comprobar(engine, reloj()):
        log.info("%s ejecución(es) de ingesta programadas", n)
    with sesion_sistema(engine) as s:  # lo que caduca no espera a la pasada de su fuente
        repo_vigencia.cerrar_caducadas(s)
        repo_vigencia.cerrar_alertas(s)
        repo_vigencia.borrar_cerradas(s)
    servicio_alertas.cruzar(engine)   # lo que la pasada trajo y ya estaba en una alerta (RF-11.36e2)


def _lotes(engine: Engine, reloj: Callable[[], datetime]) -> None:
    if cliente := lotes.cliente_por_defecto():
        if ajustes().horma_ingesta_lotes:
            lotes.avanzar(engine, cliente)
        lotes.recoger_de_usuarias(engine, cliente)   # los de las usuarias, vaya o no la ingesta por lotes
        if ajustes().lotes_usuarias and (n := servicio_lotes_usuarias.encolar_del_dia(engine)):
            log.info("%s lote(s) del día encolados para usuarias", n)
        lotes.borrar_pendientes(engine, cliente)   # lo anotado se borra aunque no se mande más (RF-17.45)


def _barrido_lotes(engine: Engine, reloj: Callable[[], datetime]) -> None:
    """Una vez al día, los lotes de Anthropic que Horma no tiene anotados (RF-17.45). Solo con los lotes de
    las usuarias encendidos: cuenta con que el espacio de Anthropic es solo de este Horma."""
    if ajustes().lotes_usuarias and (cliente := lotes.cliente_por_defecto()):
        if n := lotes.barrido(engine, cliente):
            log.info("Barrido de lotes: %s sin anotar, a cancelar y borrar", n)


def _vigia(engine: Engine, reloj: Callable[[], datetime]) -> None:
    candidatas = vigia_candidatas.cargar() if ajustes().vigia_candidatas else None
    if servicio_vigia.revisar(engine, token_apify=ajustes().apify_token, candidatas=candidatas):
        log.info("Informe del vigía de hoy guardado")


def _plazos(engine: Engine, reloj: Callable[[], datetime]) -> None:
    """Borra lo que pasó su plazo: llamadas al modelo de más de 12 meses; tareas e importaciones terminadas
    de más de 90 días (RF-15.26); trazas de más de 30 días (RF-17.58). Solo cuenta lo borrado, nunca el
    contenido."""
    with sesion_sistema(engine) as s:
        n = s.execute(text("select * from borrar_vencidos(:a)"), {"a": reloj()}).one()
    log.info("Plazos: %s llamadas, %s tareas, %s importaciones, %s trazas borradas", *n)
    if m := servicio_avisame.borrar_vencidos(engine, reloj()):  # a los 6 meses (spec 021, RF-21.55)
        log.info("Plazos: %s correos de «Avísame» borrados", m)


def _bajas(engine: Engine, reloj: Callable[[], datetime]) -> None:
    """Borra las cuentas que pasaron su plazo de baja (RF-15.11). Solo cuenta cuántas."""
    if n := servicio_cuenta.borrar_vencidas(engine, reloj()):
        log.info("Bajas: %s cuentas borradas", n)


def _inactividad(engine: Engine, reloj: Callable[[], datetime]) -> None:
    """Anota el aviso a las cuentas con 12 meses sin entrar (RF-15.16)."""
    if n := servicio_cuenta.avisar_inactivas(engine, reloj()):
        log.info("Inactividad: %s cuentas avisadas", n)


def _envios(engine: Engine, reloj: Callable[[], datetime]) -> None:
    servicio_tanda.ciclo(engine)
    servicio_aplicar.avanzar(engine)
    servicio_respuestas.avisar_sin_confirmar(engine, reloj())


def _buzon(engine: Engine, reloj: Callable[[], datetime]) -> None:
    servicio_correo.recoger(engine)


def _cobro(engine: Engine, reloj: Callable[[], datetime]) -> None:
    if n := servicio_cobro.caducar(engine):
        log.info("Cobro: %s compras caducadas", n)
    servicio_cobro.enviar_pendientes(engine)
    servicio_cobro.reintentar_devoluciones(engine, crear_stripe(ajustes()))
    servicio_cobro.avisar_fin_de_pase(engine, reloj())


def _correos_vencidos(engine: Engine, reloj: Callable[[], datetime]) -> None:
    """Vacía los correos de más de 30 días y mira si el buzón calla (RF-11.19d, 11.23b)."""
    servicio_correo.limpiar(engine)


def _correo_ofertas(engine: Engine, reloj: Callable[[], datetime]) -> None:
    servicio_correo_ofertas.revisar(engine, reloj())


@dataclass(frozen=True)
class Periodica:
    """Una tarea periódica del `worker` (RF-10.23): su nombre, su cerrojo (RF-18.4), cada cuántos segundos y
    qué hace dentro del cerrojo. Con varios `worker`, cada una corre en uno solo y una vez por turno."""

    nombre: str
    cerrojo: int
    cada: Callable[[], float]
    hacer: Callable[[Engine, Callable[[], datetime]], None]
    fallo: str   # cómo se dice en el registro; nunca lleva datos, solo el tipo del error


_CADA_ALERTA = lambda: ajustes().alerta_intervalo_min * 60  # noqa: E731 - el ajuste se lee al comprobar
_MINUTOS, _HORA, _DIA = 300.0, 3600.0, 86400.0

# El orden es el de cada vuelta del bucle. Un fallo en una no para las demás ni el `worker`.
PERIODICAS = (
    Periodica("plazos", 1800108, lambda: _DIA, _plazos, "No se pudieron aplicar los plazos"),
    Periodica("bajas", 1800109, lambda: _DIA, _bajas, "No se pudieron borrar las cuentas vencidas"),
    Periodica("inactividad", 1800110, lambda: _DIA, _inactividad, "No se pudo comprobar la inactividad"),
    Periodica("vigia", 1800107, lambda: _HORA, _vigia, "No se pudo hacer el informe del vigía"),
    Periodica("lotes", 1800106, lambda: _MINUTOS, _lotes, "No se pudo avanzar el análisis por lotes"),
    Periodica("programadas", 1800105, lambda: _MINUTOS, _programadas, "No se pudo programar la ingesta"),
    Periodica("alertas", 1800103, _CADA_ALERTA, _alertas, "No se pudieron comprobar las alertas"),
    Periodica("aplazadas", 1800104, _CADA_ALERTA, _aplazadas,
              "No se pudieron encolar las tareas aplazadas"),
    Periodica("envios", 1800111, lambda: 60.0, _envios, "No se pudieron avanzar los envíos"),
    Periodica("buzon", 1800112, lambda: _MINUTOS, _buzon, "No se pudo leer el buzón"),
    Periodica("correos_vencidos", 1800113, lambda: _DIA, _correos_vencidos,
              "No se pudieron limpiar los correos"),
    Periodica("cobro", 1800114, lambda: _MINUTOS, _cobro, "No se pudieron revisar las compras"),
    Periodica("correo_ofertas", 1800115, lambda: _MINUTOS, _correo_ofertas,
              "No se pudo preparar el correo de ofertas"),
    Periodica("barrido_lotes", 1800116, lambda: _DIA, _barrido_lotes, "No se pudo hacer el barrido de lotes"),
)
CERROJOS = {p.nombre: p.cerrojo for p in PERIODICAS}
_POR_NOMBRE = {p.nombre: p for p in PERIODICAS}


def comprobar(nombre: str, engine: Engine, ultima: float | None, ahora: float,
              reloj: Callable[[], datetime] = _reloj) -> float | None:
    """Corre la periódica `nombre` si han pasado sus segundos desde `ultima` y nadie más la tiene. Devuelve
    el instante de la última comprobación. Un fallo se registra y no para el `worker`: se reintenta en su
    turno."""
    p = _POR_NOMBRE[nombre]
    if ultima is not None and ahora - ultima < p.cada():
        return ultima
    try:
        with periodica(engine, nombre) as libre:
            if libre:
                p.hacer(engine, reloj)
    except Exception as e:  # noqa: BLE001
        log.error("%s (%s)", p.fallo, type(e).__name__)
    return ahora


def servir(engine: Engine, parar: threading.Event,
           procesar: Callable[[Engine], str | None] = procesar_una) -> None:
    """El bucle del `worker`. Con la orden de parar (RF-18.3) termina la tarea en curso, no reclama
    otra y sale; sin tarea, sale al momento."""
    ultimas: dict[str, float | None] = dict.fromkeys(_POR_NOMBRE)
    while not parar.is_set():
        for nombre in _POR_NOMBRE:
            ultimas[nombre] = comprobar(nombre, engine, ultimas[nombre], time.monotonic())
        if procesar(engine) is None:
            parar.wait(1.0)


def main() -> None:
    configurar_logs()
    engine = motor()
    log.info("worker en marcha")
    # Las tareas sin latido vuelven solas a la cola (reclamar_tarea, RF-18.2): arrancar no toca las de otro.
    if not alertas.correo_configurado(ajustes()):
        log.warning("SMTP_HOST o ALERTAS_CORREO sin configurar: las alertas solo salen en pantalla y log")
    parar = threading.Event()
    for senal in (signal.SIGTERM, signal.SIGINT):
        signal.signal(senal, lambda *_: parar.set())
    servir(engine, parar)
    log.info("worker parado")


if __name__ == "__main__":
    main()
