"""Lo que llega a una dirección de Horma (spec 011, bloque G: RF-11.18b a 11.19d).

Una alerta de empleo reconocida deja sus ofertas y no se copia (bloque I; D-308). Lo demás se le copia a su
correo y, si casa por código con un envío suyo, se guarda junto a él con un evento de origen `correo`. Lo que
no casa no se guarda ni llega a ningún modelo. Etiquetarlo es de `respuestas` (bloque G2), apagado de
fábrica."""
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from horma.config import Ajustes, ajustes
from horma.tools.alertas.reconocer import reconocer
from horma.tools.emparejar_correo import emparejar
from horma.web import alertas, correo_usuaria
from horma.web.buzon import crear
from horma.web.buzon.base import Buzon, Correo, componer_copia, leer_correo
from horma.web.canales.guardia import EnvioBloqueado, exigir_correo
from horma.web.db import sesion_de, sesion_sin_usuaria, sesion_sistema
from horma.web.repositories import candidaturas as repo_candidaturas
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import correo as repo
from horma.web.services import alertas as alertas_empleo
from horma.web.services import respuestas

log = logging.getLogger("horma.correo")
NOTA = "Ha llegado un correo de la empresa"


def _nombre(clave: str) -> str:
    """El mismo correo llega por el aviso web y por S3 con la misma clave de objeto."""
    return clave.rsplit("/", 1)[-1]


def _avisar(engine: Engine, tipo: str, valor: float, umbral: float, detalle: str = "buzón") -> None:
    with sesion_sistema(engine) as s:
        alertas.avisar_ingesta(s, tipo, detalle, valor, umbral)


def procesar_correo(engine: Engine, buzon: Buzon, clave: str, crudo: bytes,
                    destinatarios: tuple[str, ...] | None = None, ahora: datetime | None = None,
                    a: Ajustes | None = None) -> None:
    """Repetirlo no repite nada. Si la copia falla, lanza y se reintenta."""
    a, ahora = a or ajustes(), ahora or datetime.now(UTC)
    correo = leer_correo(crudo)
    dominio = "@" + a.horma_dominio_correo.casefold()
    partes = [d.casefold().removesuffix(dominio) for d in (destinatarios or correo.destinatarios)
              if d.casefold().endswith(dominio)]
    for parte in dict.fromkeys(partes):
        with sesion_sin_usuaria(engine) as s:
            duena = repo.de_quien(s, parte)
        if duena:
            _de_una(engine, buzon, f"{_nombre(clave)}:{parte}", crudo, correo, parte + dominio, duena,
                    ahora, a)
    with sesion_sistema(engine) as s:
        repo.dar_por_tratado(s, _nombre(clave), ahora)


def _de_una(engine: Engine, buzon: Buzon, clave: str, crudo: bytes, correo: Correo, direccion: str,
            duena: dict, ahora: datetime, a: Ajustes) -> None:
    usuaria_id = duena["usuaria_id"]
    with sesion_de(engine, usuaria_id) as s:
        if not repo.reclamar(s, clave, usuaria_id, ahora):
            return
        destino = repo_contacto.ver(s).correo
        copias = repo.copias_en_la_ultima_hora(s, ahora)
    portal = None
    if not duena["de_baja"] and not correo.virus:   # con la baja pedida se le copia y no se guarda nada
        portal = reconocer(correo.remitente, correo.autenticacion)
    try:
        ofertas = alertas_empleo.leer(portal, crudo) if portal else []
        if ofertas:
            alertas_empleo.guardar(engine, usuaria_id, ofertas, a.limite_alertas_dia)
            if alertas_empleo.llegada(engine, usuaria_id, portal) and destino:   # RF-11.36j
                correo_usuaria.enviar(destino, *alertas_empleo.texto_de_llegada(portal, a.horma_dominio), a)
        elif portal:   # cambió el diseño del portal o no es una alerta (RF-11.36h): solo portal y tamaño
            _avisar(engine, "alerta_sin_ofertas", len(crudo) / 1024, 0, portal)
        copiado = not ofertas and _copiar(engine, buzon, crudo, correo, direccion, destino, copias, a)
    except Exception:
        with sesion_de(engine, usuaria_id) as s:
            repo.soltar(s, clave)
        raise
    with sesion_de(engine, usuaria_id) as s:
        if not ofertas and not duena["de_baja"]:
            _casar(s, usuaria_id, correo, ahora)
        repo.cerrar(s, clave, ahora, copiado)


