"""El correo con tus ofertas nuevas (spec 015, RF-15.29 a 15.35): apagado de fábrica y solo con su
consentimiento. Sin modelo al escribirlo; ni el CV ni el perfil van dentro (RF-15.32). La dirección no se
escribe en el registro."""
import base64
import hashlib
import hmac
import logging
from datetime import datetime, time, timedelta
from email.message import EmailMessage
from email.policy import default as politica
from html import escape
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from horma.config import Ajustes, ajustes
from horma.schemas.match import veredicto
from horma.schemas.perfil import Perfil
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.huella_perfil import huella_compatibilidad
from horma.web import cifrado, correo_usuaria, legal
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import correo_ofertas as repo
from horma.web.repositories import descartes, perfiles, tareas
from horma.web.repositories import envios as repo_envios
from horma.web.repositories import matches as repo_matches
from horma.web.services import presupuesto
from horma.web.services.cuenta import anotar_consentimiento

log = logging.getLogger("horma.correo_ofertas")

TIPO = "correo_ofertas"
TAREA = "puntuar_correo"
ZONA = ZoneInfo("Europe/Madrid")
HORA = time(8)
MAXIMO, NOTA_MINIMA = 10, 50
RECORDADAS = 1000   # las enviadas que se recuerdan para no repetirlas
BAJA_HECHA = "Ya no te enviamos ofertas por correo. Puedes volver a activarlo en Cuenta."


class SinCorreo(Exception):
    """Sin correo de contacto no hay a dónde enviarlo."""


class FichaNoValida(Exception):
    """Enlace de baja manipulado o ilegible."""


