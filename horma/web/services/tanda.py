"""La tanda diaria (spec 011, bloque H: RF-11.21 a 11.22c). El programador del worker llama a `ciclo` cada
minuto; cada paso queda anotado por usuaria y día en `tandas_envio`, así que repetirlo no repite nada.

La víspera desde las 15:00 prepara lo que entra por la regla, desde las 18:00 avisa, y a la hora de la tanda
marca lo que sale hoy. Enviarlo es de `aplicar.avanzar`, uno a uno: así «Parar todo» corta el siguiente."""
import logging
from datetime import UTC, datetime, time

from sqlalchemy import Engine, text

from horma.config import ajustes
from horma.tools.horario_tanda import local, proxima, toca_hoy, vispera
from horma.tools.regla_envio import TOPE_DE_FABRICA, empresa_norm
from horma.web import alertas, correo_usuaria, legal
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import envios as repo
from horma.web.services import candidaturas, portales, presupuesto
from horma.web.services import envios as servicio_envios

log = logging.getLogger("horma.envios")
PREPARAR_DESDE = time(15, 0)
AVISAR_DESDE = time(18, 0)
HUSO = "Europe/Madrid"
PORQUE = ("empresa", "oferta", "textos", "otro")   # lo que se pregunta al parar una
MUESTRA, MINIMO, PARTE = 20, 5, 0.2   # con más de una de cada cinco paradas, se propone pausar


class NoExiste(Exception):
    """Ese envío no es suyo o ya no se puede parar."""


def ciclo(engine: Engine, ahora: datetime | None = None) -> None:
    ahora = ahora or datetime.now(UTC)
    portales.vigilar(engine, ahora)
    with sesion_sistema(engine) as s:
        filas = repo.horarios(s)
        apagado = repo.apagado_general(s)
    if apagado:
        return
    fallos = 0
    for f in filas:
        try:
            _de_una(engine, f, ahora)
        except Exception as e:  # noqa: BLE001 - el fallo de una no para a las demás
            fallos += 1
            log.error("tanda no completada (%s)", type(e).__name__)
    if fallos:
        with sesion_sistema(engine) as s:
            alertas.avisar_ingesta(s, "envio_tanda", "tanda", fallos, 0)


def _de_una(engine: Engine, fila: dict, ahora: datetime) -> None:
    usuaria_id, dias = fila["usuaria_id"], fila["dias"]
    aqui = local(ahora, fila["huso"] or HUSO)
    if manana := vispera(aqui, dias, PREPARAR_DESDE):
        with sesion_de(engine, usuaria_id) as s:
            preparada = repo.tanda(s, manana).get("preparada_en")
        if not preparada:
            _preparar_regla(engine, usuaria_id)
            with sesion_de(engine, usuaria_id) as s:
                repo.marcar_tanda(s, usuaria_id, manana, "preparada_en", ahora)
    if manana := vispera(aqui, dias, AVISAR_DESDE):
        _avisar(engine, usuaria_id, manana, fila["hora"], ahora)
    if hoy := toca_hoy(aqui, fila["hora"], dias):
        _lanzar(engine, usuaria_id, hoy, fila["huso"] or HUSO, ahora)


def _preparar_regla(engine: Engine, usuaria_id: int) -> None:
    """Crea la candidatura y el envío de lo que hoy cumple la regla, hasta el tope (RF-11.3 y 11.4). Solo
    ofertas con el texto completo: las de extracto las prepara ella, que decide si se lee la original."""
    with sesion_de(engine, usuaria_id) as s:
        regla = repo.ver(s) or {}
        if not (regla.get("activo") and not regla.get("pausado")
                and repo.consentido(s, "envio", legal.VERSION_ENVIO)):
            return
        hueco = regla.get("tope_diario", TOPE_DE_FABRICA) - repo.en_marcha(s)
    if hueco <= 0:
        return
    entran = servicio_envios.que_entraria(engine, usuaria_id)
    empresas: set[str] = set()
    for oferta in sorted(entran, key=lambda o: -o["nota"]):
        if hueco <= 0:
            return
        empresa = empresa_norm(oferta["empresa"]) if oferta["empresa"] else None
        if empresa in empresas:
            continue
        with sesion_de(engine, usuaria_id) as s:
            entera = not s.execute(text("select sin_texto_completo from ofertas where id = :i"),
                                   {"i": oferta["id"]}).scalar_one()
        if not entera:
            continue
        try:
            hecha = candidaturas.crear(engine, usuaria_id, oferta["id"])
        except presupuesto.SinPresupuesto:
            return
        except candidaturas.ErrorCandidatura:
            continue
        with sesion_de(engine, usuaria_id) as s:
            repo.crear_envio(s, usuaria_id, hecha["id"], "regla")
        hueco -= 1
        if empresa:
            empresas.add(empresa)


