"""Envío (spec 011): la regla, sus ajustes y la medición de destinos.

Parte 2, bloque B (RF-11.2 a 11.5c): activar con consentimiento, pausar, parar, «qué entraría hoy» y la copia
de filtros. Todavía no se envía nada.

Medición (RF-11.1): a qué portal lleva cada oferta del catálogo y cuántas exigen cuenta.
Solo lee direcciones y sigue redirecciones con `GET`: no envía nada ni llama al modelo (RF-11.1c).
Se calcula al pedirla; no se guarda en ninguna tabla."""
import re
import secrets
import unicodedata
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import time

from sqlalchemy import Engine, text

from horma.config import ajustes
from horma.schemas.envio import Pausa, Respuesta
from horma.schemas.preferencias import GRUPOS_CON_ORIGEN, Preferencias
from horma.tools import eliminatorios as elim
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.huella_perfil import huella_compatibilidad
from horma.tools.normalizar import normalizar_pregunta
from horma.tools.regla_envio import (
    COMPATIBILIDAD_DE_FABRICA,
    TOPE_DE_FABRICA,
    Candidata,
    Puesto,
    Regla,
    empresa_norm,
    entra,
)
from horma.tools.resolver_destino import Destino, resolver_destino
from horma.tools.responder_formulario import tipo_de_dato
from horma.web import legal
from horma.web.cifrado import cifrar, descifrar
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import entrevista as repo_entrevista
from horma.web.repositories import envios as repo_envios
from horma.web.repositories import matches as repo_matches
from horma.web.repositories import ofertas as repo
from horma.web.repositories import perfiles
from horma.web.services import cuenta
from horma.web.services.portales import portal_de

NO_AUTOMATICO = "No automático"
SIN_ENLACE = "La oferta no tiene enlace."
HILOS = 8


def medir_destinos(engine: Engine, resolver: Callable[[str | None], Destino] = resolver_destino) -> dict:
    with sesion_sistema(engine) as s:
        filas = repo.urls_catalogo(s)
    return resumir([u for u, _ in filas], resolver,
                   frozenset(u for u, conector in filas if u and conector == "teamtailor"))


def resumir(urls: list[str | None], resolver: Callable[[str | None], Destino] = resolver_destino,
            de_teamtailor: frozenset[str] = frozenset()) -> dict:
    """`de_teamtailor`: las que leyó esa fuente, que cuentan como suyas aunque usen otro dominio."""
    distintas = sorted({u for u in urls if u} - de_teamtailor)
    with ThreadPoolExecutor(max_workers=HILOS) as pool:  # una dirección se resuelve una sola vez
        destinos = dict(zip(distintas, pool.map(resolver, distintas), strict=True))
    destinos |= {u: resolver_destino(u, fuente="teamtailor") for u in de_teamtailor}
    cuentas: Counter[tuple[str, bool]] = Counter()
    motivos: Counter[str] = Counter()
    for u in urls:
        d = destinos.get(u) if u else None
        if d is not None and d.automatico:
            cuentas[(d.portal or NO_AUTOMATICO, d.exige_cuenta)] += 1
        else:
            cuentas[(NO_AUTOMATICO, False)] += 1
            motivos[d.motivo if d is not None and d.motivo else SIN_ENLACE] += 1
    orden = sorted(cuentas.items(), key=lambda x: (x[0][0] == NO_AUTOMATICO, -x[1], x[0][0]))
    filas = [{"portal": p, "ofertas": n, "exige_cuenta": e, "automatico": p != NO_AUTOMATICO}
             for (p, e), n in orden]
    automaticas = sum(f["ofertas"] for f in filas if f["automatico"])
    return {"total": len(urls), "automaticas": automaticas,
            "exigen_cuenta": sum(f["ofertas"] for f in filas if f["exige_cuenta"]),
            "no_automaticas": len(urls) - automaticas, "filas": filas,
            "motivos": [{"motivo": m, "ofertas": n}
                        for m, n in sorted(motivos.items(), key=lambda x: (-x[1], x[0]))]}


