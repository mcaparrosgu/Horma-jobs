"""Recomendaciones: puntuar lo que falta, listar, descartar y corregir (RF-2.11 a 2.13, RF-8.4 a 8.6)."""
import json

from sqlalchemy import Engine, text

from horma import marca
from horma.config import ajustes
from horma.schemas.match import sin_frase_de_franja, veredicto
from horma.schemas.perfil import CAMPO_PROPUESTA, PreguntaPendiente
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.eliminatorios import eliminatorios
from horma.tools.evaluar_condiciones import faltas
from horma.tools.huella_perfil import huella_compatibilidad
from horma.tools.lexico_genero import en_genero
from horma.tools.nivel_pedido import pide_menos
from horma.tools.no_consta import no_consta_del_todo
from horma.tools.normalizar_oferta import normalizar_oferta, por_hora
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import candidaturas as repo_candidaturas
from horma.web.repositories import descartes, perfiles, tareas
from horma.web.repositories import matches as repo
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.services import presupuesto

CATALOGO_MAX = 150
EN_VIVO_AL_ABRIR = 10   # RF-17.39b: con pase y lotes, lo que se puntúa en vivo al abrir Ofertas (D-378)


class SinPerfil(Exception):
    """Aún no hay perfil."""


class OfertaNoExiste(Exception):
    """La oferta no existe o no es suya (RLS)."""


class SinPlan(Exception):
    """«Puntuar ahora» sin pase ni saldo de paquete (RF-17.11b)."""


class YaPuntuada(Exception):
    """Esa oferta ya tiene nota o se está puntuando."""


class CandidaturaAbierta(Exception):
    """No se puede descartar una oferta con candidatura abierta (RF-8.6)."""


class SinNota(Exception):
    """La oferta aún no tiene match, o no tiene corrección."""


def recomendar(engine: Engine, usuaria_id: int, motivo_pedido: str) -> dict:
    """Puntúa lo que falta sin botón (RF-8.5). Devuelve `{tarea_id}` o `{tarea_id: None, motivo}`."""
    a = ajustes()
    with sesion_de(engine, usuaria_id) as s:
        if motivo_pedido == "abrir":   # abrir Ofertas es entrar (RF-17.39): cuenta para los lotes del día
            s.execute(text("update usuarias set ultima_entrada = now() where id = :u"), {"u": usuaria_id})
        fila = perfiles.vigente(s)
        if fila is None:
            return {"tarea_id": None, "motivo": "sin_perfil"}
        if en_curso := tareas.activas(s, usuaria_id, ["recomendar"]):
            return {"tarea_id": en_curso[0]["id"], "motivo": "en_marcha"}
        if motivo_pedido == "abrir":
            ultima = tareas.ultima(s, usuaria_id, "recomendar")
            if ultima and ultima["hace_s"] < a.intervalo_recomendar_min * 60:
                return {"tarea_id": None, "motivo": "reciente"}
        prefs = perfiles.preferencias(s).model_copy(
            update={"rango_min": 40, "rango_max": 100, "orden": "compatibles"})
        taxonomia = perfiles.perfil_modelo(fila).taxonomia
        huella = huella_compatibilidad(perfiles.perfil_modelo(fila))
        excluir = repo.puntuadas(s, huella) + descartes.ids(s)
        if not repo.ids_candidatas(s, buscar_ofertas(prefs, taxonomia, excluir_ids=excluir, limite=1)):
            return {"tarea_id": None, "motivo": "sin_pendientes"}
        # El gratuito puntúa sus más parecidas una sola vez; con pase, solo lo de abrir es «sola» (RF-17.11).
        gratuito = presupuesto.periodo(s, usuaria_id).plan == "gratuito"
        if gratuito and s.execute(text("select puntuadas_gratis_en from usuarias where id = :u"),
                                  {"u": usuaria_id}).scalar_one():
            return {"tarea_id": None, "motivo": "sin_plan"}
        con_lotes = (motivo_pedido == "abrir" and a.lotes_usuarias
                     and presupuesto.periodo(s, usuaria_id).plan == "pase")
        lote = tareas.lote_activo(s) if con_lotes else None
        if lote and (lote["estado"] != "en_lote" or lote["vivo"]):   # RF-17.42: las 10, una vez por lote
            return {"tarea_id": None, "motivo": "en_lote"}
        try:
            tarea = presupuesto.encolar(
                s, usuaria_id, "recomendar", fila["id"], a.tope_coste_recomendar, a.tope_reintentos_tarea,
                sola=gratuito or (motivo_pedido == "abrir" and not con_lotes),   # las 10 con lotes, no «sola»
                limite=EN_VIVO_AL_ABRIR if con_lotes else None)
        except presupuesto.SinPresupuesto as e:
            # Agotado solo el tope de lo que hace sola, no hay mensaje de bloqueo (RF-17.13).
            return {"tarea_id": None, "motivo": "tope_propio" if e.motivo == "sola" else "presupuesto"}
        if gratuito:
            s.execute(text("update usuarias set puntuadas_gratis_en = now() where id = :u"),
                      {"u": usuaria_id})
        if con_lotes:
            _lote_tras_las_diez(s, usuaria_id, lote, a)
    return {"tarea_id": tarea, "perfil_version": fila["version"]}


