"""«Avísame cuando se pueda comprar» (spec 021, RF-21.48 a 21.57).

El correo no se guarda hasta confirmar: viaja cifrado dentro del enlace (S11). La clave de los enlaces y la
de la huella salen de `HORMA_CLAVE_DATOS`, separadas por uso.
Nada de esto escribe la dirección en el registro."""
import base64
import hashlib
import hmac
import json
import logging
from datetime import UTC, datetime

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import Engine, text

from horma.config import Ajustes, ajustes
from horma.web import cifrado, correo_usuaria
from horma.web.db import sesion_sistema
from horma.web.legal import AVISAME
from horma.web.limites import Limitador
from horma.web.repositories import avisame as repo
from horma.web.services import cobro

log = logging.getLogger("horma.avisame")

PLANES = {"pase": "el pase de 30 días", "paquete": "el paquete de 5 candidaturas"}
CADUCA_S = 48 * 3600
TOPE_DIA = 100
DIA_S = 24 * 3600


class FichaNoValida(Exception):
    """Enlace caducado, manipulado, ilegible o de otro uso."""


class SinSitio(Exception):
    """Hoy no se puede apuntar a nadie más, o el correo no ha salido."""


def _clave(uso: str) -> bytes:
    maestra = ajustes().horma_clave_datos
    if not maestra:
        raise cifrado.SinClave("Falta HORMA_CLAVE_DATOS en .env")
    return hmac.new(maestra.encode(), f"avisame-{uso}".encode(), hashlib.sha256).digest()


def huella(correo: str) -> str:
    return hmac.new(_clave("huella"), correo.strip().lower().encode(), hashlib.sha256).hexdigest()


def crear_ficha(uso: str, correo: str, plan: str, ahora: datetime | None = None) -> str:
    datos = {"u": uso, "c": correo.strip(), "p": plan, "v": AVISAME["version"]}
    momento = int((ahora or datetime.now(UTC)).timestamp())
    fernet = Fernet(base64.urlsafe_b64encode(_clave("enlace")))
    return fernet.encrypt_at_time(json.dumps(datos).encode(), momento).decode()


def _leer_ficha(uso: str, ficha: str) -> dict:
    fernet = Fernet(base64.urlsafe_b64encode(_clave("enlace")))
    try:
        # Solo la de confirmar caduca: la baja vale siempre (RF-21.53).
        datos = json.loads(fernet.decrypt(ficha.encode(), ttl=CADUCA_S if uso == "confirmar" else None))
    except (InvalidToken, ValueError):
        raise FichaNoValida from None
    if datos["u"] != uso:
        raise FichaNoValida
    return datos


def _enlace(uso: str, correo: str, plan: str, a: Ajustes) -> str:
    return f"https://{a.horma_dominio or a.horma_dominio_correo}/aviso#{uso}={crear_ficha(uso, correo, plan)}"


def _politica(a: Ajustes) -> str:
    return f"Horma · https://{a.horma_dominio or a.horma_dominio_correo}/privacidad"


def contar_clic(engine: Engine, plan: str) -> None:
    with sesion_sistema(engine) as s:
        repo.contar(s, "clics", plan)


def pedir(engine: Engine, correo: str, plan: str, limitador: Limitador) -> None:
    """Manda el correo de confirmación sin guardar la dirección. A la misma, uno cada 24 h y sin decirlo."""
    a = ajustes()
    cubo = ("avisame_correo", huella(correo))
    if not limitador.permitir(cubo, 1, ventana=DIA_S):
        return
    with sesion_sistema(engine) as s:
        dia = repo.reservar_correo(s, plan, TOPE_DIA)
        if dia is None:
            _avisar_tope(s)
    if dia is None:
        limitador.soltar(cubo)
        raise SinSitio
    cuerpo = (
        "Hola:\n\n"
        f"Alguien ha pedido en hormajobs.com que te escribamos cuando se pueda comprar {PLANES[plan]}. "
        "Si has sido tú, confírmalo aquí (el enlace vale 48 horas): "
        f"{_enlace('confirmar', correo, plan, a)}\n\n"
        "Si no has sido tú, no hagas nada: no hemos guardado tu correo.\n\n"
        "¿Ya lo habías confirmado y no quieres el aviso? Bórrate aquí: "
        f"{_enlace('borrar', correo, plan, a)}\n\n"
        f"{_politica(a)}\n")
    if not correo_usuaria.enviar_de_avisame(correo, "Confirma que quieres que te avisemos", cuerpo, a):
        with sesion_sistema(engine) as s:
            repo.contar(s, "correos", plan, dia, n=-1)
        limitador.soltar(cubo)
        raise SinSitio