# --- La regla y sus ajustes (RF-11.2 a 11.5c) -------------------------------------------------------------
class FaltaCorreo(Exception):
    """Sin correo en «Tu nombre y contacto» no hay dónde mandar las copias."""


class FaltaConsentimiento(Exception):
    """Hace falta pasar por la ventana de activación."""


class TextoAntiguo(Exception):
    """El texto que vio ya no es el vigente."""


class NoExiste(Exception):
    """Ese puesto o esa candidatura no es suyo."""


def _vigente(tipo: str, version: str) -> None:
    if version != legal.VERSION_ENVIO:
        raise TextoAntiguo(tipo)


def _consentido(s, tipo: str) -> bool:
    return repo_envios.consentido(s, tipo, legal.VERSION_ENVIO)


def _filtros(prefs: Preferencias) -> dict:
    """La copia de «Qué buscas» que usa la regla, lugares incluidos (RF-11.3)."""
    return prefs.model_dump(mode="json", include=set(GRUPOS_CON_ORIGEN) | {"excluidos"})


def _sembrar_puestos(s, usuaria_id: int, prefs: Preferencias) -> None:
    """RF-11.4: activos los de nivel 1; los demás de «Qué buscas», a la vista y apagados."""
    for p in prefs.puestos_sugeridos:
        repo_envios.sembrar_puesto(s, usuaria_id, p.titulo, p.nivel, p.nivel == 1)
    for titulo in prefs.puestos:
        repo_envios.sembrar_puesto(s, usuaria_id, titulo, None, False)


def _reutilizar(valores: list[str]) -> list[str]:
    """«Nunca reutilizar» desmarca las otras dos (RF-11.5b)."""
    return ["nunca"] if "nunca" in valores else sorted(set(valores) & {"misma", "parecida"})


def _destino(url: str | None, conector: str | None = None) -> Destino:
    return resolver_destino(url, seguir=lambda u: u, fuente=conector)   # sin red: la dirección y su fuente


