"""El adaptador de un portal con formulario HTML corriente (spec 011, RF-11.6): solo código. Las etiquetas son
contenido no fiable (RT-07): aquí solo se copian."""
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


def leer_formulario(html: str, portal: str) -> Formulario:
    lector = _Lector()
    lector.feed(html)
    campos = [Campo(**c, etiqueta=" ".join(lector.etiquetas.get(c["id"], c["id"]).split())[:1000],
                    enlace=lector.enlaces.get(c["id"])) for c in lector.campos]
    return Formulario(portal=portal, campos=campos, captcha=lector.captcha)
