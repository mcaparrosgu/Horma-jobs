"""El PDF adjunto a la confirmación de compra (spec 019, RF-19.10): lo legal, en soporte duradero. Texto real,
sin imágenes; `fpdf2` y las fuentes de la marca, que ya están en el proyecto. Devuelve bytes: no toca el disco
salvo para leer las fuentes."""
from pathlib import Path

from fpdf import FPDF

_FUENTES = Path(__file__).resolve().parent.parent / "assets" / "fuentes"
_TINTA = (20, 20, 20)
_GRIS = (95, 95, 95)

# Bloques: `("h", texto)` un título; `("p", texto)` un párrafo; `("li", texto)` una viñeta; `("salto", "")`
# página nueva (el modelo de formulario va en la suya, para poder imprimirlo).
Bloque = tuple[str, str]


def _fuente(pdf: FPDF) -> str:
    marca = [_FUENTES / n for n in ("FamiljenGrotesk-Regular.ttf", "FamiljenGrotesk-Bold.ttf")]
    if all(p.exists() for p in marca):
        pdf.add_font("Texto", "", str(marca[0]))
        pdf.add_font("Texto", "B", str(marca[1]))
        return "Texto"
    pdf.add_font("DejaVu", "", str(_FUENTES / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(_FUENTES / "DejaVuSans-Bold.ttf"))
    return "DejaVu"


def documento(titulo: str, bloques: list[Bloque]) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_margins(20, 20, 20)
    pdf.set_auto_page_break(True, 20)
    pdf.set_title(titulo)
    pdf.set_author("Horma")
    familia = _fuente(pdf)
    pdf.add_page()
    pdf.set_text_color(*_TINTA)
    pdf.set_font(familia, "B", 18)
    pdf.multi_cell(0, 9, titulo, new_x="LMARGIN", new_y="NEXT")
    for tipo, texto in bloques:
        if tipo == "salto":
            pdf.add_page()
            continue
        if tipo == "h":
            pdf.ln(4)
            pdf.set_font(familia, "B", 12)
            pdf.multi_cell(0, 6.5, texto, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
            continue
        pdf.set_font(familia, "", 10)
        pdf.set_text_color(*(_GRIS if tipo == "nota" else _TINTA))
        if tipo == "li":
            pdf.set_x(pdf.l_margin + 4)
            pdf.multi_cell(0, 5.2, f"•  {texto}", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.multi_cell(0, 5.2, texto, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*_TINTA)
        pdf.ln(1.2)
    return bytes(pdf.output())
