"""Convierte un Markdown sencillo en PDF (RF-3.8b, RF-10.4d). Código puro: devuelve bytes, no toca el disco
salvo para leer las fuentes incluidas.

Seis diseños (D-281), con la tipografía de la marca (Familjen Grotesk y DM Mono, licencia OFL) y todo en
texto real, sin tablas ni imágenes (RF-10.4b):
- `tipo="cv"`: nombre grande, titular debajo en gris, secciones en mayúsculas con una línea fina,
  «puesto · empresa» en negrita con las fechas a la derecha, habilidades e idiomas en una línea.
- `tipo="carta"`: solo párrafos, sin negritas ni secciones; con nombre y contacto en la cabecera y el nombre
  al pie.

El contacto (RF-13.25) llega ya compuesto desde fuera, como una línea de texto: bajo el nombre del CV y en la
cabecera de la carta. Ningún agente lo ve: el flujo solo lo pasa en `entregar`.

Sin páginas sueltas (RF-10.14o): una sección no empieza al pie de una página ni deja una línea sola en la
siguiente; si la última página sale con menos de tres líneas, se vuelve a componer algo más apretado.

Usa `fpdf2` (Python puro). Si faltan las fuentes de la marca, cae a DejaVu Sans, que cubre Unicode."""
import io
import re
from pathlib import Path

from fpdf import FPDF
from pypdf import PdfReader

_FUENTES = Path(__file__).resolve().parent.parent / "assets" / "fuentes"
_MARCAS = re.compile(r"\*\*|__|`")
_ENCABEZADO = re.compile(r"^\s*(#{1,6})\s+(.*)$")
_VINETA = re.compile(r"^\s*[-*+•]\s+(.*)$")
_NEGRITA_ENTERA = re.compile(r"^\s*\*\*(.+)\*\*\s*$")
_MESES = re.compile(r"\b(ene|feb|mar|abr|may|jun|jul|ago|sep|sept|oct|nov|dic|"
                    r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|actualidad|presente|actual|hoy)\b\.?",
                    re.IGNORECASE)
_EN_UNA_LINEA = {"habilidades", "idiomas"}

_TINTA = (20, 20, 20)
_GRIS = (110, 110, 110)
_LINEA = (190, 190, 190)
_BANDA = (236, 236, 236)


def _rgb(hexa: str) -> tuple[int, int, int]:
    return int(hexa[1:3], 16), int(hexa[3:5], 16), int(hexa[5:7], 16)


# Paletas cerradas de color de acento (spec 013, RF-13.26b, D-281 y D-302): todas con 4,5:1 o más
# sobre su fondo (WCAG AA). No hay selector libre: nadie elige un color ilegible para una empresa.
PALETA_CLARA: dict[str, tuple[str, str]] = {   # fondo claro: diseños 1, 2, 3, 5 y 6
    "cobalto": ("Cobalto", "#2E43B0"), "granate": ("Granate", "#9B2335"),
    "petroleo": ("Petróleo", "#1F5F7A"), "grafito": ("Grafito", "#3A3F45"),
    "verdeazulado": ("Verde azulado", "#0E6E66"), "fucsia": ("Fucsia", "#B3125F"),
    "violeta": ("Violeta eléctrico", "#5A33D6"), "esmeralda": ("Esmeralda", "#08794F"),
    "mandarina": ("Mandarina", "#AC4108"), "tomate": ("Rojo tomate", "#C4262E")}
PALETA_OSCURA: dict[str, tuple[str, str]] = {   # fondo negro: diseño 4
    "crema": ("Crema", "#EFE8DA"), "salvia": ("Salvia", "#B9D3B0"), "cielo": ("Cielo", "#A9C8E8"),
    "melocoton": ("Melocotón", "#F2B99A"), "lavanda": ("Lavanda", "#C9B8EA"),
    "mostaza": ("Mostaza", "#E6C770"), "limon": ("Limón", "#E4F25C"), "chicle": ("Rosa chicle", "#FF86C8"),
    "turquesa": ("Turquesa neón", "#5CF0DC"), "naranja": ("Naranja", "#FF9F43"),
    "azul": ("Azul eléctrico", "#74A7FF"), "lima": ("Verde lima", "#9BF06B")}