def _copiar(engine: Engine, buzon: Buzon, crudo: bytes, correo: Correo, direccion: str, destino: str | None,
            copias: int, a: Ajustes) -> bool:
    if not destino or destino.casefold().endswith("@" + a.horma_dominio_correo.casefold()):
        log.warning("correo sin copiar: sin dirección de destino válida")
        return False
    if correo.virus:
        log.warning("correo sin copiar: SES lo marca con virus")
        return False
    if copias >= a.limite_copias_hora:
        _avisar(engine, "envio_limite", copias, a.limite_copias_hora)
        return False
    try:
        exigir_correo(destino)   # RT-20
    except EnvioBloqueado:
        return False
    buzon.copiar(componer_copia(crudo, direccion, destino), destino)
    return True


def _casar(s, usuaria_id: int, correo: Correo, ahora: datetime) -> None:
    envio_id = emparejar(repo.enviados(s), remitente=correo.remitente, nombre=correo.nombre,
                         asunto=correo.asunto, cuerpo=correo.cuerpo)
    if envio_id is None:
        return
    correo_id = repo.guardar(s, usuaria_id, envio_id, remitente=correo.remitente, asunto=correo.asunto,
                             cuerpo=correo.cuerpo, cuando=ahora)
    respuestas.encolar(s, usuaria_id, correo_id)
    candidatura_id, estado = repo.candidatura_del_envio(s, envio_id)
    repo_candidaturas.registrar_evento(s, usuaria_id, candidatura_id, tipo="nota", origen="correo",
                                       de=estado, a=estado, motivo=NOTA)


def recoger(engine: Engine, buzon: Buzon | None = None, ahora: datetime | None = None,
            a: Ajustes | None = None) -> int:
    """Lo que haya en el buzón sin tratar (en local, con el PC encendido; en el servidor, la red de
    seguridad del aviso web). Devuelve cuántos ha tratado."""
    a = a or ajustes()
    buzon = buzon or crear(a)
    if buzon is None:
        return 0
    hechos = 0
    for clave in buzon.claves():
        with sesion_sistema(engine) as s:
            if repo.tratado(s, _nombre(clave)):
                continue
        try:
            procesar_correo(engine, buzon, clave, buzon.leer(clave), ahora=ahora, a=a)
            hechos += 1
        except Exception as e:  # noqa: BLE001 - uno que falla no para a los demás; se reintenta
            log.error("correo no tratado (%s)", type(e).__name__)
    return hechos


def rebote(engine: Engine) -> None:
    """SES avisa de un rebote o una queja: SES deja de enviar a esa dirección (su lista de supresión) y la
    administradora se entera."""
    _avisar(engine, "envio_rebote", 1, 0)


def limpiar(engine: Engine, ahora: datetime | None = None, a: Ajustes | None = None) -> None:
    """A los 30 días de un correo quedan fecha, remitente y etiqueta (RF-11.19d); y el buzón callado se
    avisa (RF-11.23b)."""
    a, ahora = a or ajustes(), ahora or datetime.now(UTC)
    with sesion_sistema(engine) as s:
        n = s.execute(text("select limpiar_correos(:a)"), {"a": ahora}).scalar_one()
        ultimo, esperando = s.execute(text("select ultimo, esperando_desde from buzon_estado()")).one()
    if n:
        log.info("Buzón: %s correos vaciados", n)
    desde = ultimo or esperando
    if a.horma_buzon == "ses" and desde and desde < ahora - timedelta(days=a.buzon_callado_dias):
        _avisar(engine, "envio_buzon", (ahora - desde).days, a.buzon_callado_dias)
