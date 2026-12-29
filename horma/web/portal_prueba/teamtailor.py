"""La copia del formulario de Teamtailor (spec 011, RF-11.37d y 11.38). Los nombres internos, tipos,
orden y formatos son los que se anotaron de una vacante real (RF-11.37c); los textos, la marca y la empresa,
inventados. Como en el original, cada archivo se sube al elegirlo y el formulario solo lleva su dirección. Las
variantes son las del portal de mentira (RF-11.16) y solo existe en modo prueba."""
from html import escape

from horma.web.portal_prueba import VARIANTES

AVISO = "Copia de prueba: la empresa y los textos son inventados y nada sale de Horma."
FORMATOS = ".doc,.docx,.pptx,.pdf,.pages,.txt,.rtf"
_RESPUESTA = "candidate[answers_attributes]"
_TURNOS = ("Mañana", "Tarde", "Noche", "Fin de semana", "Festivos", "Rotativo")


def _si_no(numero: int, pregunta: str) -> str:
    nombre = f"{_RESPUESTA}[{numero}][boolean]"
    opciones = "".join(f'<label><input type="radio" name="{nombre}" value="{v}"> {t}</label>'
                       for v, t in (("true", "Sí"), ("false", "No")))
    return f"<fieldset><legend>{pregunta}</legend>{opciones}</fieldset>"


def _texto(nombre: str, id_: str, etiqueta: str, tipo: str = "text", extra: str = "") -> str:
    return (f'<p><label for="{id_}">{etiqueta}</label>'
            f'<input id="{id_}" name="{nombre}" type="{tipo}"{extra}></p>')


def _casilla(nombre: str, id_: str, texto: str, extra: str = "") -> str:
    return (f'<p><label><input type="checkbox" id="{id_}" name="{nombre}" value="1"{extra}> '
            f"{texto}</label></p>")


def _archivo(id_: str, destino: str, nombre: str, etiqueta: str, extra: str) -> str:
    return (f'<p><label for="{id_}">{etiqueta}</label>'
            f'<input type="file" id="{id_}" data-destino="{destino}"{extra}>'
            f'<input type="text" id="{destino}" name="{nombre}" hidden></p>')


def _campos() -> str:
    nombre = f"{_RESPUESTA}[103][choices][]"
    turnos = "".join(f'<label><input type="checkbox" name="{nombre}" value="{i}"> {t}</label>'
                     for i, t in enumerate(_TURNOS, 1))
    return "".join((
        _si_no(101, "¿Puedes trabajar los fines de semana?"),
        _si_no(102, "¿Tienes permiso de trabajo en España?"),
        f"<fieldset><legend>¿Qué turnos te interesan?</legend>{turnos}</fieldset>",
        f'<p><label for="motivo">¿Por qué quieres trabajar aquí?</label><textarea id="motivo" '
        f'name="{_RESPUESTA}[104][text]"></textarea></p>',
        _texto("candidate[first_name]", "candidate_first_name", "Nombre"),
        _texto("candidate[last_name]", "candidate_last_name", "Apellidos"),
        _texto("candidate[email]", "candidate_email", "Correo electrónico", "email"),
        '<p><input type="search" id="iti-101__search-input" aria-label="Buscar país">'
        '<label for="candidate_phone">Teléfono</label>'
        '<input id="candidate_phone" name="candidate[phone]" type="tel"></p>',
        _texto("candidate[location][query]", "candidate_location", "Ubicación"),
        _archivo("candidate_resume_remote_url", "resume_url", "candidate[resume_remote_url]",
                 "Currículum (CV)", f' accept="{FORMATOS}" required'),
        _archivo("candidate_file_remote_url", "file_url", "candidate[file_remote_url]", "Otros archivos",
                 " multiple"),
        '<p><label for="cover_letter">Carta de presentación</label><textarea id="cover_letter" '
        'name="candidate[job_applications_attributes][101][cover_letter]"></textarea></p>',
        _casilla("candidate[consent_given]", "consent_given",
                 'He leído y acepto la <a href="/_portal-prueba/politica">política de privacidad</a>'),
        _casilla("candidate[consent_given_future_jobs]", "consent_future",
                 "Quiero que guardéis mis datos para futuras vacantes"),
        _casilla("candidate[consent_given_sms]", "consent_sms", "Quiero recibir avisos por SMS"),
    ))


_EXTRA = {
    "pregunta": ('<p><label for="extra">¿Cuántos kilómetros podrías desplazarte cada día? *</label>'
                 f'<textarea id="extra" name="{_RESPUESTA}[105][text]" required></textarea></p>'),
    "consentimiento": _casilla("candidate[consent_given_marketing]", "extra",
                               "Consiento que me enviéis comunicaciones comerciales *", " required"),
    "declaracion": _casilla("candidate[declaracion]", "extra",
                            "He revisado personalmente esta candidatura *", " required"),
    "dato": _texto(f"{_RESPUESTA}[105][text]", "extra", "Nacionalidad *", extra=" required"),
    "captcha": '<div class="g-recaptcha" data-sitekey="de-mentira"></div>',
}


def _documento(titulo: str, cuerpo: str) -> str:
    return (f'<!doctype html><html lang="es"><meta charset="utf-8"><title>Copia de prueba</title>'
            f"<p><strong>{AVISO}</strong></p><h1>{titulo}</h1>{cuerpo}</html>")


def pagina(variante: str) -> str:
    """KeyError si la variante no existe."""
    if variante not in VARIANTES:
        raise KeyError(variante)
    return _documento(f"Talleres Inventados: camarero de sala ({escape(variante)})",
                      f'<form method="post">{_campos()}{_EXTRA.get(variante, "")}<button>Enviar candidatura'
                      '</button></form><script src="subida.js" defer></script>')


def gracias(campos: list[str]) -> str:
    """Solo qué campos llegaron, no sus valores: la captura no debe repetir un dato."""
    filas = "".join(f"<li>{escape(c)}</li>" for c in campos)
    return _documento("Gracias, hemos recibido tu candidatura", f"<ul>{filas}</ul>")


def incompleta() -> str:
    return _documento("Revisa el formulario", "<p>Falta el CV o aceptar la política de privacidad.</p>")


# La CSP de Horma no deja guiones dentro de la página: se sirve aparte.
SUBIDA_JS = """'use strict';
for (const selector of document.querySelectorAll('input[type=file][data-destino]')) {
  selector.addEventListener('change', async () => {
    const destino = document.getElementById(selector.dataset.destino);
    destino.value = '';
    const direcciones = [];
    for (const archivo of selector.files) {
      const datos = new FormData();
      datos.append('archivo', archivo);
      const respuesta = await fetch('subir', { method: 'POST', body: datos });
      if (!respuesta.ok) return;
      direcciones.push((await respuesta.json()).url);
    }
    destino.value = direcciones.join(' ');
  });
}
"""
