"""Lectura del PDF antes de entregarlo (RF-13.13, RF-13.20, S10): un PDF que los programas de selección leen
mal no se aprueba ni se descarga. Es un fallo de Horma, no de la usuaria: se le explica y salta la alerta."""
import logging

from sqlalchemy import Engine

from horma.schemas.contacto import Contacto
from horma.tools.leer_pdf import Fallo, fallos_graves, leer_pdf
from horma.web import alertas

log = logging.getLogger("horma.pdf")


class PdfIlegible(Exception):
    """El PDF se lee mal; `motivo` va en llano para la usuaria."""

    def __init__(self, fallos: list[Fallo]):
        self.fallos = fallos
        self.motivo = ("No hemos podido preparar un PDF que los programas de selección lean bien "
                       f"({'; '.join(f.mensaje for f in fallos)}) Ya hemos avisado a la administradora: "
                       "es un fallo de Horma, no tuyo.")
        super().__init__(self.motivo)


def exigir_legible(engine: Engine, pdf: bytes, markdown: str, contacto: Contacto, nombre: str | None,
                   tipo: str = "cv") -> list[Fallo]:
    """Devuelve los fallos que no frenan (el aviso del teléfono, por ejemplo); con uno grave, avisa y lanza
    `PdfIlegible`."""
    fallos = leer_pdf(pdf, markdown, contacto, nombre, tipo)
    if graves := fallos_graves(fallos):
        log.warning("PDF ilegible (%s): %s", tipo, ",".join(f.clave for f in graves))
        try:
            alertas.avisar_pdf(engine, [f.clave for f in graves])
        except Exception as e:  # noqa: BLE001 - la alerta no debe tapar la respuesta a la usuaria
            log.error("No se pudo crear la alerta de PDF ilegible (%s)", type(e).__name__)
        raise PdfIlegible(graves)
    return fallos