def _lote_tras_las_diez(s, usuaria_id: int, lote: dict | None, a) -> None:
    """RF-17.39b y 17.42: tras las 10 en vivo, lo demás va por lote; con uno sin volver, se anota que ya se
    hicieron. Sin margen en «lo que Horma hace sola», no hay mensaje (RF-17.13): solo no sale el lote."""
    if lote:
        tareas.marcar_vivo(s)
        return
    try:
        presupuesto.encolar(s, usuaria_id, "puntuar_lote", usuaria_id, a.tope_coste_puntuar_lote,
                            a.tope_reintentos_tarea, sola=True)
    except presupuesto.SinPresupuesto:
        pass


def puntuar_ahora(engine: Engine, usuaria_id: int, oferta_id: int) -> int:
    """«Puntuar ahora» (RF-8.5e): solo esa oferta. Sin presupuesto, `SinPresupuesto`."""
    a = ajustes()
    with sesion_de(engine, usuaria_id) as s:
        fila = perfiles.vigente(s)
        if fila is None:
            raise SinPerfil
        if not repo_ofertas.visible(s, oferta_id):
            raise OfertaNoExiste
        if not presupuesto.puede_puntuar(s, usuaria_id):
            raise SinPlan
        if oferta_id in repo.puntuadas_de(s, huella_compatibilidad(perfiles.perfil_modelo(fila)),
                                          oferta_id) or tareas.sin_terminar(s, "puntuar_una", oferta_id):
            raise YaPuntuada
        return presupuesto.encolar(s, usuaria_id, "puntuar_una", oferta_id, a.tope_coste_puntuar_una,
                                   a.tope_reintentos_tarea)


def en_su_genero(filas: list[dict], genero: str | None) -> list[dict]:
    """Lo que el modelo escribió sobre la copia («/a») se enseña en su género (RF-12.19, RF-12.30f)."""
    for f in filas:
        for campo in ("explicacion", "cita_perfil"):
            if f.get(campo):
                f[campo] = en_genero(f[campo], genero)
    return filas


def listar(engine: Engine, usuaria_id: int) -> list[dict]:
    """Todo lo que pasa «Qué buscas», con su nota (o «sin puntuar»), su candidatura y si está descartada."""
    with sesion_de(engine, usuaria_id) as s:
        prefs = perfiles.preferencias(s)
        vigente = perfiles.vigente(s)
        perfil = perfiles.perfil_modelo(vigente) if vigente else None
        taxonomia = perfil.taxonomia if perfil else None
        ids = repo.ids_candidatas(s, buscar_ofertas(prefs, taxonomia))
        huella = huella_compatibilidad(perfil) if perfil else None
        filas = en_su_genero(repo.listado(s, ids, huella), perfil.genero_puestos if perfil else None)
        completas = repo_ofertas.completas(s, ids)
        frases = repo_ofertas.frases_de_sueldo(s, ids)
        for f in filas:  # RF-12.17, 12.25 y 12.36: al pedir la lista, sin guardar nada ni tocar la nota
            f["pide_menos"] = pide_menos(f["relacion"], f["nivel"], taxonomia.nivel if taxonomia else None)
            tuya = (f["correccion"] or {}).get("nota")
            f["nota_usuaria"] = tuya   # su nota manda en su lista (RF-12.26)
            nota = f["nota"] if tuya is None else tuya
            f["veredicto"] = None if f["nota"] is None else veredicto(nota)
            if f["explicacion"]:   # las guardadas antes del 10-dic traen una frase delante (RF-12.18)
                f["explicacion"] = sin_frase_de_franja(f["explicacion"])
            frase = frases.get(f["id"], "")
            f["salario_por_hora"] = por_hora(frase)
            f["cuenta_propia"] = (f["id"] in completas   # D-323
                                  and normalizar_oferta(completas[f["id"]]).tipo_contrato == "freelance")
            f["faltas"] = (faltas(completas[f["id"]], prefs, frase, taxonomia.familia if taxonomia else None)
                           if f["id"] in completas else [])
            hay = bool(vigente) and f["id"] in completas
            f["eliminatorios"] = (eliminatorios(completas[f["id"]], vigente["datos"],
                                                vigente["cv_maestro"] or "") if hay else [])  # RF-13.23
            marcas = f.pop("marcas")   # RF-12.40: sale de las marcas guardadas, sin llamar al modelo
            f["no_consta"] = ([] if f["id"] not in completas or f["retirada"] else no_consta_del_todo(
                marcas, completas[f["id"]].requisitos, f["explicacion"] or "", f["eliminatorios"],
                f["veredicto"]))
    with sesion_sistema(engine) as s:
        repo_ofertas.marcar_fuente_desconocida(filas, s)
    return filas


