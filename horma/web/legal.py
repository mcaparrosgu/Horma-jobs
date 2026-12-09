"""Textos legales (spec 015, RF-15.21 y RF-15.22): versión de la política y datos de la responsable.

La versión sube cuando cambia la política; cada usuaria ve lo que cambia antes de seguir. Los datos de la
responsable salen de los ajustes del servidor, nunca del código."""
from horma import config

POLITICA = {
    "version": "2026-12-09",
    "fecha": "9 de diciembre de 2026",
    "cambios": "Explica «Tu entrevista» (qué se guarda, para qué y hasta cuándo) y el dictado por voz.",
}

# Texto del aviso del dictado en la nube (spec 016, RF-16.22): cambia si cambia el texto.
VERSION_DICTADO_NUBE = "2026-12-09"
CONSENTIMIENTOS = {"dictado_nube": VERSION_DICTADO_NUBE}


def datos() -> dict:
    a = config.ajustes()
    return {
        "responsable": {"nombre": a.horma_responsable_nombre, "nif": a.horma_responsable_nif,
                        "domicilio": a.horma_responsable_domicilio, "correo": a.horma_responsable_correo},
        "politica": POLITICA,
    }