def estado(engine: Engine, usuaria_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        frecuencia, _ = perfiles.correo_ofertas(s)
        rebote = repo.ventana(s)[2]
        correo = repo_contacto.ver(s).correo
    return {"frecuencia": frecuencia, "correo": correo,
            "rebotado": frecuencia == "nunca" and rebote is not None,
            "textos": {f: legal.texto_correo_ofertas(f) for f in legal.FRECUENCIAS_CORREO_OFERTAS}}


def fijar(engine: Engine, usuaria_id: int, frecuencia: str) -> None:
    """Encender o cambiar la frecuencia anota el consentimiento con el texto que ve; `nunca` lo retira."""
    with sesion_de(engine, usuaria_id) as s:
        antes, _ = perfiles.correo_ofertas(s)
        if frecuencia == "nunca":
            repo_envios.retirar(s, TIPO)
        else:
            if not repo_contacto.ver(s).correo:
                raise SinCorreo
            if frecuencia != antes:
                repo_envios.retirar(s, TIPO)
                anotar_consentimiento(s, usuaria_id, TIPO, legal.VERSION_CORREO_OFERTAS,
                                      legal.texto_correo_ofertas(frecuencia))
        perfiles.fijar_correo_ofertas(s, usuaria_id, frecuencia)
        if antes == "nunca" and frecuencia != "nunca":
            repo.empezar(s)


def _apagar(s: Session) -> None:
    repo_envios.retirar(s, TIPO)
    repo_envios.apagar(s, TIPO)


# --- la periódica (RF-15.30, 15.31 y 15.34) ----------------------------------------------------------------
def ultimo_hueco(frecuencia: str, ahora: datetime) -> datetime:
    """El último momento en que tocaba: los lunes (o cada día) a las 8:00 de Madrid."""
    local = ahora.astimezone(ZONA)
    dia = local.date() - timedelta(days=1 if local.time() < HORA else 0)
    if frecuencia == "semanal":
        dia -= timedelta(days=dia.weekday())
    return datetime.combine(dia, HORA, ZONA)


def _nuevas(s: Session, perfil: Perfil | None) -> list[int]:
    """Las del catálogo que han llegado desde el anterior, pasan «Qué buscas», siguen vigentes, no ha
    descartado y no salieron ya; de más a menos parecidas."""
    desde, enviadas, _ = repo.ventana(s)
    if desde is None:
        return []
    prefs = perfiles.preferencias(s).model_copy(
        update={"orden": "compatibles", "incluir_propias": False, "rango_min": 0, "rango_max": 100})
    consulta = buscar_ofertas(prefs, perfil.taxonomia if perfil else None,
                              excluir_ids=descartes.ids(s) + enviadas, alertas=False)
    return repo.nuevas_entre(s, repo_matches.ids_candidatas(s, consulta), desde)


def sin_puntuar(s: Session, perfil: Perfil) -> list[int]:
    """De las que entrarían en el correo, las que aún no tienen nota."""
    ya = set(repo_matches.puntuadas(s, huella_compatibilidad(perfil)))
    return [i for i in _nuevas(s, perfil) if i not in ya]


def _seleccion(s: Session, perfil: Perfil | None, con_pase: bool) -> tuple[list[dict], int]:
    """RF-15.31: con pase, hasta 10 de nota 50 o más, de más a menos, y detrás las que no se pudieron puntuar;
    en el gratuito, las 10 más parecidas, sin nota. Devuelve también cuántas quedan fuera."""
    filas = repo_matches.listado(s, _nuevas(s, perfil), huella_compatibilidad(perfil) if perfil else None)
    for f in filas:
        tuya = (f["correccion"] or {}).get("nota")   # su nota manda (RF-12.26)
        f["vista"] = (f["nota"] if tuya is None else tuya) if con_pase else None
    if con_pase:
        buenas = sorted((f for f in filas if f["vista"] is not None and f["vista"] >= NOTA_MINIMA),
                        key=lambda f: -f["vista"])
        filas = buenas + [f for f in filas if f["vista"] is None]
    ofertas = [{"id": f["id"], "titulo": f["titulo"], "empresa": f["empresa"],
                "lugar": f["ubicacion"] or ("En remoto" if f["remoto"] else None), "nota": f["vista"],
                "veredicto": None if f["vista"] is None else veredicto(f["vista"]),
                "atribucion": f["atribucion"]} for f in filas[:MAXIMO]]
    return ofertas, len(filas) - len(ofertas)


def revisar(engine: Engine, ahora: datetime) -> None:
    """A cada una que le toque: puntuar lo que falte y enviar. Un fallo con una no para a las demás."""
    with sesion_sistema(engine) as s:
        ids = repo.activas(s)
    for usuaria_id in ids:
        try:
            _una(engine, usuaria_id, ahora)
        except Exception as e:  # noqa: BLE001
            log.error("usuaria %s: no se pudo preparar su correo (%s)", usuaria_id, type(e).__name__)


def _una(engine: Engine, usuaria_id: int, ahora: datetime) -> None:
    a = ajustes()
    with sesion_de(engine, usuaria_id) as s:
        frecuencia, desde = perfiles.correo_ofertas(s)
        if frecuencia == "nunca" or desde is None:
            return
        hueco = ultimo_hueco(frecuencia, ahora)
        destino = repo_contacto.ver(s).correo
        if hueco <= desde or not destino:
            return
        fila = perfiles.vigente(s)
        perfil = perfiles.perfil_modelo(fila) if fila else None
        con_pase = presupuesto.periodo(s, usuaria_id).plan == "pase"
        if con_pase and perfil:
            envio = hueco.date().toordinal()   # una puntuación por envío
            if tareas.sin_terminar(s, TAREA, envio):
                return
            if not tareas.hubo(s, TAREA, envio) and sin_puntuar(s, perfil):
                try:
                    presupuesto.encolar(s, usuaria_id, TAREA, envio, a.tope_coste_recomendar,
                                        a.tope_reintentos_tarea, sola=True)
                    return
                except presupuesto.SinPresupuesto:
                    pass   # van sin nota (RF-15.31)
        ofertas, resto = _seleccion(s, perfil, con_pase)
        enviadas = repo.ventana(s)[1]
        if not repo.reservar(s, desde, ahora, (enviadas + [o["id"] for o in ofertas])[-RECORDADAS:]):
            return
    if not ofertas:
        log.info("usuaria %s: sin ofertas nuevas, no se envía", usuaria_id)
        return
    mensaje = componer(destino, ofertas, resto, crear_ficha(usuaria_id), a)
    salio = correo_usuaria.enviar_de_ofertas(engine, usuaria_id, mensaje, a)
    log.info("usuaria %s: correo con %s ofertas, %s", usuaria_id, len(ofertas),
             "enviado" if salio else "no ha salido")   # RF-15.34: sin el contenido
    if not salio:
        with sesion_de(engine, usuaria_id) as s:
            repo.soltar(s, ahora, desde, enviadas)


# --- la plantilla (RF-15.32 y 15.33) -----------------------------------------------------------------------
def _linea(valor: str | None) -> str:
    return " ".join((valor or "").split())   # un texto de la oferta no abre líneas nuevas


def componer(destino: str, ofertas: list[dict], resto: int, ficha: str, a: Ajustes) -> EmailMessage:
    """Texto y HTML de una plantilla fija, con lo de las ofertas escapado y la baja en un clic."""
    web = f"https://{a.horma_dominio or a.horma_dominio_correo}"
    n = len(ofertas)
    entrada = "Estas son tus ofertas nuevas que cumplen «Qué buscas»."
    mas = f"Y {resto} más en Horma." if resto else ""
    llano, html = ["Hola:", "", entrada, ""], [f"<p>Hola:</p><p>{escape(entrada)}</p><ul>"]
    for o in ofertas:
        titulo = _linea(o["titulo"]) or "Sin título"
        datos = " · ".join(x for x in (_linea(o["empresa"]), _linea(o["lugar"])) if x)
        nota = f"Compatibilidad {o['nota']} · {o['veredicto']}" if o["nota"] is not None else ""
        resto_de_datos = [x for x in (datos, nota, _linea(o["atribucion"])) if x]
        enlace = f"{web}/ofertas#oferta={o['id']}"
        llano += [f"- {titulo}", *(f"  {x}" for x in resto_de_datos), f"  {enlace}", ""]
        html.append(f'<li><a href="{escape(enlace)}"><strong>{escape(titulo)}</strong></a>'
                    + "".join(f"<br>{escape(x)}" for x in resto_de_datos) + "</li>")
    baja = f"{web}/aviso#ofertas={ficha}"
    llano += [f"Ver todas en Horma: {web}/ofertas", *([mas] if mas else []), "",
              f"Darme de baja: {baja}", f"Horma · {web}/privacidad", ""]
    html.append(f'</ul><p><a href="{web}/ofertas">Ver todas en Horma</a></p>'
                + (f"<p>{mas}</p>" if mas else "")
                + f'<p><a href="{escape(baja)}">Darme de baja</a> · '
                + f'<a href="{web}/privacidad">Privacidad</a></p>')

    # Sin esto, la cabecera de baja (larga y sin espacios) sale codificada y el buzón no la entiende.
    m = EmailMessage(policy=politica.clone(max_line_length=998))
    m["From"] = f"Horma <avisos@{a.horma_dominio_correo}>"
    m["To"] = destino
    m["Subject"] = f"{n} {'oferta nueva' if n == 1 else 'ofertas nuevas'} en Horma"
    m["List-Unsubscribe"] = f"<{web}/api/correo-ofertas/baja?t={ficha}>"
    m["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    m.set_content("\n".join(llano), cte="quoted-printable")
    m.add_alternative("".join(html), subtype="html", cte="quoted-printable")
    return m


# --- la baja y los rebotes (RF-15.33 y 15.34) --------------------------------------------------------------
def _fernet() -> Fernet:
    maestra = ajustes().horma_clave_datos
    if not maestra:
        raise cifrado.SinClave("Falta HORMA_CLAVE_DATOS en .env")
    clave = hmac.new(maestra.encode(), b"correo-ofertas-baja", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(clave))


def crear_ficha(usuaria_id: int) -> str:
    return _fernet().encrypt(str(usuaria_id).encode()).decode()


def dar_de_baja(engine: Engine, ficha: str) -> None:
    """Sin sesión: la firma del enlace dice de quién es. No caduca."""
    try:
        usuaria_id = int(_fernet().decrypt(ficha.encode()))
    except (InvalidToken, ValueError):
        raise FichaNoValida from None
    with sesion_de(engine, usuaria_id) as s:
        _apagar(s)


def rebotados(engine: Engine, correos: list[str]) -> None:
    """Un rebote o una queja apagan el correo de quien tenga esa dirección y se lo dice «Cuenta»."""
    malos = {c.strip().casefold() for c in correos}
    if not malos:
        return
    with sesion_sistema(engine) as s:
        ids = repo.activas(s)
    for usuaria_id in ids:
        with sesion_de(engine, usuaria_id) as s:
            correo = repo_contacto.ver(s).correo
            if correo and correo.casefold() in malos:
                _apagar(s)
                repo.rebotado(s)