# Seis diseños numerados (D-281). Todos de una columna y con texto real, para que un programa de
# selección lo lea igual (RF-10.4b): sin `position` en las viñetas y sin ligaduras (fpdf2 no las aplica).
#   `paleta`/`color`: colores de acento posibles y el de fábrica; `fondo`: color de la página (o None);
#   `tinta`, `gris`, `linea`: texto, texto tenue y filetes; `fuente`: «marca» (Familjen Grotesk y DM Mono) o
#   «carlito»; `nombre`: tamaño del nombre; `cuerpo`: tamaño del texto; `margen`: margen lateral en mm;
#   `seccion`: cómo se marca un título («linea», «barra», «fondo», «arriba», «cartel» o «lateral»);
#   `mayusculas`: el nombre en mayúsculas; `centrado`: cabecera centrada; `pildoras`: habilidades en píldoras;
#   `banda`: el perfil sobre una banda de color a sangre; `fecha_acento`: las fechas en el color de acento.
_BASE = {"fondo": None, "tinta": _TINTA, "gris": _GRIS, "linea": _LINEA, "fuente": "marca",
         "mayusculas": False, "centrado": False, "pildoras": False, "banda": False, "fecha_acento": False,
         "paleta": PALETA_CLARA}
DISENOS: dict[str, dict] = {
    "1": {**_BASE, "color": "grafito", "nombre": 24, "cuerpo": 10, "seccion": "linea", "margen": 22,
          "titulo": "Minimalista", "describe": "Negro y gris, con un filete fino. El de siempre."},
    "2": {**_BASE, "color": "cobalto", "nombre": 26, "cuerpo": 10, "seccion": "barra", "margen": 22,
          "titulo": "Clásico", "describe": "Nombre y títulos en color, con un filete marcado."},
    "3": {**_BASE, "color": "grafito", "nombre": 21, "cuerpo": 9.5, "seccion": "fondo", "margen": 18,
          "titulo": "Compacto", "describe": "Más denso, con los títulos sobre una banda suave."},
    "4": {**_BASE, "color": "crema", "nombre": 34, "cuerpo": 9.6, "seccion": "arriba", "margen": 18,
          "fondo": (22, 22, 22), "tinta": (239, 232, 218), "gris": (168, 162, 150), "linea": (75, 71, 64),
          "paleta": PALETA_OSCURA, "mayusculas": True, "pildoras": True,
          "titulo": "Oscuro", "describe": "Fondo negro, nombre enorme y habilidades en píldoras."},
    "5": {**_BASE, "color": "cobalto", "nombre": 36, "cuerpo": 9.6, "seccion": "cartel", "margen": 18,
          "fondo": (238, 234, 228), "mayusculas": True, "banda": True, "fecha_acento": True,
          "titulo": "Cartel", "describe": "Papel crema, un solo color y el perfil sobre una banda."},
    "6": {**_BASE, "color": "verdeazulado", "nombre": 24, "cuerpo": 10.5, "seccion": "lateral", "margen": 20,
          "fuente": "carlito", "centrado": True, "fecha_acento": True, "tinta": (51, 57, 63),
          "gris": (107, 114, 120), "titulo": "Centrado",
          "describe": "Cabecera centrada, títulos con barra lateral y fechas a la derecha."},
}
DISENO_POR_DEFECTO = "1"
# Lo guardado antes de los seis diseños (D-281): «clasico» era el de hoy (ahora el 1), «acento» el 2 y
# «compacto» el 3.
_ANTIGUOS = {"clasico": "1", "acento": "2", "compacto": "3"}


