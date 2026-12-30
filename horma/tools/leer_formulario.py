"""Los adaptadores de formulario (spec 011, RF-11.6 y 11.39): solo código. Las etiquetas son contenido no
fiable (RT-07): aquí solo se copian."""
import re
from html.parser import HTMLParser

from horma.schemas.envio import Campo, Formulario

_TIPOS = {"text": "texto", "email": "correo", "tel": "telefono", "date": "fecha", "file": "archivo",
          "checkbox": "casilla"}
_CAPTCHAS = ("g-recaptcha", "h-captcha", "cf-turnstile")


class _Lector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.campos: list[dict] = []
        self.etiquetas: dict[str, str] = {}
        self.enlaces: dict[str, str] = {}
        self.captcha = False
        self._etiqueta: str | None = None   # el `for` de la etiqueta abierta
        self._opcion = False
        self._select: dict | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if any(c in (a.get("class") or "") for c in _CAPTCHAS):
            self.captcha = True
        if tag == "label":
            self._etiqueta = a.get("for") or ""
        elif tag == "a" and self._etiqueta and a.get("href"):
            self.enlaces[self._etiqueta] = a["href"]
        elif tag in ("input", "textarea", "select"):
            tipo = {"textarea": "texto_largo", "select": "seleccion"}.get(tag) or _TIPOS.get(
                a.get("type") or "text")
            if tipo and a.get("id"):
                campo = {"id": a["id"], "tipo": tipo, "obligatorio": "required" in a, "opciones": []}
                self.campos.append(campo)
                self._select = campo if tag == "select" else None
        elif tag == "option" and self._select is not None and a.get("value") != "":
            self._opcion = True
            self._select["opciones"].append("")

    def handle_endtag(self, tag):
        if tag == "label":
            self._etiqueta = None
        elif tag == "option":
            self._opcion = False
        elif tag == "select":
            self._select = None

    def handle_data(self, data):
        if self._opcion:
            self._select["opciones"][-1] += data.strip()
        elif self._etiqueta:
            self.etiquetas[self._etiqueta] = self.etiquetas.get(self._etiqueta, "") + data


# Teamtailor: nombre interno → (campo fijo, obligatorio; None: lo que diga la página). La página real no marca
# como obligatorios el nombre, los apellidos, el correo ni la privacidad, y sin ellos no hay candidatura.
_FIJOS = (
    (r"candidate\[first_name\]", "nombre_pila", True),
    (r"candidate\[last_name\]", "apellidos", True),
    (r"candidate\[email\]", "correo", True),
    (r"candidate\[phone\]", "telefono", None),
    (r"candidate\[location\]\[query\]", "ciudad", None),
    (r"candidate_resume_remote_url", "cv", True),
    (r"candidate_file_remote_url", "carta", None),
    (r"candidate\[job_applications_attributes\]\[\d+\]\[cover_letter\]", "carta_texto", None),
    (r"candidate\[consent_given\]", None, True),
)
# Los rellena la subida de cada archivo y el buscador de prefijo del teléfono: no son de la candidatura.
_APARTE = re.compile(r"candidate\[(?:resume|file)_remote_url\]|iti-.*")
_NO_SON_CAMPOS = {"hidden", "submit", "button", "reset", "image", "search"}


