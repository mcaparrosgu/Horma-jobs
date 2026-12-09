"""El portal de mentira (spec 011, RF-11.16): formularios inventados con una variante por cada caso que el
envío tiene que resolver. Solo existe en modo prueba."""
from html import escape

VARIANTES = ("normal", "pregunta", "consentimiento", "declaracion", "dato", "captcha", "fallo_antes",
             "fallo_despues")

_BASE = (
    ('<label for="nombre">Nombre y apellidos *</label><input id="nombre" name="nombre" type="text" '
     'required>'),
    ('<label for="correo">Correo electrónico *</label><input id="correo" name="correo" type="email" '
     'required>'),
    '<label for="telefono">Teléfono</label><input id="telefono" name="telefono" type="tel">',
    '<label for="cv">Tu CV *</label><input id="cv" name="cv" type="file" required>',
    '<label for="carta">Carta de presentación</label><input id="carta" name="carta" type="file">',
    ('<input id="privacidad" name="privacidad" type="checkbox" required><label for="privacidad">He leído la '
     '<a href="/_portal-prueba/politica">política de privacidad</a> *</label>'),
)
_EXTRA = {
    "pregunta": ('<label for="pregunta">¿Cuántos kilómetros podrías desplazarte cada día? *</label>'
                 '<input id="pregunta" name="pregunta" type="text" required>'),
    "consentimiento": ('<input id="boletin" name="boletin" type="checkbox" required><label for="boletin">'
                       'Consiento que me enviéis comunicaciones comerciales *</label>'),
    "declaracion": ('<input id="revisado" name="revisado" type="checkbox" required><label for="revisado">'
                    'He revisado personalmente esta candidatura *</label>'),
    "dato": ('<label for="nacionalidad">Nacionalidad *</label><input id="nacionalidad" name="nacionalidad" '
             'type="text" required>'),
    "captcha": '<div class="g-recaptcha" data-sitekey="de-mentira"></div>',
}


def pagina(variante: str) -> str:
    """KeyError si la variante no existe."""
    if variante not in VARIANTES:
        raise KeyError(variante)
    campos = "".join(f"<p>{c}</p>" for c in (*_BASE, _EXTRA.get(variante, "")) if c)
    return ('<!doctype html><html lang="es"><meta charset="utf-8"><title>Portal de mentira</title>'
            f'<h1>Portal de mentira ({escape(variante)})</h1><form method="post" '
            f'enctype="multipart/form-data">{campos}<button>Enviar candidatura</button></form></html>')


def gracias(campos: list[str], ficheros: list[str]) -> str:
    """Solo qué campos llegaron, no sus valores: la captura se guarda y no debe repetir un dato cifrado."""
    filas = "".join(f"<li>{escape(c)}</li>" for c in campos)
    adjuntos = ", ".join(escape(f) for f in ficheros) or "ninguno"
    return ('<!doctype html><html lang="es"><meta charset="utf-8"><title>Gracias</title><h1>Gracias, hemos '
            f'recibido tu candidatura</h1><p>Prueba: no ha salido de Horma.</p><ul>{filas}</ul>'
            f'<p>Archivos: {adjuntos}</p></html>')
