"""Candidatura (fase 3): esquemas y máquina de estados como funciones puras (RF-3.1, RF-3.7, RF-3.9).

Dos campos, dos máquinas (plan): `estado` es el de la candidatura (borrador → aprobada → enviada →
entrevista, y `cerrada` con motivo desde cualquiera) y `preparacion` es el resultado del flujo
(en_curso, lista, pendiente_de_ti, error). El flujo nunca cambia `estado`; solo lo cambian las
funciones `transicion()` y `transicion_por_respuesta()`, que no tocan base de datos ni disco."""
import re
from datetime import date, datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

Estado = Literal["borrador", "aprobada", "enviada", "entrevista", "cerrada"]
Preparacion = Literal["en_curso", "lista", "pendiente_de_ti", "error", "en_espera"]
Canal = Literal["correo", "web", "linkedin", "otro"]  # lista ampliable (P3)
MotivoCierre = Literal["rechazo", "descartada", "retirada", "contratada"]  # contratada: RF-10.17
EtiquetaRespuesta = Literal["entrevista", "rechazo", "piden_informacion", "otro"]
TipoProblema = Literal["sin_origen", "inflado", "promesa", "rasgo_personal", "repite_cv", "incoherente",
                       "suena_a_ia"]
TipoEvento = Literal["transicion", "nota"]
OrigenEvento = Literal["usuaria", "correo"]
DocumentoRevisado = Literal["cv", "carta"]
DocumentoAviso = Literal["cv", "carta", "oferta"]  # «oferta»: aviso de texto manipulado (RF-4.5b)
TipoAviso = Literal["no_consta", "revisa", "dudoso"]  # los tres grupos de «Revisa esto» (RF-10.13)

ESTADOS: tuple[str, ...] = get_args(Estado)
CANALES: tuple[str, ...] = get_args(Canal)
MOTIVOS_CIERRE: tuple[str, ...] = get_args(MotivoCierre)
MAX_CANAL_OTRO = 60

# Transiciones permitidas sin contar «cerrada», a la que se llega desde cualquier estado vivo.
_SIGUIENTE: dict[str, str] = {"borrador": "aprobada", "aprobada": "enviada", "enviada": "entrevista"}


class TrazaFrase(BaseModel):
    frase: str = Field(min_length=1, description="Línea del documento, tal cual.")
    fragmento: str = Field(min_length=1, description="Cita literal de la fuente de la que sale.")
    fragmentos: list[str] = Field(
        default_factory=list, max_length=3,
        description="Hasta tres citas literales cuando la línea junta frases distintas (RF-13.2); la primera "
                    "es `fragmento`. Vacía en las trazas guardadas con una sola cita.")

    @model_validator(mode="after")
    def _hasta_tres_citas(self):
        if len(self.citas) > 3:
            raise ValueError("Una línea admite hasta tres citas")
        return self

    @property
    def citas(self) -> list[str]:
        """Todas las citas de la línea, sin repetir y con `fragmento` primero."""
        return list(dict.fromkeys([self.fragmento, *self.fragmentos]))


class Hueco(BaseModel):
    requisito: str = Field(min_length=1, description="Lo que la oferta pide y el perfil no tiene.")
    propuesta: str = Field(min_length=1, description="Qué puede hacer la usuaria al respecto.")


class Problema(BaseModel):
    documento: DocumentoRevisado
    tipo: TipoProblema
    frase: str = Field(description="Frase afectada del documento.")
    motivo: str

    @model_validator(mode="after")
    def _repite_cv_es_de_la_carta(self):
        if self.tipo == "repite_cv" and self.documento == "cv":
            raise ValueError("«repite_cv» solo existe para la carta")
        return self


class Aviso(BaseModel):
    """Lo que la usuaria ve en «Revisa esto»: en lenguaje llano, sin prefijos, junto a su frase (RF-3.6c)."""

    documento: DocumentoAviso
    frase: str | None = Field(default=None, description="Frase del documento a la que se refiere.")
    mensaje: str = Field(min_length=1)
    tipo: TipoAviso = Field(default="revisa",
                            description="Grupo en el que se ve; las antiguas, sin él, van en «revisa».")


TEXTO_SIN_CARTA = "Esta oferta no pide carta."
TEXTO_SIN_CARTA_PEDIDA = "Has pedido preparar esta candidatura sin carta."
TEXTO_AVISO_OFERTA = "Esta oferta contiene texto que intenta dar órdenes a la IA; no se ha obedecido."