class _LectorTeamtailor(HTMLParser):
    """Un campo por nombre interno (o `id`, si no tiene): los botones de opción y las casillas que comparten
    nombre son uno solo, con la pregunta de su `<legend>`."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.controles: list[dict] = []
        self.por_id: dict[str, dict] = {}   # las etiquetas con `for`
        self.captcha = False
        self._etiqueta: dict | None = None   # la etiqueta abierta
        self._grupo: dict | None = None      # el `fieldset` abierto
        self._en_leyenda = self._en_opcion = False
        self._select: dict | None = None

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if "data-sitekey" in a or any(c in a.get("class", "") for c in _CAPTCHAS):
            self.captcha = True
        if tag == "fieldset":
            self._grupo = {"texto": ""}
        elif tag == "legend":
            self._en_leyenda = True
        elif tag == "label":
            self._etiqueta = {"texto": "", "enlace": None}
            if a.get("for"):
                self.por_id[a["for"]] = self._etiqueta
        elif tag == "a" and self._etiqueta is not None and a.get("href"):
            self._etiqueta["enlace"] = a["href"]
        elif tag == "option" and self._select is not None and a.get("value") != "":
            self._en_opcion = True
            self._select["opciones"].append("")
        elif tag in ("input", "textarea", "select"):
            self._control(tag, a)

    def _control(self, tag: str, a: dict) -> None:
        html = (a.get("type") or "text").lower() if tag == "input" else tag
        clave = a.get("name") or a.get("id")
        if html in _NO_SON_CAMPOS or not clave or _APARTE.fullmatch(clave):
            return
        control = {"clave": clave, "id": a.get("id"), "html": html, "envuelta": self._etiqueta,
                   "grupo": self._grupo, "obligatorio": "required" in a or a.get("aria-required") == "true",
                   "opciones": []}
        self.controles.append(control)
        if tag == "select":
            self._select = control

    def handle_endtag(self, tag):
        if tag == "fieldset":
            self._grupo = None
        elif tag == "legend":
            self._en_leyenda = False
        elif tag == "label":
            self._etiqueta = None
        elif tag == "option":
            self._en_opcion = False
        elif tag == "select":
            self._select = None

    def handle_data(self, data):
        if self._en_opcion:
            self._select["opciones"][-1] += data.strip()
        elif self._en_leyenda and self._grupo is not None:
            self._grupo["texto"] += data
        elif self._etiqueta is not None:
            self._etiqueta["texto"] += data


_TIPOS_TEAMTAILOR = {**_TIPOS, "number": "texto", "url": "texto", "textarea": "texto_largo",
                     "select": "seleccion", "radio": "seleccion"}


def _limpio(texto: str) -> str:
    return " ".join(texto.split())[:1000]


def _leer_teamtailor(html: str) -> Formulario:
    lector = _LectorTeamtailor()
    lector.feed(html)
    grupos: dict[str, list[dict]] = {}
    for control in lector.controles:
        grupos.setdefault(control["clave"], []).append(control)
    campos, sin_soporte = [], False
    for clave, controles in grupos.items():
        uno = controles[0]
        obligatorio = any(c["obligatorio"] for c in controles)
        etiquetas = [c["envuelta"] or lector.por_id.get(c["id"]) or {"texto": "", "enlace": None}
                     for c in controles]
        varios = uno["html"] == "radio" or (uno["html"] == "checkbox" and len(controles) > 1)
        tipo = "seleccion" if varios else _TIPOS_TEAMTAILOR.get(uno["html"])
        if tipo is None:   # una contraseña es pedir cuenta (RF-11.14b)
            sin_soporte = sin_soporte or obligatorio or uno["html"] == "password"
            continue
        fijo, forzado = next(((f, o) for patron, f, o in _FIJOS if re.fullmatch(patron, clave)),
                             (None, None))
        pregunta = uno["grupo"]["texto"] if varios and uno["grupo"] else etiquetas[0]["texto"]
        campos.append(Campo(
            id=clave, tipo=tipo, etiqueta=_limpio(pregunta) or clave, fijo=fijo,
            obligatorio=obligatorio if forzado is None else forzado,
            opciones=[_limpio(e["texto"]) for e in etiquetas] if varios else uno["opciones"],
            enlace=etiquetas[0]["enlace"]))
    return Formulario(portal="teamtailor", campos=campos, captcha=lector.captcha, sin_soporte=sin_soporte)


def leer_formulario(html: str, portal: str) -> Formulario:
    if portal == "teamtailor":
        return _leer_teamtailor(html)
    lector = _Lector()
    lector.feed(html)
    campos = [Campo(**c, etiqueta=" ".join(lector.etiquetas.get(c["id"], c["id"]).split())[:1000],
                    enlace=lector.enlaces.get(c["id"])) for c in lector.campos]
    return Formulario(portal=portal, campos=campos, captcha=lector.captcha)