def texto_del_aviso(hora: time, filas: list[dict]) -> tuple[str, str]:
    cuantas = "esta candidatura" if len(filas) == 1 else f"estas {len(filas)}"
    asunto = f"Mañana a las {hora:%H:%M} Horma envía {cuantas}"
    lineas = []
    for f in filas:
        lineas.append(f"- {f['titulo'] or 'Oferta sin título'} · {f['empresa'] or 'Empresa sin indicar'}")
        if f["enlace_politica"]:
            lineas.append(f"  Política de privacidad de la empresa: {f['enlace_politica']}")
    cuerpo = "\n".join([asunto + ":", "", *lineas, "",
                        "Para parar alguna o todas, entra en Horma, en Candidaturas, antes de esa hora.",
                        "Modo de prueba: no se envía nada a ninguna empresa."])
    return asunto, cuerpo


def _avisar(engine: Engine, usuaria_id: int, fecha, hora: time, ahora: datetime) -> None:
    """Una vez por tanda, cuando lo de la regla ya está preparado (RF-11.21b)."""
    with sesion_de(engine, usuaria_id) as s:
        if repo.tanda(s, fecha).get("aviso_en") or repo.por_regla_preparando(s):
            return
        regla = repo.ver(s) or {}
        filas = repo.sin_avisar(s, regla.get("tope_diario", TOPE_DE_FABRICA))
        if not filas:
            return
        repo.avisados(s, [f["id"] for f in filas], ahora)
        repo.marcar_tanda(s, usuaria_id, fecha, "aviso_en", ahora)
        correo = repo_contacto.ver(s).correo
    if correo:
        correo_usuaria.enviar(correo, *texto_del_aviso(hora, filas))


def _lanzar(engine: Engine, usuaria_id: int, fecha, huso: str, ahora: datetime) -> None:
    """Una tanda por usuaria y día: lo que llegue después espera a la siguiente."""
    with sesion_de(engine, usuaria_id) as s:
        if repo.tanda(s, fecha).get("lanzada_en"):
            return
        tope = (repo.ver(s) or {}).get("tope_diario", TOPE_DE_FABRICA)
        repo.meter_en_la_tanda(s, fecha, tope - repo.enviados_hoy(s, huso))
        repo.marcar_tanda(s, usuaria_id, fecha, "lanzada_en", ahora)


def parar(engine: Engine, usuaria_id: int, envio_id: int, porque: str) -> dict:
    """«Parar» de una (RF-11.22c). Devuelve si conviene proponerle pausar la regla."""
    with sesion_de(engine, usuaria_id) as s:
        envio = repo.envio(s, envio_id)
        if envio is None or envio["estado"] not in ("preparando", "pendiente_de_ti", "en_tanda"):
            raise NoExiste
        repo.parar(s, envio_id, porque, datetime.now(UTC))
        repo.borrar_datos_de(s, envio_id)
        ultimos = repo.ultimos_de_la_regla(s, MUESTRA)
        regla = repo.ver(s) or {}
    muchas = len(ultimos) >= MINIMO and sum(ultimos) / len(ultimos) > PARTE
    return {"proponer_pausa": bool(muchas and regla.get("activo") and not regla.get("pausado"))}


def bloque(engine: Engine, usuaria_id: int, ahora: datetime | None = None) -> dict:
    """«Horma envía por ti» de Candidaturas (RF-11.22)."""
    ahora = ahora or datetime.now(UTC)
    with sesion_sistema(engine) as s:
        apagado = repo.apagado_general(s)
    with sesion_de(engine, usuaria_id) as s:
        regla = repo.ver(s)
        if regla is None:
            return {"mostrar": False}
        aqui = local(ahora, regla["huso"])
        lanzada = bool(repo.tanda(s, aqui.date()).get("lanzada_en"))
        dia = proxima(aqui, regla["dias"], lanzada)
        return {
            "nombre": repo_contacto.ver(s).nombre or "",
            "modo": ajustes().horma_envio_modo,
            "mostrar": repo.consentido(s, "envio", legal.VERSION_ENVIO), "apagado": apagado,
            "activo": regla["activo"], "pausado": regla["pausado"],
            "enviadas_hoy": repo.enviados_hoy(s, regla["huso"]), "tope": regla["tope_diario"],
            "hora": f"{regla['hora']:%H:%M}", "proxima": dia.isoformat() if dia else None,
            "es_hoy": dia == aqui.date(), "es_manana": dia is not None and (dia - aqui.date()).days == 1,
        }
