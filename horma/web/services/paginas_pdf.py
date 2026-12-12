"""Páginas de un PDF como imagen, para verlo en el móvil, donde el navegador no pinta un PDF (RF-2.1c)."""
import io

import pypdfium2

from horma.tools.texto_invisible import CERROJO as _CERROJO

MAX_PAGINAS = 20
ANCHO_PX = 1000   # nítida a 390 px en pantallas densas sin pesar demasiado


def contar(pdf: bytes) -> int:
    with _CERROJO:
        documento = pypdfium2.PdfDocument(pdf)
        try:
            return min(len(documento), MAX_PAGINAS)
        finally:
            documento.close()


def png(pdf: bytes, numero: int) -> bytes | None:
    """La página `numero` (desde 1), o None si no existe."""
    with _CERROJO:
        documento = pypdfium2.PdfDocument(pdf)
        try:
            if not 1 <= numero <= min(len(documento), MAX_PAGINAS):
                return None
            pagina = documento[numero - 1]
            imagen = pagina.render(scale=ANCHO_PX / pagina.get_width()).to_pil()
        finally:
            documento.close()
    salida = io.BytesIO()
    imagen.save(salida, "PNG", optimize=True)
    return salida.getvalue()