def elegir(pedido: str | None) -> str | None:
    """«2», «2:granate» o un id antiguo → su forma canónica («2:cobalto»), o None si no es de la paleta."""
    if not pedido:
        return None
    numero, _, color = pedido.partition(":")
    numero = _ANTIGUOS.get(numero, numero)
    d = DISENOS.get(numero)
    if d is None or (color and color not in d["paleta"]):
        return None
    return f"{numero}:{color or d['color']}"


def _tema(diseno: str | None) -> dict:
    """El diseño con su color de acento ya resuelto (`acento`, en RGB). Otra cosa cae al de fábrica."""
    fabrica = f"{DISENO_POR_DEFECTO}:{DISENOS[DISENO_POR_DEFECTO]['color']}"
    numero, color = (elegir(diseno) or fabrica).split(":")
    d = DISENOS[numero]
    return {**d, "numero": numero, "acento": _rgb(d["paleta"][color][1]), "color": color}


def paletas() -> dict:
    """Para el selector: cada diseño con su descripción, su color de fábrica y los colores posibles."""
    return {n: {"titulo": d["titulo"], "describe": d["describe"], "color": d["color"],
                "colores": [{"id": c, "nombre": v[0], "hex": v[1]} for c, v in d["paleta"].items()]}
            for n, d in DISENOS.items()}


def _limpio(texto: str) -> str:
    return _MARCAS.sub("", texto).strip()


def _es_fecha(parte: str) -> bool:
    """«2018-2020», «ene 2019 - actualidad», «2021»: solo años, meses y separadores."""
    resto = _MESES.sub("", parte)
    return bool(re.search(r"\b(19|20)\d{2}\b", resto)) and not re.search(r"[A-Za-zÁ-úñÑ]{2,}", resto) \
        and len(parte) <= 32


