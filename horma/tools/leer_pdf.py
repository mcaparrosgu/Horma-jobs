"""Lector de programas de selección (RF-13.13): lee el PDF final como lo haría un ATS y dice qué se lee mal.

Código puro: recibe el PDF, el Markdown del que sale y el contacto, y devuelve los fallos, graves o no. Graves
(frenan «Aprobar y descargar», RF-13.20): texto, orden, contacto, oculto y fuentes. El resto avisa.
Qué se comprueba:
- el texto de cada línea del documento está en el PDF, entero, con tildes y «ñ» (`texto`);
- las líneas salen en orden y cada puesto, seguido (`orden`);
- nombre, correo y teléfono están en la primera página (en la carta, el nombre también al pie) (`contacto`);
- nada oculto: texto blanco, diminuto o fuera de la página (`oculto`), ni palabras añadidas en los metadatos
  (`metadatos`);
- las fuentes van incrustadas (`fuentes`) y el PDF pesa menos de 2,5 MB (`peso`)."""
import io
import re
import unicodedata
from dataclasses import dataclass

from pypdf import PdfReader

from horma.schemas.contacto import Contacto
from horma.tools.texto_invisible import paginas_sin_invisible
from horma.tools.verificar_trazabilidad import frases

PESO_MAXIMO = int(2.5 * 1024 * 1024)
GRAVES = frozenset({"texto", "orden", "contacto", "oculto", "fuentes"})
AVISO_SIN_TELEFONO = "Añade tu teléfono en Perfil: sin él, la empresa no puede llamarte."

_PALABRAS = re.compile(r"[^\W_]+", re.UNICODE)
_MARCAS = re.compile(r"\*\*|__|`")


@dataclass(frozen=True)
class Fallo:
    clave: str       # texto, orden, contacto, oculto, fuentes, metadatos, peso, sin_telefono
    mensaje: str     # en llano, para la usuaria o para la administradora

    @property
    def grave(self) -> bool:
        return self.clave in GRAVES


def _palabras(texto: str) -> list[str]:
    return _PALABRAS.findall(unicodedata.normalize("NFC", _MARCAS.sub("", texto)).casefold())


def _en_texto(palabras: list[str]) -> str:
    return " " + " ".join(palabras) + " "


def _fuentes_sin_incrustar(lector: PdfReader) -> list[str]:
    sin: list[str] = []
    for pagina in lector.pages:
        fuentes = (pagina.get("/Resources") or {}).get("/Font") or {}
        for ref in fuentes.values():
            f = ref.get_object()
            if f.get("/Subtype") == "/Type0":
                f = f["/DescendantFonts"][0].get_object()
            descriptor = f.get("/FontDescriptor")
            ficheros = descriptor.get_object() if descriptor else {}
            if not any(k in ficheros for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                sin.append(str(f.get("/BaseFont", "?")))
    return list(dict.fromkeys(sin))


def _metadatos_ajenos(lector: PdfReader) -> list[str]:
    """Autor, asunto y palabras clave deben ir vacíos (ahí se esconden palabras para los programas); el título
    es el que pone Horma, «CV · puesto», y no puede ser largo."""
    meta = lector.metadata or {}
    ajenas = [f"{campo[1:].lower()}: {meta[campo]}" for campo in ("/Author", "/Subject", "/Keywords")
              if str(meta.get(campo) or "").strip()]
    if len(str(meta.get("/Title") or "")) > 160:
        ajenas.append("título demasiado largo")
    return ajenas


def leer_pdf(pdf: bytes, markdown: str, contacto: Contacto | None = None, nombre: str | None = None,
             tipo: str = "cv") -> list[Fallo]:
    fallos: list[Fallo] = []
    lector = PdfReader(io.BytesIO(pdf))
    paginas = [(p.extract_text() or "") for p in lector.pages]
    todo = _en_texto(_palabras("\n".join(paginas)))
    primera = _en_texto(_palabras(paginas[0] if paginas else ""))

    # texto y orden: cada línea del documento, seguida, y en el orden del documento
    sin_texto, desordenadas, pos = [], [], 0
    for linea in frases(markdown):
        palabras = _palabras(linea)
        if not palabras:
            continue
        aguja = _en_texto(palabras)
        i = todo.find(aguja, pos)
        if i >= 0:
            pos = i + len(aguja) - 1
        elif aguja in todo:
            desordenadas.append(linea)
        else:
            sin_texto.append(linea)
    if sin_texto:
        fallos.append(Fallo("texto", f"El PDF no tiene como texto {len(sin_texto)} línea(s) del documento, "
                                     f"por ejemplo «{sin_texto[0]}»."))
    if desordenadas:
        fallos.append(Fallo("orden", f"El PDF no se lee de arriba abajo: «{desordenadas[0]}» sale fuera de "
                                     "su sitio."))

    # contacto: nombre, correo y teléfono, como texto, en la primera página
    c = contacto or Contacto()
    faltan = []
    if tipo == "cv":   # el nombre del documento (su «# Nombre») manda sobre el del perfil: ya se leyó arriba
        h1 = next((m.group(1) for x in markdown.splitlines() if (m := re.match(r"^#\s+(.+)$", x))), None)
        nombre = h1 or nombre
    if nombre and _en_texto(_palabras(nombre)) not in primera:
        faltan.append("el nombre")
    if c.correo and c.correo.casefold() not in re.sub(r"\s+", "", "".join(paginas[:1])).casefold():
        faltan.append("el correo")
    if c.telefono:
        digitos = re.sub(r"\D", "", c.telefono)
        if digitos not in re.sub(r"\D", "", paginas[0] if paginas else ""):
            faltan.append("el teléfono")
    if tipo == "carta" and nombre and paginas and _en_texto(_palabras(nombre)) not in _en_texto(
            _palabras(paginas[-1])):
        faltan.append("el nombre al pie")
    if faltan:
        fallos.append(Fallo("contacto", f"En el PDF no se lee como texto {' ni '.join(faltan)}."))
    if contacto is not None and not c.telefono:
        fallos.append(Fallo("sin_telefono", AVISO_SIN_TELEFONO))

    # oculto
    if paginas_sin_invisible(pdf):
        fallos.append(Fallo("oculto", "El PDF lleva texto que no se ve (blanco, diminuto o fuera de la "
                                      "página)."))
    if ajenas := _metadatos_ajenos(lector):
        fallos.append(Fallo("metadatos", f"El PDF lleva palabras en sus metadatos: {'; '.join(ajenas)}."))

    # fuentes y peso
    if sin := _fuentes_sin_incrustar(lector):
        fallos.append(Fallo("fuentes", f"Fuentes sin incrustar: {', '.join(sin)}."))
    if len(pdf) > PESO_MAXIMO:
        fallos.append(Fallo("peso", f"El PDF pesa {len(pdf) / 1024 / 1024:.1f} MB (máximo 2,5)."))
    return fallos


def fallos_graves(fallos: list[Fallo]) -> list[Fallo]:
    return [f for f in fallos if f.grave]
