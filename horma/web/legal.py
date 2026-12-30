"""Textos legales (spec 015, RF-15.21 y RF-15.22): versión de la política y datos de la responsable.

La versión sube cuando cambia la política; cada usuaria ve lo que cambia antes de seguir. Los datos de la
responsable salen de los ajustes del servidor, nunca del código."""
from horma import config

POLITICA = {
    "version": "2026-12-30",
    "fecha": "30 de diciembre de 2026",
    "cambios": "Explica las alertas de empleo que reenvíes a tu dirección de Horma, el correo con tus "
               "ofertas, que la IA lee la respuesta de una empresa para decirte qué contesta, cuánto "
               "conserva Anthropic lo que le enviamos y que, con un pase, comparamos las ofertas nuevas "
               "aunque no entres.",
}

# «Avísame» (spec 021, RF-21.50): lo que se enseña junto a la casilla y la versión que se guarda al confirmar.
AVISAME = {
    "version": "2026-12-23",
    "texto": "Quiero que Horma me escriba una vez, cuando se pueda comprar. He leído la política de "
             "privacidad.",
}

# Condiciones de uso (spec 019, RF-19.20 a 19.22). Con el cobro encendido llevan la parte del pago y son otra
# versión, así que quien ya las vio las vuelve a ver al entrar.
CONDICIONES = {
    "version": "2026-12-23",
    "fecha": "23 de diciembre de 2026",
    "cambios": "Son nuevas: qué es Horma y qué no, cómo redacta con IA, qué da cada plan y cómo reclamar.",
}
CONDICIONES_CON_PAGO = {
    "version": "2026-12-23-pago-2",
    "fecha": "23 de diciembre de 2026",
    "cambios": "Ya se puede comprar: precios, factura y cómo desistir en 14 días.",
}


def condiciones(con_pago: bool) -> dict:
    return CONDICIONES_CON_PAGO if con_pago else CONDICIONES


# Texto del aviso del dictado en la nube (spec 016, RF-16.22): cambia si cambia el texto.
VERSION_DICTADO_NUBE = "2026-12-09"
CONSENTIMIENTOS = {"dictado_nube": VERSION_DICTADO_NUBE}

# El archivo original de sus documentos (spec 015, RF-15.37): se da al pulsar «Guardar el original» en la
# pregunta, con este texto, que se guarda tal cual. No está en `CONSENTIMIENTOS`: solo se da al guardar uno.
VERSION_CV_ORIGINAL = "2026-12-12"
TEXTO_CV_ORIGINAL = (
    "¿Guardamos tu archivo original? Irá cifrado, para que puedas verlo y descargarlo aquí. Puede llevar "
    "datos delicados (salud, discapacidad, creencias, una foto…): si pulsas «Guardar el original», "
    "consientes que los guardemos con él. Puedes borrarlo cuando quieras."
)
TEXTO_CV_ORIGINAL_VARIOS = (  # el mismo, cuando sube varios documentos a la vez
    "¿Guardamos tus archivos originales? Irán cifrados, para que puedas verlos y descargarlos aquí. Pueden "
    "llevar datos delicados (salud, discapacidad, creencias, una foto…): si pulsas «Guardar los originales», "
    "consientes que los guardemos con ellos. Puedes borrarlos cuando quieras."
)

# El correo con tus ofertas nuevas (spec 015, RF-15.29): se da al encenderlo en «Cuenta», con la frecuencia
# que elige, y se guarda tal cual. No está en `CONSENTIMIENTOS`: la ruta general no sabe la frecuencia.
VERSION_CORREO_OFERTAS = "2026-12-29"
FRECUENCIAS_CORREO_OFERTAS = {"semanal": "cada semana", "diario": "cada día"}


def texto_correo_ofertas(frecuencia: str) -> str:
    return ('Te enviamos por correo tus ofertas nuevas que cumplen «Qué buscas», '
            f"{FRECUENCIAS_CORREO_OFERTAS[frecuencia]}, a tu correo de contacto. "
            "Puedes darte de baja en un toque desde cada correo o aquí.")


# El envío (spec 011, RF-11.2c y 11.2d): ella ve estos textos y se guardan tal cual con su consentimiento.
VERSION_ENVIO = "2026-12-09"
TEXTOS_ENVIO = {
    "envio": (
        "Horma está en modo de prueba: no se envía nada a ninguna empresa.",
        "Un envío no se puede deshacer.",
        "La empresa verá una dirección de Horma, no la tuya.",
        "Lo que escriban al correo de tu CV no lo ve Horma.",
        "Si Horma deja de funcionar o pierde el dominio, se pierden las respuestas de candidaturas antiguas.",
        "Autorizas a Horma a marcar por ti las casillas que solo confirman que has leído un aviso, como la "
        "política de privacidad de la empresa. Los consentimientos y las declaraciones sobre ti te los "
        "preguntará.",
    ),
    "guardar_datos_envio": (
        "Horma guardará cifrados tu nacionalidad, tu fecha de nacimiento y tu tipo de permiso para no "
        "volver a pedírtelos. Nunca llegan al modelo. Si lo apagas, se borran en el acto.",
    ),
    "permiso_trabajo": (
        "Horma guardará en qué países puedes trabajar y en cuáles necesitas patrocinio, solo para rellenar "
        "los formularios. Nunca se deduce, no llega al modelo ni cuenta en tu compatibilidad.",
    ),
}


def datos(con_pago: bool = False) -> dict:
    a = config.ajustes()
    return {
        "responsable": {"nombre": a.horma_responsable_nombre, "nif": a.horma_responsable_nif,
                        "domicilio": a.horma_responsable_domicilio, "correo": a.horma_responsable_correo},
        "politica": POLITICA,
        "condiciones": condiciones(con_pago),
    }

# El nombre real de una entidad en su CV (spec 015, RF-15.48): solo con «Que salga el nombre», con este texto.
VERSION_NOMBRE_ENTIDAD = "2026-12-22"
TEXTO_NOMBRE_ENTIDAD = (
    "Este nombre puede revelar un dato delicado (creencias, salud, orientación sexual, ideas políticas, "
    "sindicato u origen). Si pulsas «Que salga el nombre», consientes que Horma lo guarde, cifrado, y lo "
    "ponga en los CV y cartas que descargues o envíes. La IA no lo ve. Puedes quitarlo cuando quieras; "
    "lo que ya hayas descargado o enviado no cambia."
)