def _fuentes(pdf: FPDF, d: dict) -> tuple[str, str]:
    """Registra las fuentes del diseño y devuelve (familia del texto, familia de las etiquetas)."""
    carlito = [_FUENTES / n for n in ("Carlito-Regular.ttf", "Carlito-Bold.ttf")]
    if d["fuente"] == "carlito" and all(p.exists() for p in carlito):
        pdf.add_font("Texto", "", str(carlito[0]))
        pdf.add_font("Texto", "B", str(carlito[1]))
        return "Texto", "Texto"
    marca = [_FUENTES / n for n in ("FamiljenGrotesk-Regular.ttf", "FamiljenGrotesk-Bold.ttf",
                                    "DMMono-Regular.ttf", "DMMono-Medium.ttf")]
    if all(p.exists() for p in marca):
        pdf.add_font("Texto", "", str(marca[0]))
        pdf.add_font("Texto", "B", str(marca[1]))
        pdf.add_font("Etiqueta", "", str(marca[2]))
        pdf.add_font("Etiqueta", "B", str(marca[3]))   # «B» = el peso medio de DM Mono
        return "Texto", "Etiqueta"
    pdf.add_font("DejaVu", "", str(_FUENTES / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(_FUENTES / "DejaVuSans-Bold.ttf"))
    return "DejaVu", "DejaVu"


class _Hoja(FPDF):
    """Una hoja A4; con `fondo`, cada página nace pintada (el CV oscuro y el cartel)."""
    fondo: tuple[int, int, int] | None = None

    def header(self) -> None:
        if self.fondo:
            self.set_fill_color(*self.fondo)
            self.rect(0, 0, self.w, self.h, style="F")


_ESCALAS = (1.0, 0.97, 0.94, 0.91, 0.88)   # tamaños y espacios, de lo normal a lo más apretado
_MIN_LINEAS_ULTIMA = 3


def _lineas_de_la_ultima(contenido: bytes) -> tuple[int, int]:
    """(páginas, líneas de texto de la última)."""
    paginas = PdfReader(io.BytesIO(contenido)).pages
    texto = paginas[-1].extract_text() or ""
    return len(paginas), len([x for x in texto.splitlines() if x.strip()])


def generar_pdf(markdown: str, titulo: str, tipo: str = "cv", contacto: str | None = None,
                nombre: str | None = None, diseno: str = DISENO_POR_DEFECTO) -> bytes:
    """Compone el PDF; si deja una última página con menos de tres líneas, lo recompone más apretado.
    `contacto`: la línea de contacto (`Contacto.linea()`); `nombre`: el de la usuaria, para la carta y para un
    CV sin «# Nombre». `diseno`: «2» o «2:granate» (número y color de acento; ver `elegir`); otra cosa cae al
    de fábrica."""
    resultado = b""
    d = _tema(diseno)
    for escala in _ESCALAS:
        resultado = _componer(markdown, titulo, tipo, escala, contacto, nombre, d)
        paginas, lineas = _lineas_de_la_ultima(resultado)
        if paginas == 1 or lineas >= _MIN_LINEAS_ULTIMA:
            break
    return resultado


def _componer(markdown: str, titulo: str, tipo: str, k: float, contacto: str | None = None,
              nombre: str | None = None, d: dict | None = None) -> bytes:
    d = d or _tema(None)
    pdf = _Hoja(format="A4")
    pdf.fondo = d["fondo"]
    pdf.set_title(titulo)
    pdf.set_margins(d["margen"], 20, d["margen"])
    pdf.set_auto_page_break(True, margin=20)
    texto, etiqueta = _fuentes(pdf, d)
    pdf.add_page()
    ancho = pdf.w - pdf.l_margin - pdf.r_margin

    def escribir(contenido: str, familia: str, estilo: str, tamano: float, color=None,
                 interlineado: float = 1.45, sangria: float = 0, antes: float = 0, despues: float = 0,
                 alinear: str = "L") -> None:
        tamano, antes, despues = tamano * k, antes * k, despues * k
        pdf.set_font(familia, estilo, tamano)
        alto = tamano * 0.3528 * interlineado
        lineas = len(pdf.multi_cell(ancho - sangria, alto, contenido, align=alinear, dry_run=True,
                                    output="LINES"))
        queda = int((pdf.page_break_trigger - pdf.get_y() - antes) // alto)
        if lineas > 1 and queda < lineas and (queda < 2 or lineas - queda < 2):
            pdf.add_page()   # ni una línea suelta al pie ni la última sola en la página siguiente
            antes = 0
        pdf.ln(antes)
        pdf.set_text_color(*(color or d["tinta"]))
        pdf.set_x(pdf.l_margin + sangria)
        pdf.multi_cell(ancho - sangria, alto, contenido, align=alinear, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(despues)

    def reservar(alto_mm: float) -> bool:
        """Si no caben `alto_mm` en la página, abre otra; así un título nunca queda solo al pie."""
        if pdf.page_break_trigger - pdf.get_y() < alto_mm * k:
            pdf.add_page()
            return True
        return False

    if tipo == "carta":
        _carta(markdown, texto, escribir, contacto, nombre, d, pdf, ancho, k)
    else:
        _cv(markdown, pdf, ancho, texto, etiqueta, escribir, reservar, k, contacto, nombre, d)
    return bytes(pdf.output())


def _alinear(d: dict) -> str:
    return "C" if d["centrado"] else "L"


def _nombre_visible(nombre: str, d: dict) -> str:
    return nombre.upper() if d["mayusculas"] else nombre


def _carta(markdown: str, texto: str, escribir, contacto: str | None = None,
           nombre: str | None = None, d: dict | None = None, pdf: FPDF | None = None,
           ancho: float = 0, k: float = 1.0) -> None:
    """Párrafos: cada línea se respeta (saludo, despedida) y una línea en blanco abre un espacio mayor.
    Cabecera con nombre y contacto (si los hay) y el nombre al pie."""
    d = d or _tema(None)
    con_filete = d["seccion"] in ("barra", "fondo", "arriba", "lateral")
    if nombre:
        escribir(_nombre_visible(nombre, d), texto, "B", d["nombre"] * (0.8 if d["mayusculas"] else 2 / 3),
                 color=d["acento"], interlineado=1.2, despues=0.5, alinear=_alinear(d))
    if contacto:
        escribir(contacto, texto, "", 9.5, color=d["gris"], despues=2 if con_filete else 7,
                 alinear=_alinear(d))
    if pdf is not None and con_filete and (nombre or contacto):
        _filete(pdf, ancho, d, k)   # la papelería: el mismo filete del CV bajo la cabecera
        pdf.ln(5 * k)
    previa_en_blanco = False
    for linea in markdown.splitlines():
        if not linea.strip():
            previa_en_blanco = True
            continue
        m = _ENCABEZADO.match(linea) or _VINETA.match(linea)
        escribir(_limpio(m.group(m.lastindex) if m else linea), texto, "", d["cuerpo"] + 0.5,
                 interlineado=1.6, antes=3.5 if previa_en_blanco else 0)
        previa_en_blanco = False
    if nombre:
        escribir(nombre, texto, "B", d["cuerpo"] + 0.5, interlineado=1.6, antes=6)


_PERFIL = {"perfil", "resumen", "perfil profesional", "sobre mí", "sobre mi"}


def _cv(markdown: str, pdf: FPDF, ancho: float, texto: str, etiqueta: str, escribir, reservar,
        k: float, contacto: str | None = None, nombre: str | None = None, d: dict | None = None) -> None:
    d = d or _tema(None)
    cuerpo = d["cuerpo"]
    seccion = ""
    pendiente: list[str] = []   # habilidades e idiomas: todo en una línea (o en píldoras)
    nombre_visto = False
    titular_visto = False
    alinear = _alinear(d)

    def cabecera_nombre(contenido: str) -> None:
        escribir(_nombre_visible(contenido, d), texto, "B", d["nombre"], color=d["acento"], interlineado=1.2,
                 despues=1, alinear=alinear)

    lineas = markdown.splitlines()
    sin_nombre = not any((m := _ENCABEZADO.match(x)) and len(m.group(1)) == 1 for x in lineas)
    if sin_nombre and nombre:   # un CV sin «# Nombre»: el de la usuaria abre el documento (RF-13.13)
        cabecera_nombre(nombre)
        nombre_visto = True
    if contacto and sin_nombre:   # sin nombre en el Markdown, el contacto abre el documento
        escribir(contacto, texto, "", 9.5, color=d["gris"], despues=2, alinear=alinear)

    def volcar() -> None:
        if not pendiente:
            return
        if d["pildoras"] and seccion in _EN_UNA_LINEA and seccion == "habilidades":
            _pildoras(pdf, pendiente, texto, d, ancho, k)
        else:
            escribir(" · ".join(pendiente), texto, "", cuerpo, despues=1)
        pendiente.clear()

    i = 0
    while i < len(lineas):
        linea = lineas[i]
        i += 1
        if not linea.strip():
            continue
        if m := _ENCABEZADO.match(linea):
            volcar()
            contenido = _limpio(m.group(2))
            if len(m.group(1)) == 1 and not nombre_visto:
                nombre_visto = True
                cabecera_nombre(contenido)
                if contacto:   # RF-13.25: una línea de texto bajo el nombre
                    escribir(contacto, texto, "", 9.5, color=d["gris"], despues=1, alinear=alinear)
                continue
            seccion = contenido.casefold()
            if d["banda"] and seccion in _PERFIL:   # el perfil, sobre una banda de color a sangre
                resto = []
                while i < len(lineas) and not _ENCABEZADO.match(lineas[i]):
                    if lineas[i].strip():
                        resto.append(_limpio(lineas[i]))
                    i += 1
                _banda(pdf, contenido, " ".join(resto), texto, d, ancho, k, reservar)
                continue
            _titulo_seccion(pdf, contenido, texto, etiqueta, d, ancho, k, escribir, reservar)
            continue
        if seccion in _EN_UNA_LINEA:
            m = _VINETA.match(linea)
            trozos = re.split(r"\s·\s|,\s", _limpio(m.group(1) if m else linea))
            pendiente.extend(p for p in (x.strip() for x in trozos) if p)
            continue
        if nombre_visto and not seccion and not titular_visto:   # el titular, bajo el nombre
            titular_visto = True
            if d["seccion"] == "arriba":   # el oscuro lo pone en una píldora del color de acento
                _chip(pdf, _limpio(linea), texto, d, k)
            else:
                escribir(_limpio(linea), texto, "", 12, color=d["acento"] if d["centrado"] else d["gris"],
                         despues=1, alinear=alinear)
            continue
        if m := _VINETA.match(linea):
            escribir("–  " + _limpio(m.group(1)), texto, "", cuerpo, sangria=3, despues=0.6)
            continue
        entera = _NEGRITA_ENTERA.match(linea)
        partes = [p.strip() for p in _limpio(linea).split(" · ")]
        if entera or len(partes) > 1:   # «puesto · empresa · fechas»: negrita y fechas a la derecha
            fecha = partes.pop() if len(partes) > 1 and _es_fecha(partes[-1]) else ""
            reservar(22)   # la cabecera de un puesto no se queda sola sin sus primeras viñetas
            _cabecera(pdf, ancho, " · ".join(partes), fecha, texto, etiqueta, k, d)
        else:
            escribir(_limpio(linea), texto, "", cuerpo, despues=1.2)
    volcar()


def _titulo_seccion(pdf: FPDF, contenido: str, texto: str, etiqueta: str, d: dict, ancho: float, k: float,
                    escribir, reservar) -> None:
    """El título de una sección, con la marca de su diseño."""
    if not reservar(32):   # el título y al menos dos líneas de lo que sigue
        pdf.ln(5 * k)
    marca = d["seccion"]
    if marca == "fondo":   # banda suave tras el título (texto real encima)
        pdf.set_fill_color(*_BANDA)
        pdf.rect(pdf.l_margin, pdf.get_y() - 0.4, ancho, 5.6 * k, style="F")
    elif marca == "arriba":   # el oscuro: filete sobre el título
        _filete(pdf, ancho, d, k)
        pdf.ln(3 * k)
    if marca == "arriba":
        escribir(contenido, texto, "B", 13, color=d["acento"], interlineado=1.2, despues=0.8)
    elif marca == "cartel":
        escribir(contenido.upper(), texto, "B", 12, color=d["acento"], interlineado=1.2, despues=0.8)
    elif marca == "lateral":   # el centrado: barra lateral del color de acento junto al título
        y = pdf.get_y()
        pdf.set_fill_color(*d["acento"])
        pdf.rect(pdf.l_margin, y, 0.7, 4.6 * k, style="F")
        escribir(contenido.upper(), texto, "B", 10.5, color=d["acento"], interlineado=1.2, sangria=2.6,
                 despues=0.8)
    else:
        escribir(contenido.upper(), etiqueta, "B", 8.5, color=d["acento"], interlineado=1.2, despues=0.6)
        if marca != "fondo":
            _filete(pdf, ancho, d, k)
    pdf.ln(2.2 * k)


def _banda(pdf: FPDF, titulo: str, parrafo: str, texto: str, d: dict, ancho: float, k: float,
           reservar) -> None:
    """El perfil del cartel: una banda del color de acento a sangre, con el texto en blanco encima."""
    pdf.set_font(texto, "", 10.5 * k)
    alto_p = 10.5 * k * 0.3528 * 1.5
    lineas = len(pdf.multi_cell(ancho, alto_p, parrafo, dry_run=True, output="LINES")) if parrafo else 0
    alto = 6 * k + 12 * k * 0.3528 * 1.2 + 1.5 * k + lineas * alto_p + 6 * k
    reservar(alto + 8)
    pdf.ln(3 * k)
    y = pdf.get_y()
    pdf.set_fill_color(*d["acento"])
    pdf.rect(0, y, pdf.w, alto, style="F")
    pdf.set_y(y + 6 * k)
    pdf.set_font(texto, "B", 12 * k)
    pdf.set_text_color(255, 255, 255)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(ancho, 12 * k * 0.3528 * 1.2, titulo.upper(), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5 * k)
    if parrafo:
        pdf.set_font(texto, "", 10.5 * k)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(ancho, alto_p, parrafo, new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(y + alto + 4 * k)


def _chip(pdf: FPDF, contenido: str, texto: str, d: dict, k: float) -> None:
    """El titular del oscuro, en una píldora del color de acento con el texto del color del fondo."""
    pdf.set_font(texto, "B", 10.5 * k)
    ancho = pdf.get_string_width(contenido) + 9
    y = pdf.get_y()
    pdf.set_fill_color(*d["acento"])
    pdf.rect(pdf.l_margin, y, ancho, 6.2 * k, style="F", round_corners=True, corner_radius=3.1 * k)
    pdf.set_text_color(*d["fondo"])
    pdf.set_xy(pdf.l_margin, y)
    pdf.cell(ancho, 6.2 * k, contenido, align="C")
    pdf.set_y(y + 6.2 * k + 1.5)


def _pildoras(pdf: FPDF, elementos: list[str], texto: str, d: dict, ancho: float, k: float) -> None:
    """Las habilidades del oscuro, cada una en una píldora con borde del color de acento (texto real)."""
    pdf.set_font(texto, "", 9 * k)
    alto, hueco = 6 * k, 2
    x, y = pdf.l_margin, pdf.get_y()
    pdf.set_draw_color(*d["acento"])
    pdf.set_line_width(0.25)
    pdf.set_text_color(*d["tinta"])
    for e in elementos:
        w = pdf.get_string_width(e) + 7
        if x + w > pdf.l_margin + ancho:
            x, y = pdf.l_margin, y + alto + hueco
        pdf.rect(x, y, w, alto, style="D", round_corners=True, corner_radius=alto / 2)
        pdf.set_xy(x, y)
        pdf.cell(w, alto, e, align="C")
        x += w + hueco
    pdf.set_y(y + alto + 2)


def _filete(pdf: FPDF, ancho: float, d: dict, k: float = 1.0) -> None:
    """El filete bajo un título de sección o bajo la cabecera de la carta, según el diseño."""
    y = pdf.get_y()
    marcado = d["seccion"] == "barra"
    pdf.set_draw_color(*(d["acento"] if marcado else d["linea"]))
    pdf.set_line_width(0.6 if marcado else 0.2)
    pdf.line(pdf.l_margin, y, pdf.l_margin + ancho, y)


def _cabecera(pdf: FPDF, ancho: float, izquierda: str, fecha: str, texto: str, etiqueta: str,
              k: float = 1.0, d: dict | None = None) -> None:
    d = d or _tema(None)
    pdf.ln(1.8 * k)
    y0 = pdf.get_y()
    pdf.set_font(etiqueta, "B" if d["fecha_acento"] else "", 8.5 * k)
    ancho_fecha = pdf.get_string_width(fecha) + 1 if fecha else 0
    pdf.set_font(texto, "B", 10.5 * k)
    pdf.set_text_color(*d["tinta"])
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(ancho - ancho_fecha - 3, 5 * k, izquierda, new_x="LMARGIN", new_y="NEXT")
    y1 = pdf.get_y()
    if fecha:
        pdf.set_font(etiqueta, "B" if d["fecha_acento"] else "", 8.5 * k)
        pdf.set_text_color(*(d["acento"] if d["fecha_acento"] else d["gris"]))
        pdf.set_xy(pdf.l_margin + ancho - ancho_fecha, y0)
        pdf.cell(ancho_fecha, 5 * k, fecha, align="R")
        pdf.set_y(y1)
    pdf.ln(0.6)
