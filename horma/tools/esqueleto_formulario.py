"""El esqueleto de un formulario (spec 011, RF-11.37 a 11.37c): de una página abierta una sola vez saca SOLO
lo que la lista de aquí permite: nombre interno, tipo, orden, si es obligatorio, número de opciones, formatos
de archivo y cómo se agrupan y se suben. Nada de la página original: ni textos, imágenes, enlaces, valores,
claves ni nombres de personas o empresas. Es solo código: no abre nada, no escribe en disco y no toca la red
(lo hace quien lo llama)."""
import re
from collections.abc import Callable
from html.parser import HTMLParser
from urllib.parse import urlsplit

from horma.tools import robots

_TIPOS = {"text", "email", "tel", "date", "number", "url", "file", "checkbox", "radio"}
_SIN_CAMPO = {"hidden", "submit", "button", "reset", "image"}
_CAPTCHA_CLASE = ("g-recaptcha", "h-captcha", "cf-turnstile")
_CAPTCHA_MARCA = ("recaptcha", "hcaptcha", "turnstile")
_NOMBRE_NO = re.compile(r"[^A-Za-z0-9_\[\]\-.:]")
_NUMEROS = re.compile(r"\d+")
_FORMATO = re.compile(r"^(\.[a-z0-9]{1,8}|[a-z]+/[a-z0-9.+*-]+)$")
_METODOS = {"get", "post"}
_ENCTYPES = {"multipart/form-data", "application/x-www-form-urlencoded", "text/plain"}
MAX_NOMBRE = 80