def que_entraria(engine: Engine, usuaria_id: int, minimo: int | None = None,
                 marcados: list[str] | None = None, solo: int | None = None) -> list[dict]:
    """Las ofertas que hoy cumplen la regla (RF-11.2c), con la copia de filtros si está encendida. `minimo` y
    `marcados`: lo que ella está eligiendo en la ventana, antes de guardarlo. `solo`: la oferta de un envío ya
    en marcha, para volver a mirar si cumple (RF-11.12, punto 1)."""
    with sesion_de(engine, usuaria_id) as s:
        fila = repo_envios.ver(s) or {}
        prefs = perfiles.preferencias(s)
        if fila.get("activo") and fila.get("filtros"):
            prefs = Preferencias.model_validate({**prefs.model_dump(mode="json"), **fila["filtros"]})
        prefs = prefs.model_copy(update={"incluir_propias": False})   # las suyas, con «Envíala por mí»
        minimo = fila.get("compatibilidad_minima", COMPATIBILIDAD_DE_FABRICA) if minimo is None else minimo
        regla = Regla(compatibilidad_minima=minimo, excluidos=tuple(prefs.excluidos))
        puestos = [Puesto(p["puesto"], p["activo"] if marcados is None else p["puesto"] in marcados)
                   for p in repo_envios.puestos(s)]
        vigente = perfiles.vigente(s)
        perfil = perfiles.perfil_modelo(vigente) if vigente else None
        if perfil is None or not any(p.activo for p in puestos):
            return []
        taxonomia = perfil.taxonomia
        ids = repo_matches.ids_candidatas(s, buscar_ofertas(prefs, taxonomia, alertas=False))
        filas = repo_matches.listado(s, ids, huella_compatibilidad(perfil))

        def nota(f: dict) -> int | None:
            tuya = (f["correccion"] or {}).get("nota")
            return f["nota"] if tuya is None else tuya

        filas = [f for f in filas if not f["descartada"]
                 and (f["candidatura"] is None if solo is None else f["id"] == solo)
                 and nota(f) is not None and nota(f) >= minimo]
        completas = repo.completas(s, [f["id"] for f in filas])
        recientes = {empresa_norm(e) for e in repo_envios.empresas_recientes(s, sin_oferta=solo)}
        portales = repo_envios.portales(s)
        real = ajustes().horma_envio_modo == "real"
        with sesion_sistema(engine) as sistema:
            conectores = repo.conectores_de(sistema, [f["id"] for f in filas])
        salida = []
        for f in filas:
            conector = conectores.get(f["id"])
            destino = _destino(f["url"], conector)
            portal = portales.get(destino.portal or "", {})
            # La pausa es del portal al que iría (RF-11.41), no del nombre del destino.
            en_pausa = portales.get(portal_de(f["url"], conector), {}).get("en_pausa")
            # En modo prueba no se escribe a nadie: vale cualquier canal automático que no esté en pausa.
            admitido = (portal.get("admitido", False) if real else True) and not en_pausa
            oferta = completas.get(f["id"])
            faltan = (elim.eliminatorios(oferta, vigente["datos"], vigente["cv_maestro"] or "")
                      if oferta else [])
            r = entra(Candidata(
                titulo=f["titulo"], empresa=f["empresa"], nota=nota(f), pasa_filtros=True, vigente=True,
                portal=destino.portal, automatico=destino.automatico, exige_cuenta=destino.exige_cuenta,
                admitido=admitido, eliminatorios=tuple(e["requisito"] for e in faltan),
                familia_perfil=taxonomia.familia if taxonomia else None, familia_oferta=f["familia"]),
                regla, puestos, recientes=recientes, sinonimos=prefs.sinonimos)
            if r.estado != "fuera":
                salida.append({"id": f["id"], "titulo": f["titulo"], "empresa": f["empresa"], "nota": nota(f),
                               "pendiente": r.estado == "pendiente"})
        return salida


def estado(engine: Engine, usuaria_id: int) -> dict:
    """Todo lo que pintan la ventana de activación, «Qué buscas» y Cuenta."""
    with sesion_de(engine, usuaria_id) as s:
        prefs = perfiles.preferencias(s)
        _sembrar_puestos(s, usuaria_id, prefs)
        fila = repo_envios.ver(s) or {}
        hora = fila.get("hora", time(8, 30))
        direccion = repo_envios.direccion(s)
        activo = fila.get("activo", False)
        return {
            "modo": ajustes().horma_envio_modo,
            "activo": activo,
            "pausado": fila.get("pausado", False),
            "consentido": _consentido(s, "envio"),
            "compatibilidad_minima": fila.get("compatibilidad_minima", COMPATIBILIDAD_DE_FABRICA),
            "tope_diario": fila.get("tope_diario", TOPE_DE_FABRICA),
            "hora": hora.strftime("%H:%M"),
            "dias": fila.get("dias", [1, 2, 3, 4, 5]),
            "reutilizar": fila.get("reutilizar", []),
            "permiso_trabajo": fila.get("permiso_trabajo", {}),
            "guardar_datos": fila.get("guardar_datos", False),
            "direccion": f"{direccion}@{ajustes().horma_dominio_correo}" if direccion else None,
            "correo": repo_contacto.ver(s).correo,
            "puestos": repo_envios.puestos(s),
            "filtros_cambiados": bool(activo and fila.get("filtros") != _filtros(prefs)),
            "version": legal.VERSION_ENVIO,
            "textos": legal.TEXTOS_ENVIO,
        }