def descartar(engine: Engine, usuaria_id: int, oferta_id: int) -> None:
    with sesion_de(engine, usuaria_id) as s:
        if not repo_ofertas.visible(s, oferta_id):
            raise OfertaNoExiste
        if repo_candidaturas.hay_viva(s, oferta_id):
            raise CandidaturaAbierta
        descartes.descartar(s, usuaria_id, oferta_id)


def recuperar(engine: Engine, usuaria_id: int, oferta_id: int) -> None:
    with sesion_de(engine, usuaria_id) as s:
        descartes.recuperar(s, oferta_id)


def corregir(engine: Engine, usuaria_id: int, oferta_id: int, correccion: dict) -> dict:
    """Se guarda junto al match; no entra en `evals/` hasta que Mar lo revise (P4). Sin número, conserva la
    nota que ya había puesto y, si el motivo va vacío, también su motivo (D-119). Devuelve lo guardado."""
    with sesion_de(engine, usuaria_id) as s:
        m = repo.uno(s, oferta_id)
        if m is None:
            raise SinNota
        antes = (repo.corregida(s, oferta_id) or {}).get("correccion") or {}
        if correccion["nota"] is None and antes.get("nota") is not None:
            correccion = {**correccion, "nota": antes["nota"],
                          "comentario": correccion["comentario"] or antes["comentario"]}
        repo.guardar_correccion(s, oferta_id, m["perfil_version"],
                                json.dumps(correccion, ensure_ascii=False))
    return correccion


def quitar_correccion(engine: Engine, usuaria_id: int, oferta_id: int) -> None:
    """«Quitar mi valoración» (D-118): vuelve la de Horma."""
    with sesion_de(engine, usuaria_id) as s:
        if not repo.quitar_correccion(s, oferta_id):
            raise SinNota


PREGUNTA_PROPUESTA = "Añadiste esta información en una oferta. ¿La guardas también en tu perfil?"


def proponer_al_perfil(engine: Engine, usuaria_id: int, oferta_id: int) -> None:
    """«Sí, revisarla» (RF-10.15d): la información de la corrección queda en «Por resolver» del perfil vigente
    como propuesta (campo `propuesta`, con el texto en `opciones`). Sin versión nueva y sin modelo: no entra
    en el perfil hasta que ella la confirme con `services.perfil.responder`. Repetirla no la duplica."""
    with sesion_de(engine, usuaria_id) as s:
        informacion = repo.informacion_de(s, oferta_id)
        if informacion is None:
            raise SinNota
        fila = perfiles.vigente(s)
        if fila is None:
            raise SinPerfil
        pendientes = list(fila["preguntas_pendientes"] or [])
        if any(p["campo"] == CAMPO_PROPUESTA and p.get("opciones") == [informacion] for p in pendientes):
            return
        nueva = PreguntaPendiente(campo=CAMPO_PROPUESTA, motivo="falta", pregunta=PREGUNTA_PROPUESTA,
                                  opciones=[informacion])
        perfiles.guardar_pendientes(s, fila["id"], [*pendientes, nueva.model_dump(mode="json")])


def exportar(engine: Engine, usuaria_id: int, oferta_id: int) -> dict:
    """El caso corregido, con el formato de `evals/recomendacion/casos/` (entrada y esperado)."""
    with sesion_de(engine, usuaria_id) as s:
        m = repo.corregida(s, oferta_id)
        if m is None:
            raise SinNota
        fila = perfiles.por_version(s, m["perfil_version"])
        oferta = repo_ofertas.completas(s, [oferta_id]).get(oferta_id)
        prefs = perfiles.preferencias(s)
    perfil = perfiles.perfil_modelo(fila).model_copy(update={"instrucciones_embebidas": []})
    c = m["correccion"]
    return {marca.CLAVE: marca.MARCA,
            "entrada": {"perfil": perfil.model_dump(mode="json"),
                        "preferencias": prefs.model_dump(mode="json"),
                        "oferta": oferta.model_dump(mode="json") if oferta else None},
            "esperado": {"nota": c["nota"] if c.get("nota") is not None else m["nota"],
                         "condiciones": m["condiciones"], "motivo": c["comentario"]},
            "modelo": {"nota": m["nota"], "condiciones": m["condiciones"],
                       "explicacion": m["explicacion"]}}


def catalogo_comun(engine: Engine) -> list[dict]:
    """Las ofertas recomendables y procesadas del catálogo común, sin ningún dato personal."""
    with sesion_sistema(engine) as s:
        ids = repo_ofertas.ids_recomendables_comunes(s, CATALOGO_MAX)
        completas = repo_ofertas.completas(s, ids)
    return [{"oferta_id": i, "oferta": completas[i].model_dump(mode="json")} for i in ids if i in completas]