class _Esqueleto(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.formularios: list[dict] = []
        self.captcha = False
        self.cuenta = False
        self._form: dict | None = None
        self._grupo = 0
        self._grupos = 0
        self._select: dict | None = None
        self._radios: dict[str, dict] = {}
        self._inventados: dict[str, str] = {}

    def _inventar(self, numero: str) -> str:
        """Cada número distinto se cambia por otro inventado y estable (101, 102…)."""
        return self._inventados.setdefault(numero, str(101 + len(self._inventados)))

    def _nombre(self, a: dict) -> str | None:
        nombre = a.get("name") or a.get("id")
        if not nombre:
            return None
        return _NUMEROS.sub(lambda m: self._inventar(m.group()), _NOMBRE_NO.sub("_", nombre))[:MAX_NOMBRE]

    def _añadir(self, campo: dict) -> dict:
        formulario = self._form if self._form is not None else self._abrir_formulario({})
        campo["orden"] = len(formulario["campos"])
        campo["grupo"] = self._grupo
        formulario["campos"].append(campo)
        return campo

    def _abrir_formulario(self, a: dict) -> dict:
        metodo = (a.get("method") or "get").lower()
        enctype = (a.get("enctype") or "application/x-www-form-urlencoded").lower()
        self._form = {"metodo": metodo if metodo in _METODOS else "otro",
                      "enctype": enctype if enctype in _ENCTYPES else "otro", "campos": []}
        self.formularios.append(self._form)
        self._grupo = self._grupos = 0
        self._radios = {}
        return self._form

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        clase = a.get("class", "").lower()
        if any(c in clase for c in _CAPTCHA_CLASE) or "data-sitekey" in a or (
                tag == "iframe" and any(m in a.get("src", "").lower() for m in _CAPTCHA_MARCA)):
            self.captcha = True
        if tag == "form":
            self._abrir_formulario(a)
        elif tag == "fieldset":
            self._grupos += 1
            self._grupo = self._grupos
        elif tag == "select":
            nombre = self._nombre(a)
            self._select = self._añadir(self._base(nombre, "select", a)) if nombre else None
        elif tag == "option" and self._select is not None and a.get("value") != "":
            self._select["opciones"] += 1
        elif tag == "textarea":
            if (nombre := self._nombre(a)):
                self._añadir(self._base(nombre, "textarea", a))
        elif tag == "input":
            self._input(a)

    def _base(self, nombre: str, tipo: str, a: dict) -> dict:
        obligatorio = "required" in a or a.get("aria-required") == "true"
        return {"nombre": nombre, "tipo": tipo, "obligatorio": obligatorio, "opciones": 0}

    def _input(self, a: dict) -> None:
        tipo = (a.get("type") or "text").lower()
        if tipo == "password":
            self.cuenta = True
            return
        if tipo in _SIN_CAMPO or not (nombre := self._nombre(a)):
            return
        if tipo == "radio":   # un grupo de botones de opción es un solo campo
            campo = self._radios.get(nombre)
            if campo is None:
                campo = self._radios[nombre] = self._añadir(self._base(nombre, "radio", a))
            campo["opciones"] += 1
            campo["obligatorio"] = campo["obligatorio"] or "required" in a
            return
        campo = self._añadir(self._base(nombre, tipo if tipo in _TIPOS else "otro", a))
        if tipo == "file":
            campo["multiple"] = "multiple" in a
            formatos = (f.strip().lower() for f in a.get("accept", "").split(","))
            campo["formatos"] = [f for f in formatos if _FORMATO.match(f)]

    def handle_endtag(self, tag):
        if tag == "form":
            self._form = None
            self._grupo = self._grupos = 0
        elif tag == "fieldset":
            self._grupo = 0
        elif tag == "select":
            self._select = None


def _es_de_cookies(formulario: dict) -> bool:
    """El panel de cookies solo tiene casillas; una candidatura siempre pide algo más (D-453)."""
    return all(c["tipo"] == "checkbox" for c in formulario["campos"])


def esqueleto(html: str) -> dict:
    """{"formularios": [{"metodo", "enctype", "campos"}], "captcha", "cuenta"}; sin texto de la página ni el
    formulario de cookies."""
    p = _Esqueleto()
    p.feed(html)
    formularios = [f for f in p.formularios if f["campos"] and not _es_de_cookies(f)]
    return {"formularios": formularios, "captcha": p.captcha, "cuenta": p.cuenta}


def motivo_parada(robots_txt: str | None, url: str, esq: dict | None = None) -> str | None:
    """Por qué hay que parar, sin reintentar ni probar otra página (RF-11.37b); None si se puede seguir."""
    if robots_txt is None:
        return "no se pudo leer el robots.txt"
    if (veto := robots.motivo_veto(robots_txt, url)):
        return f"el robots.txt veta la página ({veto})"
    if esq is None:
        return None
    if esq["captcha"]:
        return "hay un captcha"
    if esq["cuenta"]:
        return "pide una cuenta"
    if not esq["formularios"]:
        return "no se ve un formulario sin aceptar o rellenar algo"
    return None


_APPLY = re.compile(r"^apply\b", re.I)
_NO_APPLY = re.compile(r"cookie|preferenc|consent|accept|reject|privacy|terms", re.I)


def primer_apply(textos: list[str]) -> int | None:
    """D-453: de los botones y enlaces de una página, solo se pulsa «Apply» (el primero); ni cookies ni
    condiciones ni sinónimos. Devuelve su posición, o None si no hay."""
    for i, texto in enumerate(textos):
        limpio = " ".join(texto.split())
        if _APPLY.match(limpio) and not _NO_APPLY.search(limpio):
            return i
    return None


def es_de_teamtailor(url: str) -> bool:
    """Tras pulsar «Apply» se puede seguir en otra página de Teamtailor, y solo ahí (D-453)."""
    try:
        host = (urlsplit(url).hostname or "").rstrip(".").casefold()
    except ValueError:
        return False
    return host == "teamtailor.com" or host.endswith(".teamtailor.com")


def peticion_permitida(metodo: str) -> bool:
    """RF-11.37: el programa que abre la página corta toda petición que no sea de lectura (GET)."""
    return metodo.upper() == "GET"


def grabar(url: str, leer_robots: Callable[[str], str | None], abrir: Callable[[str], str]) -> dict:
    """Una sola grabación: lee el robots.txt, abre la página una vez y devuelve {"esqueleto"} o {"parada"}.
    Sin reintentos y sin escribir nada; de un error solo se dice su tipo, que puede arrastrar lo leído."""
    try:
        robots_txt = leer_robots(url)
        if (motivo := motivo_parada(robots_txt, url)):
            return {"parada": motivo}
        esq = esqueleto(abrir(url))
        if (motivo := motivo_parada(robots_txt, url, esq)):
            return {"parada": motivo}
        return {"esqueleto": esq}
    except Exception as e:  # noqa: BLE001
        return {"parada": f"error: {type(e).__name__}"}