def _direccion(s, usuaria_id: int) -> str:
    """Su nombre y un sufijo al azar; se crea la primera vez y no cambia nunca (aclaraciones, parte 2)."""
    nombre = repo_contacto.ver(s).nombre or s.execute(text("select nombre from usuarias")).scalar_one()
    llano = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode().lower()
    base = ".".join(re.findall(r"[a-z0-9]+", llano)[:3])[:40] or "candidatura"
    while not (parte := repo_envios.direccion(s)):
        sufijo = "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(4))
        repo_envios.crear_direccion(s, usuaria_id, f"{base}.{sufijo}")
    return parte


def direccion(engine: Engine, usuaria_id: int) -> str:
    """La que enseña la ventana de activación."""
    with sesion_de(engine, usuaria_id) as s:
        parte = _direccion(s, usuaria_id)
    return f"{parte}@{ajustes().horma_dominio_correo}"


def _escrito(tipo: str, detalle: str = "") -> str:
    return "\n".join((*legal.TEXTOS_ENVIO[tipo], *([detalle] if detalle else [])))


def activar(engine: Engine, usuaria_id: int, *, version: str, encender: bool, compatibilidad_minima: int,
            tope_diario: int, reutilizar: list[str], puestos: list[str]) -> None:
    """«Activar» de la ventana (RF-11.2c y 11.2d). `encender`: además, el envío automático por regla."""
    _vigente("envio", version)
    with sesion_de(engine, usuaria_id) as s:
        if not repo_contacto.ver(s).correo:
            raise FaltaCorreo
        prefs = perfiles.preferencias(s)
        _sembrar_puestos(s, usuaria_id, prefs)
        for p in repo_envios.puestos(s):
            repo_envios.fijar_puesto(s, p["puesto"], p["puesto"] in puestos)
        campos = {"compatibilidad_minima": compatibilidad_minima, "tope_diario": tope_diario,
                  "reutilizar": _reutilizar(reutilizar)}
        _direccion(s, usuaria_id)
        if encender:
            campos |= {"activo": True, "pausado": False, "filtros": _filtros(prefs)}
        repo_envios.guardar(s, usuaria_id, **campos)
    detalle = (f"Compatibilidad mínima {compatibilidad_minima}; como mucho {tope_diario} al día; "
               f"envío automático {'encendido' if encender else 'apagado'}; puestos: "
               f"{', '.join(puestos) or 'ninguno'}.")
    cuenta.dar_consentimiento(engine, usuaria_id, "envio", version, _escrito("envio", detalle))


def interruptor(engine: Engine, usuaria_id: int, activo: bool) -> None:
    with sesion_de(engine, usuaria_id) as s:
        if not activo:
            repo_envios.guardar(s, usuaria_id, activo=False, pausado=False)
            return
        if not _consentido(s, "envio"):
            raise FaltaConsentimiento
        if not repo_contacto.ver(s).correo:
            raise FaltaCorreo
        _direccion(s, usuaria_id)
        repo_envios.guardar(s, usuaria_id, activo=True, pausado=False,
                            filtros=_filtros(perfiles.preferencias(s)))


def ajustar(engine: Engine, usuaria_id: int, cambios: dict) -> None:
    if "reutilizar" in cambios:
        cambios["reutilizar"] = _reutilizar(cambios["reutilizar"])
    with sesion_de(engine, usuaria_id) as s:
        repo_envios.guardar(s, usuaria_id, **cambios)


def parar_todo(engine: Engine, usuaria_id: int) -> None:
    """Apaga la regla y cancela lo que aún no ha empezado a enviarse (RF-11.22b)."""
    with sesion_de(engine, usuaria_id) as s:
        repo_envios.guardar(s, usuaria_id, activo=False, pausado=False)
        for envio_id in s.execute(text("update envios set estado = 'cancelada' where estado in "
                                       "('preparando', 'pendiente_de_ti', 'en_tanda') returning id")
                                  ).scalars().all():
            repo_envios.borrar_datos_de(s, envio_id)   # lo de un solo uso (RF-11.9)


