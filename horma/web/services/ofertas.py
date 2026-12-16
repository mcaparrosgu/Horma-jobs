"""Servicio de ofertas: alta en el catálogo y encolado del flujo procesar_oferta (RF-1.3, RF-1.4)."""
import re
import unicodedata
from datetime import datetime

from sqlalchemy import Engine

from horma.config import ajustes
from horma.tools import candidatura_url, huella_blanda
from horma.tools.normalizar import fecha_publicada, huella
from horma.tools.validar_url import url_canonica
from horma.web.db import sesion_de, sesion_sistema
from horma.web.repositories import importaciones, tareas
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import ofertas as repo
from horma.web.repositories import vigencia as repo_vigencia
from horma.web.services import ingesta as servicio_ingesta
from horma.web.services import presupuesto

TIPO_TAREA = "procesar_oferta"
MAX_TEXTO_EXTRACTO = 1000  # la cabecera y el extracto de 500 caracteres


class FuenteNoValida(Exception):
    """La fuente indicada no existe o no está activa."""


class NoPareceOferta(ValueError):
    """El texto pegado por una usuaria no tiene pinta de oferta de trabajo."""


MIN_PALABRAS_OFERTA = 5
MIN_LETRAS_OFERTA = 25
MOTIVO_NO_OFERTA = ("Ese texto no parece una oferta de trabajo. Pega la oferta completa: puesto, empresa y "
                    "lo que piden u ofrecen.")


# Vocabulario de empleo (RF-5.3i): raíces sin tildes, en español y en inglés. Una oferta real usa varias;
# una receta, un cuento o un correo personal, casi ninguna.
_VOCABULARIO_EMPLEO = re.compile(
    r"\b(ofert|emple|trabajo|trabajar en|puesto|vacante|contrat|salari|sueld|retribu|remuner|brut[oa]s|"
    r"jornada|horari|turno|experiencia|requisit|requi|imprescindible|valorable|se valora|busca|"
    r"necesita|incorpor|candidat|entrevista|funciones|responsabilidad|empresa|cargo|beneficios|"
    r"teletrabajo|remoto|hibrid|presencial|curricul|cv|inscri|titulacion|freelance|autonom|publicad|"
    r"job|role|position|hiring|salary|requirement|experience|responsibilit|apply|candidate|benefits|"
    r"remote|full[- ]time|part[- ]time|skills)"
    r"|\d\s?(k|€|euros)\b")   # una cifra de sueldo («35-40k», «1.200 €»)
MIN_TERMINOS_EMPLEO = 1


