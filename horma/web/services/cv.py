"""Servicio de CV: comprueba el archivo, guarda su texto filtrado y, si es fuente, encola `perfilar`
(RF-2.1, RF-2.1b, RF-2.10). El archivo no se guarda al subirlo (spec 015, RF-15.36): solo si ella lo pide,
cifrado, en un volumen que solo monta la API."""
import hashlib
import uuid
from pathlib import Path

from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from horma.config import ajustes
from horma.schemas.contacto import Contacto
from horma.tools.clasificar_documento import clasificar_documento
from horma.tools.convertir_cv import ArchivoNoValido, convertir_cv
from horma.tools.datos_delicados import limpiar, neutralizar
from horma.web import cifrado, entidades, legal, originales
from horma.web.db import sesion_de, sesion_sistema
from horma.web.originales import carpeta
from horma.web.repositories import cv as repo
from horma.web.repositories import perfiles
from horma.web.repositories import trazas as repo_trazas
from horma.web.services import contacto as servicio_contacto
from horma.web.services import cuenta as servicio_cuenta
from horma.web.services import estilo as servicio_estilo
from horma.web.services import presupuesto

EXTENSIONES = {"pdf": "pdf", "docx": "docx", "md": "md", "markdown": "md"}
MEDIA = {"pdf": "application/pdf", "md": "text/markdown; charset=utf-8",
         "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
CLASES = ("fuente", "carta")   # «estetico» se retiró (RF-10.5e); los ya subidos se conservan


SIN_ORIGINAL = "No hemos podido guardar el archivo original; tu documento se ha leído bien."


class ArchivoRechazado(Exception):
    def __init__(self, estado: int, motivo: str):
        super().__init__(motivo)
        self.estado, self.motivo = estado, motivo


class NombreRepetido(Exception):
    """Ya hay un CV con ese nombre en la cuenta."""


def exigir_nombre(engine: Engine, usuaria_id: int, tu_nombre: str | None = None) -> None:
    """Sin nombre no se sube ningún CV (RF-15.2). El que escribe ahora se guarda en su contacto."""
    escrito = " ".join((tu_nombre or "").split())
    contacto = servicio_contacto.ver(engine, usuaria_id)
    if escrito and escrito != contacto.nombre:
        try:
            servicio_contacto.guardar(engine, usuaria_id,
                                      Contacto.model_validate({**contacto.model_dump(), "nombre": escrito}))
        except ValueError as e:   # más de 120 caracteres
            raise ArchivoRechazado(422, "Tu nombre es demasiado largo.") from e
    elif not contacto.nombre:
        raise ArchivoRechazado(422, "Escribe tu nombre antes de subir tu CV: sale en tus CV y cartas.")


def _tipo(nombre_original: str) -> str:
    extension = Path(nombre_original).suffix.lower().lstrip(".")
    if extension not in EXTENSIONES:
        raise ArchivoRechazado(415, "Solo se admiten archivos PDF, DOCX o Markdown.")
    return EXTENSIONES[extension]


def subir(engine: Engine, usuaria_id: int, *, contenido: bytes, nombre_original: str,
          nombre: str | None, clase: str | None = None, escrito_por_ella: bool = False,
          tu_nombre: str | None = None) -> dict:
    """Sin `clase`, Horma detecta con reglas si es un CV o una carta (RF-10.14b). Si duda, no guarda nada y
    devuelve `{"duda": True}`: la pantalla pregunta y vuelve a subir con la clase elegida."""
    a = ajustes()
    exigir_nombre(engine, usuaria_id, tu_nombre)
    if clase is not None and clase not in CLASES:
        raise ArchivoRechazado(422, "La clase debe ser «fuente» o «carta».")
    tipo = _tipo(nombre_original)
    if len(contenido) > a.max_cv_bytes:
        raise ArchivoRechazado(413, f"El archivo supera el máximo de {a.max_cv_bytes // (1024 * 1024)} MB.")
    texto = None
    try:
        texto = convertir_cv(contenido, tipo)
    except ArchivoNoValido as e:
        raise ArchivoRechazado(422, str(e)) from e
    texto, cambiados = neutralizar(texto) if texto else (texto, [])   # RF-15.47
    texto, quitadas = limpiar(texto) if texto else (texto, [])   # RF-15.5
    if clase is None:
        detectada = clasificar_documento(texto or "")
        if detectada == "duda":
            return {"duda": True}
        clase = "fuente" if detectada == "cv" else "carta"
    nombre = (nombre or "").strip() or Path(nombre_original).stem[:80] or "CV"

    ruta = f"{uuid.uuid4().hex}.{tipo}"
    try:
        with sesion_de(engine, usuaria_id) as s:
            if repo.nombre_en_uso(s, nombre):
                raise NombreRepetido(nombre)
            cv_id = repo.crear(s, usuaria_id, nombre=nombre, nombre_original=nombre_original[:200],
                               ruta=ruta, tipo=tipo, clase=clase, tamano=len(contenido), texto=texto,
                               huella=_huella(contenido), escrito_por_ella=escrito_por_ella)
            perfil_id = None
            if clase == "fuente":
                perfil_id, _ = perfiles.nueva_version(s, usuaria_id)
                presupuesto.encolar(s, usuaria_id, "perfilar", perfil_id, a.tope_coste_perfilar,
                               a.tope_reintentos_tarea)
            elif clase == "carta":  # solo si aún no hay guía: después, solo con el botón (RF-5.6d)
                servicio_estilo.encolar_si_no_hay_guia(s, usuaria_id)
    except IntegrityError as e:
        raise NombreRepetido(nombre) from e
    return {"id": cv_id, "nombre": nombre, "tipo": tipo, "clase": clase, "perfil_id": perfil_id,
            "lineas_quitadas": quitadas, "nombres_cambiados": cambiados}


MAX_LOTE = 5
TEXTO_MAX_LOTE = "Puedes subir hasta 5 archivos a la vez. Elige 5 o menos."


class LoteDemasiado(Exception):
    """Más de `MAX_LOTE` archivos: no se sube ninguno (RF-10.18b)."""


def _comprobar(nombre_original: str, contenido: bytes) -> tuple[str, str | None]:
    """(tipo, texto) del archivo, o `ArchivoRechazado` con el motivo corto de RF-10.18c."""
    extension = Path(nombre_original).suffix.lower().lstrip(".")
    if extension not in EXTENSIONES:
        raise ArchivoRechazado(415, "formato no admitido")
    maximo = ajustes().max_cv_bytes
    if len(contenido) > maximo:
        raise ArchivoRechazado(413, f"pesa más de {maximo // (1024 * 1024)} MB")
    tipo = EXTENSIONES[extension]
    try:
        return tipo, convertir_cv(contenido, tipo)
    except ArchivoNoValido as e:
        raise ArchivoRechazado(422, "no se ha podido leer") from e


def _huella(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def subir_lote(engine: Engine, usuaria_id: int, *, archivos: list[tuple[str, bytes]],
               clases: list[str] | None = None, cerrar: bool = False, tu_nombre: str | None = None) -> dict:
    """Hasta `MAX_LOTE` documentos de una vez (RF-10.18). Guarda los válidos y devuelve
    `{subidos, repetidos, fallidos, dudosos, perfil}`; `perfil` es `en_marcha`, `aplazado` (sin presupuesto),
    `pendiente_de_respuesta` (hay dudosos) o `None` (nada que rehacer). El perfil se rehace una sola vez, al
    final (RF-10.18f). Sin `archivos`, `cerrar=True` cierra la pregunta: rehace con lo ya guardado
    (RF-10.18e)."""
    if len(archivos) > MAX_LOTE:
        raise LoteDemasiado(TEXTO_MAX_LOTE)
    if not archivos and not cerrar:
        raise ArchivoRechazado(422, "Elige al menos un archivo.")
    if archivos:
        exigir_nombre(engine, usuaria_id, tu_nombre)
    elegidas = [(c or None) for c in (clases or [])]
    if any(c is not None and c not in CLASES for c in elegidas):
        raise ArchivoRechazado(422, "La clase debe ser «fuente» o «carta».")
    elegidas += [None] * (len(archivos) - len(elegidas))

    fallidos: list[dict] = []
    repetidos: list[dict] = []
    dudosos: list[dict] = []
    listos: list[dict] = []
    subidos: list[dict] = []
    with sesion_de(engine, usuaria_id) as s:
        huellas: set[str] = set()
        nombres: set[str] = set()
        for i, (nombre_original, contenido) in enumerate(archivos):
            try:
                tipo, texto = _comprobar(nombre_original, contenido)
                texto, cambiados = neutralizar(texto) if texto else (texto, [])
                texto, quitadas = limpiar(texto) if texto else (texto, [])
            except ArchivoRechazado as e:
                fallidos.append({"nombre": nombre_original, "motivo": e.motivo})
                continue
            huella = _huella(contenido)
            ya = repo.de_huella(s, huella)
            if ya or huella in huellas:
                # con su `id`, la pantalla puede ofrecerle guardar el original que no tiene (RF-15.37)
                repetidos.append({"nombre": nombre_original, "motivo": "ya estaba subido",
                                  **({**ya, "indice": i, "lineas_quitadas": quitadas,
                                      "nombres_cambiados": cambiados} if ya else {})})
                continue
            clase = elegidas[i]
            if clase is None:
                detectada = clasificar_documento(texto or "")
                if detectada == "duda":
                    dudosos.append({"indice": i, "nombre": nombre_original})
                    continue
                clase = "fuente" if detectada == "cv" else "carta"
            nombre = Path(nombre_original).stem[:80] or "CV"
            if nombre.lower() in nombres or repo.nombre_en_uso(s, nombre):
                fallidos.append({"nombre": nombre_original,
                                 "motivo": "ya tienes un documento con ese nombre"})
                continue
            huellas.add(huella)
            nombres.add(nombre.lower())
            listos.append({"nombre_original": nombre_original, "tamano": len(contenido), "huella": huella,
                           "tipo": tipo, "texto": texto, "clase": clase, "nombre": nombre,
                           "quitadas": quitadas, "cambiados": cambiados, "indice": i})
        for x in listos:
            try:
                with s.begin_nested():
                    cv_id = repo.crear(
                        s, usuaria_id, nombre=x["nombre"], nombre_original=x["nombre_original"][:200],
                        ruta=f"{uuid.uuid4().hex}.{x['tipo']}", tipo=x["tipo"], clase=x["clase"],
                        tamano=x["tamano"], texto=x["texto"], huella=x["huella"])
            except IntegrityError:   # dos peticiones a la vez: el índice de nombres manda
                fallidos.append({"nombre": x["nombre_original"],
                                 "motivo": "ya tienes un documento con ese nombre"})
                continue
            subidos.append({"id": cv_id, "nombre": x["nombre"], "tipo": x["tipo"], "clase": x["clase"],
                            "indice": x["indice"], "lineas_quitadas": x["quitadas"],
                            "nombres_cambiados": x["cambiados"]})
        perfil = _rehacer_una_vez(s, usuaria_id, subidos, bool(dudosos))
    return {"subidos": subidos, "repetidos": repetidos, "fallidos": fallidos, "dudosos": dudosos,
            "perfil": perfil}


def _rehacer_una_vez(s, usuaria_id: int, subidos: list[dict], hay_dudosos: bool) -> str | None:
    """El `perfilar` único del lote (RF-10.18f). Con dudosos pendientes solo reserva la versión; sin
    presupuesto la deja reservada para `rehacer_aplazados` (RF-10.18g). Las cartas piden la guía de estilo una
    sola vez."""
    a = ajustes()
    if any(x["clase"] == "carta" for x in subidos):
        servicio_estilo.encolar_si_no_hay_guia(s, usuaria_id)
    en_espera = perfiles.version_en_espera(s)
    if not any(x["clase"] == "fuente" for x in subidos) and en_espera is None:
        return None
    if hay_dudosos:
        perfiles.reservar_en_espera(s, usuaria_id)
        return "pendiente_de_respuesta"
    if en_espera is not None:
        perfil_id = en_espera
        perfiles.quitar_espera(s, perfil_id)
    else:
        perfil_id, _ = perfiles.nueva_version(s, usuaria_id)
    try:
        presupuesto.encolar(s, usuaria_id, "perfilar", perfil_id, a.tope_coste_perfilar,
                            a.tope_reintentos_tarea)
    except presupuesto.SinPresupuesto:
        return "aplazado"   # la versión queda reservada y la recoge `rehacer_aplazados`
    return "en_marcha"


def _rehacer_perfil(s, usuaria_id: int) -> None:
    """Tras quitar un CV del perfil: se rehace con los que quedan; sin ninguno, la usuaria vuelve a
    «Sube tu CV»."""
    a = ajustes()
    if not perfiles.cvs_fuente(s):
        perfiles.retirar_todos(s)
        return
    perfil_id, _ = perfiles.nueva_version(s, usuaria_id)
    try:
        presupuesto.encolar(s, usuaria_id, "perfilar", perfil_id, a.tope_coste_perfilar,
                            a.tope_reintentos_tarea)
    except presupuesto.SinPresupuesto:
        pass   # la versión queda reservada y la recoge `rehacer_aplazados`


def cambiar_clase(engine: Engine, usuaria_id: int, cv_id: int, clase: str) -> dict | None:
    """«¿No es un CV? Cámbialo» (RF-10.14b). De carta a CV, se rehace el perfil con él; de CV a carta,
    sin él."""
    if clase not in CLASES:
        raise ArchivoRechazado(422, "La clase debe ser «fuente» o «carta».")
    with sesion_de(engine, usuaria_id) as s:
        cv = repo.uno(s, cv_id)
        if cv is None:
            return None
        if cv["clase"] == clase:
            return {"id": cv_id, "clase": clase}
        if clase == "fuente" and cv["texto_vacio"]:
            raise ArchivoRechazado(422, "No se pudo leer el texto de este documento.")
        repo.cambiar_clase(s, cv_id, clase)
        if clase == "fuente":
            _rehacer_perfil(s, usuaria_id)
        else:
            if cv["clase"] == "fuente":
                _rehacer_perfil(s, usuaria_id)
            servicio_estilo.encolar_si_no_hay_guia(s, usuaria_id)
    return {"id": cv_id, "clase": clase}


def _quitar_nombres_de(s, usuaria_id: int, cv_id: int) -> int:
    """RF-15.13 y 15.50: con el CV se van los nombres de entidad puestos en datos que salieron de él."""
    fila = perfiles.vigente(s)
    suyos, siguen = [], []
    for v in (fila["datos"] if fila else {}).values():
        for x in v if isinstance(v, list) else [v]:
            suyo = isinstance(x, dict) and (x.get("origen") or {}).get("cv_id") == cv_id
            (suyos if suyo else siguen).append(x)
    numeros = entidades.numeros_en(suyos) - entidades.numeros_en(siguen)
    return entidades.quitar(s, usuaria_id, numeros, siguen)


def eliminar(engine: Engine, usuaria_id: int, cv_id: int) -> dict | None:
    """Quita el CV (fila y texto) y, ya confirmado, su archivo. Si era uno de los CV de los que sale el
    perfil,
    el perfil se rehace con los que quedan; sin ninguno, la usuaria vuelve a «Sube tu CV» (RF-10.14).
    Las candidaturas ya hechas no se tocan. Rehacer gasta del presupuesto del día: sin él, el CV se borra y
    el perfil se rehace en cuanto vuelva a haberlo (`rehacer_aplazados`). None si ese CV no es suyo."""
    with sesion_de(engine, usuaria_id) as s:
        cv = repo.uno(s, cv_id)
        if cv is None:
            return None
        repo.eliminar(s, cv_id)
        repo_trazas.borrar_todas(s)   # llevan texto de su CV (RF-17.58)
        sin_abrir = _quitar_nombres_de(s, usuaria_id, cv_id)
        if cv["clase"] == "fuente":
            _rehacer_perfil(s, usuaria_id)
        if not perfiles.cvs_fuente(s):
            perfiles.purgar_de_cvs_borrados(s)   # RF-15.13: sin CV, nada que salga de ellos
    (carpeta() / cv["ruta"]).unlink(missing_ok=True)
    return {"id": cv_id, **({"copias_sin_abrir": sin_abrir} if sin_abrir else {})}


def rehacer_aplazados(engine: Engine) -> int:
    """Encola el `perfilar` de las versiones que quedaron sin presupuesto, de cada usuaria que ya lo tenga
    (RF-10.14). Lo llama el worker de vez en cuando."""
    a = ajustes()
    n = 0
    with sesion_sistema(engine) as s:
        aplazados = perfiles.aplazados(s)
    for usuaria_id, perfil_id in aplazados:
        with sesion_de(engine, usuaria_id) as s:
            if perfiles.en_espera_de_respuesta(s, perfil_id):
                continue   # aún puede responder la pregunta de un lote (RF-10.18e)
            try:
                presupuesto.encolar(s, usuaria_id, "perfilar", perfil_id, a.tope_coste_perfilar,
                                    a.tope_reintentos_tarea)
                perfiles.quitar_espera(s, perfil_id)
                n += 1
            except presupuesto.SinPresupuesto:
                continue
    return n


def guardar_original(engine: Engine, usuaria_id: int, cv_id: int, contenido: bytes,
                     varios: bool = False) -> bool:
    """«Guardar el original» (RF-15.37 y 15.38): su navegador manda el archivo otra vez; si es el mismo, se
    cifra, se escribe y queda el consentimiento, todo o nada. False si ese documento no es suyo."""
    maximo = ajustes().max_cv_bytes
    if len(contenido) > maximo:
        raise ArchivoRechazado(413, f"El archivo supera el máximo de {maximo // (1024 * 1024)} MB.")
    escrito: Path | None = None
    try:
        with sesion_de(engine, usuaria_id) as s:
            cv = repo.para_guardar_original(s, cv_id)
            if cv is None:
                return False
            if cv["huella"] != _huella(contenido):
                raise ArchivoRechazado(409, "Ese no es el archivo que subiste.")
            servicio_cuenta.anotar_consentimiento(s, usuaria_id, "cv_original", legal.VERSION_CV_ORIGINAL,
                                                  legal.TEXTO_CV_ORIGINAL_VARIOS if varios
                                                  else legal.TEXTO_CV_ORIGINAL)
            if cv["clave_envuelta"] is None:
                try:
                    cifrado_, envuelta = cifrado.cifrar_archivo(contenido)
                except (cifrado.SinClave, ValueError) as e:   # sin clave o mal puesta: nada en claro
                    raise ArchivoRechazado(503, SIN_ORIGINAL) from e
                repo.poner_clave(s, cv_id, envuelta)
                carpeta().mkdir(parents=True, exist_ok=True)
                escrito = carpeta() / cv["ruta"]
                escrito.write_bytes(cifrado_)
    except BaseException:
        if escrito:
            escrito.unlink(missing_ok=True)
        raise
    return True


def purgar_originales(engine: Engine, borrar: bool = False) -> dict:
    """RF-15.42: los originales guardados antes de este bloque no tienen consentimiento. Anota la huella de
    cada uno, borra el archivo y vacía las líneas quitadas que se guardaban. `engine`: el del propietario
    de la base (ve a todas). Sin `borrar`, solo cuenta. Se puede repetir; NO SE DESHACE."""
    with Session(engine) as s, s.begin():
        de_antes = repo.de_antes(s)
        con_archivo = [f for f in de_antes if (carpeta() / f["ruta"]).is_file()]
        hecho = {"archivos": len(con_archivo), "con_lineas": repo.lineas_guardadas(s),
                 # sin huella y sin archivo: o no es la carpeta de los originales, o ya se perdió
                 "sin_archivo": sum(1 for f in de_antes if f["huella"] is None and f not in con_archivo)}
        conocidas = repo.rutas_conocidas(s)
        hecho["sueltos"] = sum(1 for a in carpeta().iterdir()
                               if a.is_file() and a.name not in conocidas) if carpeta().is_dir() else 0
        if not borrar:
            return hecho
        for f in con_archivo:
            if f["huella"] is None:
                repo.poner_huella(s, f["id"], _huella((carpeta() / f["ruta"]).read_bytes()))
        repo.vaciar_lineas(s)
    originales.borrar_archivos([f["ruta"] for f in con_archivo])   # con la huella ya guardada
    return hecho


def listar(engine: Engine, usuaria_id: int) -> list[dict]:
    """Con `tiene_original` (lo guardamos) y `original_legible` (se puede abrir: «Ver» y «Descargar»)."""
    with sesion_de(engine, usuaria_id) as s:
        filas = repo.listar(s)
    for f in filas:
        clave = f.pop("clave_envuelta")
        f["tiene_original"] = clave is not None
        f["original_legible"] = originales.legible(clave)
    return filas


def renombrar(engine: Engine, usuaria_id: int, cv_id: int, nombre: str) -> bool:
    """False si no existe ese CV; `NombreRepetido` si ya hay otro con ese nombre."""
    with sesion_de(engine, usuaria_id) as s:
        if repo.uno(s, cv_id) is None:
            return False
        if repo.nombre_en_uso(s, nombre, excepto_cv=cv_id):
            raise NombreRepetido(nombre)
        repo.renombrar(s, cv_id, nombre)
    return True


def marcar_escrito_por_ella(engine: Engine, usuaria_id: int, cv_id: int, valor: bool) -> bool:
    with sesion_de(engine, usuaria_id) as s:
        return repo.marcar_escrito_por_ella(s, cv_id, valor)


AVISO_DOCX = ("Así se lee tu documento; el diseño original del Word no se puede mostrar aquí.")
AVISO_SIN_ORIGINAL = "Esto es el texto que Horma ha leído; no guardamos tu archivo."
AVISO_ILEGIBLE = "Esto es el texto que Horma ha leído."


def texto(engine: Engine, usuaria_id: int, cv_id: int) -> dict | None:
    """El texto con el que Horma lee un documento: «Ver» de un DOCX (RF-10.14c) y de cualquiera sin original
    (RF-15.39). Solo la dueña (RLS)."""
    with sesion_de(engine, usuaria_id) as s:
        cv = repo.uno(s, cv_id)
        if cv is None:
            return None
        leido = repo.texto(s, cv_id) or ""
    if cv["clave_envuelta"] is None:
        aviso = AVISO_SIN_ORIGINAL
    else:
        aviso = AVISO_DOCX if originales.legible(cv["clave_envuelta"]) else AVISO_ILEGIBLE
    return {"texto": leido, "aviso": aviso}


def archivo(engine: Engine, usuaria_id: int, cv_id: int) -> tuple[dict, bytes] | None:
    """El CV y su original descifrado en memoria, si es suyo (RLS) y lo guardamos (RF-15.39)."""
    with sesion_de(engine, usuaria_id) as s:
        cv = repo.uno(s, cv_id)
    if not cv:
        return None
    contenido = originales.leer(cv["ruta"], cv["clave_envuelta"])
    return None if contenido is None else (cv, contenido)


def borrar_original(engine: Engine, usuaria_id: int, cv_id: int) -> bool:
    """«Borrar el original» (RF-15.40): el texto se queda. False si ese documento no es suyo."""
    with sesion_de(engine, usuaria_id) as s:
        if repo.uno(s, cv_id) is None:
            return False
        rutas = repo.quitar_claves(s, cv_id)
    originales.borrar_archivos(rutas)
    return True