def aplicar_filtros(engine: Engine, usuaria_id: int) -> None:
    """«¿Lo aplico también a lo que envío por ti?»: sí (RF-11.3)."""
    with sesion_de(engine, usuaria_id) as s:
        repo_envios.guardar(s, usuaria_id, filtros=_filtros(perfiles.preferencias(s)))


def puesto(engine: Engine, usuaria_id: int, titulo: str, activo: bool) -> None:
    with sesion_de(engine, usuaria_id) as s:
        if not repo_envios.fijar_puesto(s, titulo, activo):
            raise NoExiste


def eliminar_puesto(engine: Engine, usuaria_id: int, titulo: str) -> None:
    with sesion_de(engine, usuaria_id) as s:
        if not repo_envios.eliminar_puesto(s, titulo):
            raise NoExiste


def permiso_trabajo(engine: Engine, usuaria_id: int, paises: dict, version: str) -> None:
    """Solo se guarda lo que ella escribe, con su consentimiento; vaciarlo lo borra y lo retira."""
    if paises:
        _vigente("permiso_trabajo", version)
        cuenta.dar_consentimiento(engine, usuaria_id, "permiso_trabajo", version,
                                  _escrito("permiso_trabajo"))
    with sesion_de(engine, usuaria_id) as s:
        repo_envios.guardar(s, usuaria_id, permiso_trabajo=paises)
        if not paises:
            repo_envios.retirar(s, "permiso_trabajo")


def guardar_datos(engine: Engine, usuaria_id: int, activo: bool, version: str) -> None:
    """«Guardar para otros envíos» (RF-11.5c): apagarlo borra los datos en el acto."""
    if activo:
        _vigente("guardar_datos_envio", version)
        cuenta.dar_consentimiento(engine, usuaria_id, "guardar_datos_envio", version,
                                  _escrito("guardar_datos_envio"))
    with sesion_de(engine, usuaria_id) as s:
        if activo:
            repo_envios.guardar(s, usuaria_id, guardar_datos=True)
        else:
            repo_envios.retirar(s, "guardar_datos_envio")
            repo_envios.apagar(s, "guardar_datos_envio")


def poner_dato(engine: Engine, usuaria_id: int, envio_id: int, tipo: str, valor: str) -> None:
    """Un dato que un formulario exige (RF-11.9), cifrado. Sin «Guardar para otros envíos», solo para ese."""
    cifrado = cifrar(valor)
    with sesion_de(engine, usuaria_id) as s:
        if s.execute(text("select 1 from envios where id = :i"), {"i": envio_id}).first() is None:
            raise NoExiste
        guardar = (repo_envios.ver(s) or {}).get("guardar_datos") and _consentido(s, "guardar_datos_envio")
        repo_envios.poner_dato(s, usuaria_id, tipo, cifrado, None if guardar else envio_id)


def datos_para(engine: Engine, usuaria_id: int, envio_id: int) -> dict[str, str]:
    """Solo para el código que rellena el formulario: ningún agente lo recibe."""
    with sesion_de(engine, usuaria_id) as s:
        return {t: descifrar(v) for t, v in repo_envios.datos_de(s, envio_id).items()}


def cerrar_datos(engine: Engine, usuaria_id: int, envio_id: int) -> None:
    """Al terminar el envío, salga como salga, lo de un solo uso se borra."""
    with sesion_de(engine, usuaria_id) as s:
        repo_envios.borrar_datos_de(s, envio_id)


class NoSeResuelve(Exception):
    """Lo que ella manda no resuelve ese pendiente."""


def pausar(engine: Engine, usuaria_id: int, envio_id: int, pausas: list[Pausa],
           respuestas: list[Respuesta]) -> None:
    """Para el envío con lo que falta y guarda lo ya respondido (RF-11.10)."""
    with sesion_de(engine, usuaria_id) as s:
        if repo_envios.envio(s, envio_id) is None:
            raise NoExiste
        repo_envios.cambiar(s, envio_id, estado="pendiente_de_ti" if pausas else "preparando",
                            pendientes=[p.model_dump() for p in pausas],
                            respuestas=[r.model_dump() for r in respuestas])