def hay_aviso_pendiente(avisos: "list[Aviso] | list[dict]") -> bool:
    """¿Hay algún aviso del CV o de la carta? El de la oferta informa, pero no deja la candidatura
    pendiente de la usuaria (RF-4.5d)."""
    return any((a["documento"] if isinstance(a, dict) else a.documento) != "oferta" for a in avisos)


# Textos de los avisos: los escribe el código, no el modelo (estables y traducibles).
TEXTOS_PROBLEMA: dict[str, str] = {
    "sin_origen": "Esto no aparece en lo que sabemos de ti; revisa que sea cierto.",
    "inflado": "Suena más grande de lo que consta; ajusta el cargo, la cifra o la duración.",
    "promesa": "Promete algo que no podemos respaldar; quítalo o suavízalo.",
    "rasgo_personal": "Habla de cómo eres en vez de lo que has hecho; cuenta un hecho.",
    "repite_cv": "Repite lo que ya dice el CV; cuenta por qué encajas con esta oferta.",
    "incoherente": "No casa con el resto del documento: fechas, resumen o secciones; revisa que cuadre.",
    "suena_a_ia": "Suena genérico o artificial; cuéntalo con un hecho concreto tuyo.",
}
TEXTOS_ERROR: dict[str, str] = {
    "sin_traza": "No hemos podido comprobar de dónde sale esta frase; revisa que sea cierta.",
    "fragmento": "No hemos podido comprobar de dónde sale esta frase; revisa que sea cierta.",
    "dato_nuevo": "Incluye «{dato}», que no consta en lo que sabemos de ti; revisa que sea cierto.",
    "fecha": "La fecha {dato} no aparece en lo que sabemos de ti; revisa que sea correcta.",
    "rasgo": "Menciona un dato personal ({dato}); quítalo del documento.",
    "estructura": "Revisa el CV: {dato}.",
    "muletilla": "Suena a texto genérico de IA («{dato}»); cuéntalo con un hecho tuyo.",
    "rubrica": "{dato}",
    "otro": "Hay algo que revisar aquí.",
}
# Frases sin origen o con un dato que no consta: van en «Dato dudoso» (RF-10.13); el resto, en «Revisa».
CLAVES_DUDOSAS = frozenset({"sin_traza", "fragmento", "dato_nuevo", "fecha"})
_RE_FRASE_FINAL = re.compile(r"frase «(.+)»\)?$")
_RE_COMILLAS = re.compile(r"«(.+?)»")


def aviso_de_problema(p: "Problema") -> Aviso:
    """El aviso de un problema del juez: el texto sale del tipo, no del motivo que escribió el modelo."""
    return Aviso(documento=p.documento, frase=p.frase or None, mensaje=TEXTOS_PROBLEMA[p.tipo],
                 tipo="dudoso" if p.tipo == "sin_origen" else "revisa")


def aviso_de_error(documento: str, error: str, contenido: str = "") -> Aviso:
    """El aviso de un error de `comprobar` (`verificar_trazabilidad`, `rasgos_personales`, `errores_ats`).
    Clasifica por la forma del mensaje de cada herramienta; lo que no reconoce da el texto genérico."""
    def aviso(clave: str, dato: str = "", frase: str | None = None) -> Aviso:
        return Aviso(documento=documento, frase=frase, mensaje=TEXTOS_ERROR[clave].format(dato=dato),
                     tipo="dudoso" if clave in CLAVES_DUDOSAS else "revisa")

    if error.startswith("Fecha que no está en"):
        fecha = error.rsplit(": ", 1)[-1]
        linea = next((x.strip() for x in contenido.splitlines() if fecha in x), None)
        return aviso("fecha", fecha, linea)
    if error.startswith("Frase sin origen en la traza"):
        m = re.search(r"«(.+)»$", error)
        return aviso("sin_traza", frase=m.group(1) if m else None)
    if error.startswith("El fragmento no está en"):
        m = _RE_FRASE_FINAL.search(error)
        return aviso("fragmento", frase=m.group(1) if m else None)
    if "no aparece en el fragmento de origen" in error:
        m = _RE_FRASE_FINAL.search(error)
        termino = _RE_COMILLAS.match(error)
        return aviso("dato_nuevo", termino.group(1) if termino else "", m.group(1) if m else None)
    if error.startswith(("Rúbrica del CV: ", "Rúbrica de la carta: ")):
        return aviso("rubrica", error.split(": ", 1)[1])
    if error.startswith("Muletilla de IA"):
        m = _RE_FRASE_FINAL.search(error)
        dato = error.split(": ", 1)[-1].split(" (frase")[0]
        return aviso("muletilla", dato, m.group(1) if m else None)
    if error.startswith("Estructura del CV"):
        return aviso("estructura", error.split(": ", 1)[-1].rstrip("."))
    if error.startswith("Rasgo personal"):
        return aviso("rasgo", error.split(": ", 1)[-1])
    if error.startswith("Formato del CV"):
        return Aviso(documento=documento, frase=None, tipo="revisa",
                     mensaje=texto_de_formato(error.split(": ", 1)[-1]))
    return aviso("otro")


