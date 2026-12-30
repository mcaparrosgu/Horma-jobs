"""Las ofertas de las alertas de empleo (spec 011, bloque I): se leen y se guardan por código, privadas de su
dueña, sin modelo ni red (D-307). No son del catálogo común: no pasan por `ofertas.recibir`, no se analizan y
su puesto no entra en «Qué buscas»."""
import logging
import re
from email import message_from_bytes, policy

from sqlalchemy import Engine

from horma.config import ajustes
from horma.schemas.oferta import OfertaExtraida, Salario
from horma.tools import huella_blanda, lugar
from horma.tools.alertas import LECTORES
from horma.tools.alertas.base import OfertaAlerta
from horma.tools.normalizar import huella
from horma.tools.normalizar_oferta import normalizar_oferta
from horma.tools.normalizar_titulo import normalizar_titulo
from horma.web import alertas as avisos
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import envios as repo_envios
from horma.web.repositories import ofertas as repo
from horma.web.repositories import perfiles

log = logging.getLogger("horma.alertas_empleo")
PORTALES = {"indeed": "Indeed", "linkedin": "LinkedIn", "infojobs": "InfoJobs"}
_CIFRA = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s*(k\b)?\s*(€)?", re.I)


def leer(portal: str, crudo: bytes) -> list[OfertaAlerta]:
    """Las ofertas del correo. Si el lector falla (cambió el diseño del portal), ninguna: se copia."""
    try:
        ofertas = LECTORES[portal](message_from_bytes(crudo, policy=policy.default))
    except Exception as e:  # noqa: BLE001 - un correo raro no puede perderse
        log.error("alerta de %s sin leer (%s)", portal, type(e).__name__)
        return []
    return [o for o in ofertas if o.titulo]


def guardar(engine: Engine, usuaria_id: int, ofertas: list[OfertaAlerta], tope: int | None = None) -> None:
    """Una fila por oferta. Repetida (mismo portal e id o, sin id, mismo título, empresa y lugar) no se
    duplica: se renueva su fecha. La que ya está en el catálogo queda cruzada con la del catálogo. Pasadas
    `tope` nuevas en el día, las demás se descartan y se avisa (RF-11.36h)."""
    tope = ajustes().limite_alertas_dia if tope is None else tope
    descartadas: dict[str, int] = {}
    with sesion_sistema(engine) as s:
        quedan = tope - repo.alertas_de_hoy(s, usuaria_id)
        for o in ofertas:
            campos, origenes = _componer(o)
            if quedan <= 0 and not repo.tiene_alerta(s, usuaria_id, o.portal, campos["id_externo"]):
                descartadas[o.portal] = descartadas.get(o.portal, 0) + 1
                continue
            quedan -= repo.guardar_alerta(s, usuaria_id, campos, origenes)
        for portal, n in descartadas.items():
            avisos.avisar_ingesta(s, "alerta_tope", portal, n, tope)
        repo.cruzar_alertas(s)


def cruzar(engine: Engine) -> int:
    """El catálogo suele traerla más tarde que la alerta: lo repite el `worker` (RF-14.8)."""
    with sesion_sistema(engine) as s:
        return repo.cruzar_alertas(s)


def llegada(engine: Engine, usuaria_id: int, portal: str) -> bool:
    """Anota que ha llegado una alerta del portal con ofertas. Devuelve si es la primera (RF-11.36j)."""
    with sesion_de(engine, usuaria_id) as s:
        return perfiles.anotar_llegada(s, usuaria_id, portal)


def texto_de_llegada(portal: str, dominio_web: str) -> tuple[str, str]:
    """El correo de la primera alerta de un portal."""
    asunto = f"Ya llega tu alerta de {PORTALES[portal]}"
    donde = f" https://{dominio_web}/ofertas" if dominio_web else ""
    return asunto, (f"{asunto}: sus ofertas están en Ofertas, con «De mis alertas».{donde}\n\n"
                    "No tienes que hacer nada más: las siguientes entran solas.")