def _sin_tildes(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def parece_oferta(texto: str) -> bool:
    """Filtro barato y sin modelo (RF-5.3g, RF-5.3i): sin etiquetas ni enlaces, ¿quedan 5 palabras y 25
    letras, y alguna palabra propia de una oferta de empleo? No decide si es buena oferta; solo deja
    fuera lo que claramente no es texto de una oferta (una receta, un cuento…). Ante la duda, deja pasar:
    rechazar una oferta real es peor que analizar un texto que no lo es."""
    limpio = re.sub(r"<[^>]*>|https?://\S+", " ", texto or "")
    palabras = re.findall(r"[^\W\d_]{2,}", limpio)
    if len(palabras) < MIN_PALABRAS_OFERTA or sum(len(p) for p in palabras) < MIN_LETRAS_OFERTA:
        return False
    terminos = {m.group(0).strip() for m in _VOCABULARIO_EMPLEO.finditer(_sin_tildes(limpio))}
    return len(terminos) >= MIN_TERMINOS_EMPLEO


def recibir(engine: Engine, texto: str, *, fuente: str | None = None, clave_id: int | None = None,
            id_externo: str | None = None, url: str | None = None,
            usuaria_id: int | None = None, caduca_en: datetime | None = None,
            tope_coste: float | None = None,
            tope_reintentos: int | None = None, url_candidatura: str | None = None,
            lugar: dict | None = None) -> dict:
    """Guarda la oferta cruda y, si es nueva, encola su procesado. La carga de la cola es el id.
    Con `usuaria_id` la oferta es privada de esa usuaria (RF-5.3c)."""
    a = ajustes()
    if usuaria_id is not None and not parece_oferta(texto):
        raise NoPareceOferta(MOTIVO_NO_OFERTA)
    with sesion_sistema(engine) as s:
        fuente_id = atribucion = None
        marcas: dict = {}
        if fuente:
            f = repo_ingesta.fuente(s, nombre=fuente)
            if not f or not f["activa"]:
                raise FuenteNoValida(fuente)
            fuente_id, atribucion = f["id"], f["atribucion"]
            excluidos = repo_ingesta.excluidos(s)
            if any(candidatura_url.excluida(u, excluidos) for u in (url, url_candidatura, f["web"])):
                return {"id": None, "estado": None, "nueva": False, "excluida": True}
            sin_copiar = servicio_ingesta.sin_copiar(s, f)
            extracto = servicio_ingesta.solo_extracto(s, f)
            if extracto:  # nunca el texto entero (RF-14.16), venga como venga
                texto = texto[:MAX_TEXTO_EXTRACTO]
            marcas = {"sin_texto_completo": extracto or sin_copiar, "sin_copiar": sin_copiar,
                      "empleo_publico": f["empleo_publico"],
                      "url_candidatura": candidatura_url.clave(url_candidatura or url),
                      "publicada_en": fecha_publicada(texto),
                      "horas_de_vigencia": repo_vigencia.horas_de_vigencia(f), **(lugar or {})}
        oferta_id, estado, nueva = repo.crear(s, texto, fuente_id=fuente_id, clave_id=clave_id,
                                              id_externo=id_externo, url=url, usuaria_id=usuaria_id,
                                              caduca_en=caduca_en, atribucion=atribucion)
        aplazada = vuelve = None
        cambio = None
        if nueva and fuente_id:
            repo.marcar_ingesta(s, oferta_id, marcas)
            if clave := huella_blanda.clave(texto, marcas.get("municipio_ine")):
                repo.agrupar_blanda(s, oferta_id, fuente_id, clave)
        if not nueva and fuente_id and id_externo:
            if marcas["sin_copiar"]:  # guardada antes de la regla
                repo.marcar_sin_copiar(s, oferta_id)
            cambio = repo.cambio_de_fuente(s, oferta_id, texto, url, caduca_en)
        encolar = nueva or (cambio == "reanalizar" and not tareas.pendiente(s, TIPO_TAREA, oferta_id))
        if fuente_id and a.horma_ingesta_lotes:  # la recoge el lote, dentro del tope (RF-14.17)
            encolar = False
        if encolar:
            tope = a.tope_coste_tarea if tope_coste is None else tope_coste
            reintentos = a.tope_reintentos_tarea if tope_reintentos is None else tope_reintentos
            if usuaria_id is None:  # catálogo común: gasto del sistema, sin presupuesto de usuaria
                tareas.encolar(s, None, TIPO_TAREA, oferta_id, tope, reintentos)
            else:
                try:
                    presupuesto.encolar_oferta_propia(s, usuaria_id, oferta_id, tope, reintentos)
                except presupuesto.SinPresupuesto as e:  # se guarda y se analiza en cuanto haya presupuesto
                    aplazada, vuelve = True, e.vuelve
    return {"id": oferta_id, "estado": estado, "nueva": nueva, **({"cambiada": True} if cambio else {}),
            **({"aplazada": True, "vuelve": vuelve} if aplazada else {})}


def encolar_propias_aplazadas(engine: Engine) -> int:
    """Encola el análisis de las ofertas propias que quedaron sin presupuesto, de cada usuaria que ya lo
    tenga (RF-10.9e). Lo llama el worker de vez en cuando."""
    a = ajustes()
    n = 0
    with sesion_sistema(engine) as s:
        for oferta_id, usuaria_id in repo.propias_sin_tarea(s):
            try:
                presupuesto.encolar_oferta_propia(s, usuaria_id, oferta_id, a.tope_coste_tarea,
                                                  a.tope_reintentos_tarea)
                n += 1
            except presupuesto.SinPresupuesto:
                continue
    return n


def releer(engine: Engine, texto: str, oferta_id: int, usuaria_id: int) -> dict:
    """«Leer de nuevo» (RF-11.29): el texto recién leído sustituye al de esa misma oferta. Si es igual, no
    cambia nada y no se analiza otra vez; si cambió, se borra su análisis y sus notas y se vuelve a analizar.
    El id no cambia: sus candidaturas siguen enlazadas."""
    if not parece_oferta(texto):
        raise NoPareceOferta(MOTIVO_NO_OFERTA)
    a = ajustes()
    with sesion_sistema(engine) as s:
        guardada = repo.huella_y_estado_propia(s, oferta_id, usuaria_id)
        if guardada is None:
            raise ValueError(f"la oferta {oferta_id} no es de esta usuaria")
        if guardada[0] == huella(texto) and guardada[1] != "error":   # una en error se vuelve a analizar
            return {"id": oferta_id, "cambiada": False}
        repo.actualizar_texto(s, oferta_id, texto)
        with sesion_de(engine, usuaria_id) as propia:
            repo.borrar_notas(propia, oferta_id)
        try:
            presupuesto.encolar_oferta_propia(s, usuaria_id, oferta_id, a.tope_coste_tarea,
                                              a.tope_reintentos_tarea)
        except presupuesto.SinPresupuesto:  # queda pendiente y se analiza en cuanto haya presupuesto
            pass
    return {"id": oferta_id, "cambiada": True}


def pedir_lectura_url(engine: Engine, usuaria_id: int, url: str, releer: bool = False) -> dict:
    """Encola la lectura de una URL de oferta, privada de la usuaria (RF-5.3f). Sin reintentos.
    RF-11.29: una URL que ya añadió (sin parámetros de seguimiento) no se lee otra vez: se devuelve la oferta
    (`repetida`); con `releer` se lee de nuevo y se actualiza esa misma oferta. Si ya se está leyendo,
    se devuelve esa lectura."""
    a = ajustes()
    url = url.strip()
    canonica = url_canonica(url)
    with sesion_de(engine, usuaria_id) as s:
        previa = next((o for o in repo.propias_con_url(s, usuaria_id)
                       if url_canonica(o["url"]) == canonica), None)
        if previa and not releer:
            return {"repetida": True, "oferta_id": previa["id"], "anadida_en": previa["creada_en"],
                    "titulo": previa["titulo"]}
        if not previa:
            en_curso = next((i for i in importaciones.pendientes(s)
                             if url_canonica(i["url"]) == canonica), None)
            if en_curso:
                return {"id": en_curso["id"], "estado": "pendiente"}
        importacion = importaciones.crear(s, usuaria_id, url, previa["id"] if previa else None)
        presupuesto.encolar(s, usuaria_id, "leer_url", importacion, a.tope_coste_tarea, 1)
    return {"id": importacion, "estado": "pendiente"}


def estado_lectura_url(engine: Engine, usuaria_id: int, importacion_id: int) -> dict | None:
    with sesion_de(engine, usuaria_id) as s:
        fila = importaciones.fila(s, importacion_id)
    return {k: fila[k] for k in ("id", "estado", "motivo", "oferta_id")} if fila else None


def por_estado(engine: Engine, usuaria_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        return repo.por_estado(s)


def catalogo(engine: Engine, usuaria_id: int) -> list[dict]:
    """El catálogo común con su auditoría y su taxonomía (RF-8.2c)."""
    with sesion_de(engine, usuaria_id) as s:
        filas = repo.listar(s)
    with sesion_sistema(engine) as s:
        return repo.marcar_fuente_desconocida(filas, s)


def propias(engine: Engine, usuaria_id: int) -> list[dict]:
    """Las ofertas que la usuaria ha añadido, con el avance de su análisis (RF-8.2c, RF-8.7)."""
    with sesion_de(engine, usuaria_id) as s:
        filas = repo.propias(s, usuaria_id)
    with sesion_sistema(engine) as s:  # `procesar_oferta` y `fuentes` son del sistema
        repo.marcar_fuente_desconocida(filas, s)
        avance = repo.progreso_de_analisis(s, [f["id"] for f in filas])
    return [{**f, "progreso": avance.get(f["id"])} for f in filas]


def original(engine: Engine, usuaria_id: int, oferta_id: int) -> dict | None:
    with sesion_de(engine, usuaria_id) as s:
        return repo.original(s, oferta_id)


def procesar_en_linea(engine: Engine) -> str | None:
    """Solo desarrollo (`horma_flujo_en_linea`): procesa una tarea sin worker aparte."""
    from horma.web.queue import worker  # aquí y no arriba: el worker importa este servicio
    return worker.procesar_una(engine)