# Cada problema de formato, en una frase que se entienda sin saber qué es un filtro de CV (RF-10.16b).
_FILTROS = "los programas con los que las empresas filtran los CV"
TEXTOS_FORMATO: dict[str, str] = {
    "lleva una tabla": f"Tu CV lleva una tabla y {_FILTROS} a veces no la leen. Pasa ese contenido a líneas "
                       "de texto.",
    "lleva una imagen": f"Tu CV lleva una imagen y {_FILTROS} no leen imágenes. Quítala y escribe el dato "
                        "como texto.",
    "lleva etiquetas HTML": f"Tu CV lleva código de formato (etiquetas HTML) que {_FILTROS} pueden leer mal. "
                            "Quítalo.",
    "no tiene encabezados": f"Tu CV no tiene secciones con título (Experiencia, Formación…). Añádelas: "
                            f"{_FILTROS} "
                            "las usan para encontrar cada dato.",
}
_RE_ENCABEZADO = re.compile(r"encabezado no estándar: «(.+)»")


def texto_de_formato(error: str) -> str:
    """La frase para la usuaria de un error de `errores_ats`."""
    m = _RE_ENCABEZADO.match(error)
    if m:
        return (f"La sección «{m.group(1)}» tiene un título poco habitual y {_FILTROS} podrían no "
                "reconocerla. Cámbialo por uno común: Experiencia, Formación, Idiomas, Habilidades o "
                "Información adicional.")
    for clave, texto in TEXTOS_FORMATO.items():
        if error.startswith(clave):
            return texto
    return f"Revisa el formato de tu CV para que {_FILTROS} lo lean bien: {error}."


class Candidatura(BaseModel):
    """Fila de `candidaturas` (migraciones 0006 y 0007)."""

    id: int | None = None
    usuaria_id: int
    oferta_id: int
    cv_base_id: int | None = None  # nulo hasta que lo elige el flujo
    cv_base_motivo: str | None = None
    perfil_version: int | None = None
    estado: Estado = "borrador"
    motivo_cierre: MotivoCierre | None = None
    preparacion: Preparacion = "en_curso"
    motivo_error: str | None = None
    cv_contenido: str = ""
    cv_traza: list[TrazaFrase] = Field(default_factory=list)
    carta_contenido: str = ""
    carta_traza: list[TrazaFrase] = Field(default_factory=list)
    huecos: list[Hueco] = Field(default_factory=list)
    avisos: list[Aviso] = Field(default_factory=list)
    problemas_juez: list[Problema] = Field(default_factory=list)
    cobertura_ats: float | None = Field(default=None, ge=0, le=1)
    redacciones_cv: int = Field(default=0, ge=0)
    redacciones_carta: int = Field(default=0, ge=0)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
    lectura_ia: list[dict] = Field(default_factory=list, description="Panel: lo que lee el `lector-ia`.")
    preguntas_persona: list[dict] = Field(default_factory=list, description="Panel: E1-E10 del juez.")
    canal: Canal | None = None
    canal_otro: str | None = Field(default=None, max_length=MAX_CANAL_OTRO)
    enviada_en: date | None = None
    creado_en: datetime | None = None
    actualizado_en: datetime | None = None


class EventoCandidatura(BaseModel):
    """Fila de `candidatura_eventos`: historial de la candidatura."""

    id: int | None = None
    usuaria_id: int | None = None
    candidatura_id: int
    de: Estado | None = None
    a: Estado | None = None
    motivo: str | None = None
    canal: Canal | None = None
    origen: OrigenEvento = "usuaria"
    tipo: TipoEvento = "transicion"
    creado_en: datetime | None = None