def pendientes(engine: Engine, usuaria_id: int) -> list[dict]:
    with sesion_de(engine, usuaria_id) as s:
        return repo_envios.parados(s)


def _parado(s, envio_id: int) -> dict:
    e = repo_envios.envio(s, envio_id)
    if e is None or e["estado"] != "pendiente_de_ti":
        raise NoExiste
    return e


def resolver(engine: Engine, usuaria_id: int, envio_id: int, campo: str, valor: str,
             guardar: bool = False) -> None:
    """Una respuesta suya a un pendiente. Sin nada más pendiente, el envío sigue solo."""
    valor = valor.strip()
    with sesion_de(engine, usuaria_id) as s:
        e = _parado(s, envio_id)
        pausa = next((p for p in e["pendientes"] if p["campo"] == campo), None)
        if pausa is None or not valor:
            raise NoSeResuelve
        motivo = pausa["motivo"]
        if motivo not in ("pregunta", "dato", "consentimiento", "declaracion"):
            raise NoSeResuelve
        if motivo in ("consentimiento", "declaracion") and pausa["tipo"] == "casilla":
            valor = "marcada"   # solo ella la marca
        elif pausa["opciones"] and valor not in pausa["opciones"]:
            raise NoSeResuelve
        tipo = tipo_de_dato(pausa["etiqueta"]) if motivo == "dato" else None
        quedan = [p for p in e["pendientes"] if p["campo"] != campo]
        respuestas = e["respuestas"]
        if motivo != "dato":   # esos solo van cifrados
            respuestas = [*respuestas, Respuesta(campo=campo, valor=valor, origen="tuya").model_dump()]
        repo_envios.cambiar(s, envio_id, estado="pendiente_de_ti" if quedan else "preparando",
                            pendientes=quedan, respuestas=respuestas)
        if guardar and motivo == "pregunta":   # RF-11.8b: solo con su OK
            repo_entrevista.guardar_respuesta(
                s, usuaria_id, origen="formulario", clave=None, catalogo=None, pregunta=pausa["etiqueta"],
                normalizada=normalizar_pregunta(pausa["etiqueta"]), respuesta=valor, prefiere_no=False)
    if tipo:
        poner_dato(engine, usuaria_id, envio_id, tipo, valor)


def decidir(engine: Engine, usuaria_id: int, envio_id: int, accion: str) -> None:
    """«Envíala igual» (RF-11.3c, sale en la tanda siguiente), «Envíala tú» o «Descártala»."""
    with sesion_de(engine, usuaria_id) as s:
        e = _parado(s, envio_id)
        quedan, origen = e["pendientes"], None
        if accion == "igual":
            if not any(p["motivo"] == "eliminatorio" for p in quedan):
                raise NoSeResuelve
            quedan = [p for p in quedan if p["motivo"] != "eliminatorio"]
            origen, estado = "igual", "pendiente_de_ti" if quedan else "en_tanda"
        else:
            quedan, estado = [], "enviala_tu" if accion == "yo" else "cancelada"
        repo_envios.cambiar(s, envio_id, estado=estado, pendientes=quedan, respuestas=e["respuestas"],
                            origen=origen)
        if estado in ("cancelada", "enviala_tu"):
            repo_envios.borrar_datos_de(s, envio_id)


def por_mi(engine: Engine, usuaria_id: int, candidatura_id: int) -> int:
    """«Envíala por mí» (RF-11.2): el envío nace en «preparando»; los bloques C y D lo hacen avanzar."""
    with sesion_de(engine, usuaria_id) as s:
        if not _consentido(s, "envio"):
            raise FaltaConsentimiento
        if s.execute(text("select 1 from candidaturas where id = :i"), {"i": candidatura_id}).first() is None:
            raise NoExiste
        return repo_envios.crear_envio(s, usuaria_id, candidatura_id, "por_mi")