def _avisar_tope(s) -> None:
    """Una alerta al día; el correo a la administradora lo manda la tarea de alertas."""
    if s.execute(text("select 1 from alertas where tipo = 'envio_avisame' and "
                      "(creada_en at time zone 'Europe/Madrid')::date = (now() at time zone "
                      "'Europe/Madrid')::date")).first():
        return
    log.warning("ALERTA «Avísame»: tope de %s correos del día", TOPE_DIA)
    s.execute(text("insert into alertas (tipo, valor, umbral, detalle) values "
                   "('envio_avisame', :t, :t, 'avisame')"), {"t": TOPE_DIA})


def confirmar(engine: Engine, ficha: str) -> None:
    datos = _leer_ficha("confirmar", ficha)
    with sesion_sistema(engine) as s:
        if repo.guardar(s, cifrado.cifrar(datos["c"]), huella(datos["c"]), datos["p"], datos["v"]):
            repo.contar(s, "confirmados", datos["p"])


def borrar(engine: Engine, ficha: str) -> None:
    datos = _leer_ficha("borrar", ficha)
    with sesion_sistema(engine) as s:
        repo.borrar(s, huella(datos["c"]))


def borrar_rebotados(engine: Engine, correos: list[str]) -> None:
    """RF-21.55: un rebote o una queja borran la dirección."""
    if not correos or not ajustes().horma_clave_datos:
        return
    with sesion_sistema(engine) as s:
        for correo in correos:
            repo.borrar(s, huella(correo))


def borrar_vencidos(engine: Engine, ahora: datetime) -> int:
    with sesion_sistema(engine) as s:
        return repo.borrar_vencidos(s, ahora)


def venta_abierta() -> bool:
    return ajustes().horma_cobro_modo.strip().lower() == "real"


def estado_de_la_venta(s) -> dict:
    return {"abierta": venta_abierta(), **repo.por_avisar(s)}


def cuantos_por_avisar(engine: Engine) -> int:
    with sesion_sistema(engine) as s:
        return repo.por_avisar(s)["por_avisar"]


def avisar_venta(engine: Engine) -> None:
    """RF-21.54: un correo a cada uno y fuera su dirección. Cada fila se marca antes de enviar, así que no se
    intenta dos veces; al primer fallo para, para no gastar la lista con el correo caído."""
    while True:
        with sesion_sistema(engine) as s:
            aviso_id = repo.reclamar(s)
        if aviso_id is None:
            return
        if not escribir_al_confirmado(engine, aviso_id):
            log.error("«Avísame»: un aviso de venta no ha salido y no se reintenta")
            return
        with sesion_sistema(engine) as s:
            repo.borrar_avisado(s, aviso_id)


def escribir_al_confirmado(engine: Engine, aviso_id: int) -> bool:
    """El aviso de que ya se vende (RF-21.54), solo a una fila confirmada."""
    a = ajustes()
    with sesion_sistema(engine) as s:
        fila = repo.leer(s, aviso_id)
    if fila is None:
        return False
    correo, plan = cifrado.descifrar(fila.correo_cifrado), fila.plan
    nombre, precio = PLANES[plan], cobro.precios_publicos(engine)[f"precio_{plan}"]
    cuerpo = (
        "Hola:\n\n"
        f"Nos pediste que te avisáramos: ya se puede comprar {nombre}, {precio}, IVA incluido. "
        "Está en hormajobs.com.\n\n"
        "Este es el único correo que te enviamos por esto: al enviártelo borramos tu dirección.\n\n"
        f"¿Quieres asegurarte? Bórrala aquí: {_enlace('borrar', correo, plan, a)}\n\n"
        f"{_politica(a)}\n")
    return correo_usuaria.enviar_de_la_venta(correo, "Ya se puede comprar en Horma", cuerpo, a)