class EstadoCandidatura(BaseModel):
    """Estado tipado del flujo `candidatura` (RF-3.1); cada paso lo valida con este modelo.

    Las entradas del flujo (oferta, perfil, CV maestro, CV base) y los datos de trabajo entre pasos
    (errores de `comprobar`, palabras sugeridas…) viajan en el `dict` del estado y no se tipan aquí."""

    model_config = ConfigDict(extra="allow")

    cv_base_id: int | None = None
    cv_base_motivo: str | None = None
    cv_contenido: str = ""
    cv_traza: list[TrazaFrase] = Field(default_factory=list)
    carta_contenido: str = ""
    carta_traza: list[TrazaFrase] = Field(default_factory=list)
    huecos: list[Hueco] = Field(default_factory=list)
    avisos: list[Aviso] = Field(default_factory=list)
    problemas_juez: list[Problema] = Field(default_factory=list, description="Los del único juicio.")
    cobertura_ats: float | None = Field(default=None, ge=0, le=1)
    vuelta_hecha: bool = False
    redacciones_cv: int = Field(default=0, ge=0, le=2)
    redacciones_carta: int = Field(default=0, ge=0, le=2)
    instrucciones_embebidas: list[str] = Field(default_factory=list)
    lectura_ia: list[dict] = Field(default_factory=list)
    preguntas_persona: list[dict] = Field(default_factory=list)
    preparacion: Preparacion = "en_curso"
    motivo_error: str | None = None


class Propuesta(BaseModel):
    """Lo que Horma propone tras clasificar la respuesta de una empresa; la usuaria confirma o descarta."""

    tipo: Literal["transicion", "nota", "ninguna"]
    destino: Estado | None = None
    motivo: MotivoCierre | None = None


class TransicionInvalida(ValueError):
    """La transición no está permitida o le faltan datos."""


def transicion(estado: str, destino: str, motivo: str | None = None, *, fecha: date | None = None,
               canal: str | None = None, canal_otro: str | None = None) -> str:
    """Valida el paso de `estado` a `destino` y devuelve `destino`; si no es legal, lanza
    `TransicionInvalida`. `cerrada` exige un motivo y es final; `enviada` exige la fecha (el canal es
    opcional, P3)."""
    if estado not in ESTADOS or destino not in ESTADOS:
        raise TransicionInvalida(f"Estado desconocido: «{estado}» → «{destino}»")
    if estado == "cerrada":
        raise TransicionInvalida("Una candidatura cerrada no admite más cambios")
    if destino == "cerrada":
        if motivo not in MOTIVOS_CIERRE:
            raise TransicionInvalida(f"Para cerrarla hace falta un motivo: {', '.join(MOTIVOS_CIERRE)}")
        return destino
    if _SIGUIENTE.get(estado) != destino:
        raise TransicionInvalida(f"No se puede pasar de «{estado}» a «{destino}»")
    if destino == "enviada":
        if fecha is None:
            raise TransicionInvalida("Para marcarla como enviada hace falta la fecha")
        if canal is not None and canal not in CANALES:
            raise TransicionInvalida(f"Canal desconocido: «{canal}»")
        if canal_otro is not None and canal != "otro":
            raise TransicionInvalida("El texto del canal solo vale con «otro»")
        if canal_otro is not None and len(canal_otro) > MAX_CANAL_OTRO:
            raise TransicionInvalida(f"El texto del canal admite {MAX_CANAL_OTRO} caracteres como máximo")
    return destino


def aprobacion_por_regla(estado: str, *, activa: bool, pausada: bool, consentida: bool) -> str:
    """RT-10: sin la sesión de su dueña, un borrador solo lo aprueba una regla de envío que ella ha activado y
    confirmado (consentimiento vigente) y que no está pausada."""
    if not activa or pausada or not consentida:
        raise TransicionInvalida("La regla de envío no está en marcha: la candidatura la apruebas tú")
    return transicion(estado, "aprobada")


def transicion_por_respuesta(estado: str, etiqueta: str) -> Propuesta:
    """Propuesta para una respuesta clasificada. Solo si es legal desde `estado`; si no, «ninguna»."""
    ninguna = Propuesta(tipo="ninguna")
    if estado not in ESTADOS or estado == "cerrada":
        return ninguna
    if etiqueta == "entrevista":
        return Propuesta(tipo="transicion", destino="entrevista") if estado == "enviada" else ninguna
    if etiqueta == "rechazo":
        return Propuesta(tipo="transicion", destino="cerrada", motivo="rechazo")
    if etiqueta == "piden_informacion":
        return Propuesta(tipo="nota")
    return ninguna