def estado(engine: Engine, usuaria_id: int) -> dict:
    """Lo que pinta «Alertas de empleo» (RF-11.36i y 11.36j)."""
    with sesion_de(engine, usuaria_id) as s:
        parte = repo_envios.direccion(s)
        correo = repo_contacto.ver(s).correo
        llegadas = perfiles.llegadas_de_alertas(s)
    return {
        "direccion": f"{parte}@{ajustes().horma_dominio_correo}" if parte else None,
        "correo": correo,
        "portales": {p: {"ultima": llegadas.get(f"alerta:{p}"),
                         "nueva": f"alerta:{p}" in llegadas and f"alerta-vista:{p}" not in llegadas}
                     for p in PORTALES},
    }


def _modalidad(sitio: str) -> str | None:
    texto = sitio.casefold()
    if "híbrido" in texto or "hibrido" in texto:
        return "hibrido"
    if "remoto" in texto or "teletrabajo" in texto:
        return "remoto"
    return "presencial" if "presencial" in texto else None


def _sueldo(texto: str) -> Salario | None:
    """Las cifras en euros de la línea de sueldo de la alerta."""
    if "€" not in texto:
        return None
    cifras = []
    for entero, decimales, miles, euro in _CIFRA.findall(texto):
        n = float(entero.replace(".", "") + (f".{decimales}" if decimales else ""))
        if euro or miles or n >= 100:   # «14 pagas» no es un sueldo
            cifras.append(n * 1000 if miles else n)
    if not cifras:
        return None
    if len(cifras) == 1:
        solo_tope = "hasta" in texto.casefold()
        clave = "maximo" if solo_tope else "minimo"
        return Salario(**{clave: cifras[0]}, moneda="EUR")
    minimo, maximo = sorted(cifras[:2])
    return Salario(minimo=minimo, maximo=maximo, moneda="EUR")


def _componer(o: OfertaAlerta) -> tuple[dict, list[tuple[str, str]]]:
    """Las columnas de la oferta y el texto del que sale cada campo (RT-08)."""
    lineas = [("titulo", o.titulo)]
    lineas += [(campo, f"{etiqueta}: {valor}") for campo, etiqueta, valor in (
        ("empresa", "Empresa", o.empresa), ("ubicacion", "Ubicación", o.lugar),
        ("salario", "Salario", o.salario), ("url", "URL", o.enlace)) if valor]
    texto = "\n".join(linea for _, linea in lineas) + (f"\n\n{o.extracto}" if o.extracto else "")
    sitio, sueldo = lugar.reconocer(o.lugar), _sueldo(o.salario)
    extraida = OfertaExtraida(titulo=o.titulo, empresa=o.empresa or None, ubicacion=o.lugar or None,
                              modalidad=_modalidad(o.lugar), salario=sueldo)
    n = normalizar_oferta(extraida, o.salario)
    campos = {
        "portal": o.portal,
        "id_externo": o.id_externo or f"sin-id:{huella(f'{o.titulo}|{o.empresa}|{o.lugar}')}",
        "texto": texto, "huella": huella(texto), "url": o.enlace or None,
        "huella_blanda": huella_blanda.clave(texto, sitio.municipio),
        "titulo": o.titulo, "titulo_norm": normalizar_titulo(o.titulo),
        "empresa": extraida.empresa, "ubicacion": extraida.ubicacion,
        "modalidad": extraida.modalidad, "remoto": extraida.remoto,
        "smin": sueldo and sueldo.minimo, "smax": sueldo and sueldo.maximo, "smon": sueldo and sueldo.moneda,
        "publicado": True if sueldo else None, "rango": o.salario if sueldo else None,
        "anual_min": n.salario_anual_eur_min, "anual_max": n.salario_anual_eur_max,
        "pais": n.pais or ("ES" if sitio.espana else None),
        "municipio": sitio.municipio, "provincia": sitio.provincia, "comunidad": sitio.comunidad,
    }
    return campos, [(campo, linea) for campo, linea in lineas if campo != "url"]
