"""Marcadores: tapan el nombre y el contacto antes de llamar al modelo y los reponen en su salida (spec 015,
RF-15.4, NFR-04). Código puro.

`tapar(texto, datos)` cambia por marcadores numerados (`[NOMBRE_1]`, `[CORREO_1]`…), estables dentro de una
llamada: correos, teléfonos, enlaces, usuarios de redes («github: luciafg», «@luciafg»),
direcciones (vía y número) y el nombre y apellidos de la usuaria, sin
distinguir mayúsculas ni tildes y como palabra entera. El nombre de pila solo se tapa junto a un apellido (o
si es todo el nombre). Una ciudad («Madrid») no se tapa. `reponer(objeto, mapa)` los devuelve a su forma
original, con lo que las citas de la salida siguen casando con el CV."""
import re
import unicodedata

_PARTICULAS = {"de", "del", "la", "las", "los", "y", "e", "san", "van", "von", "da", "di", "do", "dos", "das"}
_UNION = r"(?:(?:de|del|la|las|los|y)\s+)?"

_PATRONES = [
    ("CORREO", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("ENLACE", re.compile(
        r"\b(?:https?://|www\.)[^\s,;)\"']+"                           # URL
        r"|\b(?:[\w-]+\.)+[a-z]{2,}/[^\s,;)\"']*"                      # dominio con ruta (linkedin.com/in/…)
        r"|\b(?:[a-z0-9-]+\.)+(?:com|es|org|cat|eu)\b", re.IGNORECASE)),
    ("TELEFONO", re.compile(
        r"(?<![\w.,-])(?:(?:\+\d{1,3}|00\d{1,3})[\s.-]?\d(?:[\s.-]?\d){7,11}"   # con prefijo (+ o 00)
        r"|[6789](?:[\s.-]?\d){8})(?![\w-])")),                   # nueve cifras, con cualquier agrupación
    ("ENLACE", re.compile(                                   # «github: luciafg», «@luciafg»
        r"\b(?:github|gitlab|telegram|twitter|instagram|tiktok|skype|discord|behance)"
        r"\s*:\s*@?(?P<usuario>[A-Za-z_][\w.-]{2,})"
        r"|(?<![\w@.])@(?P<arroba>[A-Za-z_][\w.]{2,})", re.IGNORECASE)),
    ("DIRECCION", re.compile(
        r"(?<!\w)(?:c/|calle|cl\.|avda\.?|avenida|av\.|plaza|pza\.?|paseo|ronda|camino|carrer|travesia"
        r"|travesía|carretera)\s*[^\d\n,;]{1,50}?\s*,?\s*(?:n[ºo°.]?\s*)?\d{1,4}"
        r"(?:\s*,?\s*\d{1,2}\s*[.ºº°ª]{1,2}\s*[A-Za-z]\b)?", re.IGNORECASE)),
]
_MARCADOR = re.compile(r"\[(?:NOMBRE|CORREO|TELEFONO|ENLACE|DIRECCION)_\d+\]")


def _plano(texto: str) -> str:
    """Sin mayúsculas ni tildes y con la misma longitud, para localizar en el original."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower() for c in texto)


_DESPEDIDA = (r"(?:un (?:cordial |atento )?saludo|(?:un )?saludos?(?: cordiales)?|un abrazo|atentamente|"
              r"cordialmente|gracias por su (?:tiempo|atencion)|fdo\.?|firmado)")
_ADORNO = r"[*_ \t]*"   # la firma puede ir en negrita


def _patrones_de_la_pila(pila: str) -> list[tuple[re.Pattern, bool]]:
    """El nombre de pila a solas, en el saludo o la firma (RF-15.43). El segundo valor: exige mayúscula."""
    n = rf"({re.escape(pila)})\b"
    return [
        (re.compile(rf"\b{_DESPEDIDA}{_ADORNO}[,:.]?{_ADORNO}(?:\n{_ADORNO}){{0,3}}{n}"), True),
        (re.compile(rf"^{_ADORNO}{n}{_ADORNO}\.?{_ADORNO}$", re.MULTILINE), True),   # sola en su línea
        (re.compile(rf"\bsoy {n}"), True),                                        # «soy clara», no
        (re.compile(rf"\bme llamo {n}"), False),
    ]


def _patrones_del_nombre(nombre: str | None) -> list[re.Pattern]:
    palabras = [_plano(p) for p in re.findall(r"[^\W\d_]+", nombre or "")]
    firmes = [p for p in palabras if len(p) >= 3 and p not in _PARTICULAS]
    if not firmes:
        return []
    pila, apellidos = firmes[0], sorted(set(firmes[1:]), key=len, reverse=True)
    if not apellidos:
        return [re.compile(rf"\b{re.escape(pila)}\b")]
    ap = "|".join(map(re.escape, apellidos))
    # «Lucía Fernández Gómez»; «Fernández Gómez, Lucía»; «Fernández» a solas
    return [
        re.compile(rf"\b{re.escape(pila)}(?:\s+[a-z]\.)*(?:\s+{_UNION}(?:{ap}))+\b"),             # «F. Gómez»
        re.compile(rf"\b(?:{ap})(?:\s+{_UNION}(?:{ap}))*\s*,?\s*{re.escape(pila)}\b"),
        re.compile(rf"\b(?:{ap})\b"),                                                       # Fernández
    ]


def _pila(nombre: str | None) -> list[tuple[re.Pattern, bool]]:
    firmes = [p for p in (_plano(x) for x in re.findall(r"[^\W\d_]+", nombre or ""))
              if len(p) >= 3 and p not in _PARTICULAS]
    return _patrones_de_la_pila(firmes[0]) if len(firmes) > 1 else []   # sin apellidos ya se tapa entero


class Tapador:
    """Tapa uno o varios textos con una sola numeración y guarda qué marcador es qué."""

    def __init__(self, datos: dict | None = None):
        self._nombre = _patrones_del_nombre((datos or {}).get("nombre"))
        self._de_pila = _pila((datos or {}).get("nombre"))
        # Red por si un nombre con permiso vuelve a entrar en un texto que las listas no ven (RF-15.49).
        self._entidades = [re.compile(rf"(?<!\w){re.escape(_plano(n))}(?!\w)")
                           for n in (datos or {}).get("entidades") or []]
        self.mapa: dict[str, str] = {}
        self._por_forma: dict[tuple[str, str], str] = {}
        self._cuenta: dict[str, int] = {}

    def _marcador(self, tipo: str, forma: str) -> str:
        if (tipo, forma) not in self._por_forma:
            self._cuenta[tipo] = self._cuenta.get(tipo, 0) + 1
            marcador = f"[{tipo}_{self._cuenta[tipo]}]"
            self._por_forma[(tipo, forma)] = marcador
            self.mapa[marcador] = forma
        return self._por_forma[(tipo, forma)]

    def texto(self, texto: str) -> str:
        hallazgos: list[tuple[int, int, str]] = []
        for tipo, patron in _PATRONES:
            hallazgos += [(*m.span(m.lastindex or 0), tipo) for m in patron.finditer(texto)]
        if self._nombre:
            plano = _plano(texto)
            for patron in self._nombre:
                hallazgos += [(m.start(), m.end(), "NOMBRE") for m in patron.finditer(plano)]
        if self._de_pila:
            plano = _plano(texto)
            for patron, con_mayuscula in self._de_pila:
                hallazgos += [(*m.span(1), "NOMBRE") for m in patron.finditer(plano)
                              if not con_mayuscula or texto[m.start(1)].isupper()]
        if self._entidades:
            plano = _plano(texto)
            for patron in self._entidades:
                hallazgos += [(m.start(), m.end(), "ENTIDAD") for m in patron.finditer(plano)]
        if not hallazgos:
            return texto
        hallazgos.sort(key=lambda h: (h[0], -(h[1] - h[0])))
        salida: list[str] = []
        fin = 0
        for ini, f, tipo in hallazgos:
            if ini < fin:   # dentro de otro ya tapado
                continue
            salida += [texto[fin:ini], self._marcador(tipo, texto[ini:f])]
            fin = f
        return "".join(salida) + texto[fin:]

    def objeto(self, valor):
        """Lo mismo, dentro de un objeto JSON (cadenas de dicts y listas)."""
        if isinstance(valor, str):
            return self.texto(valor)
        if isinstance(valor, dict):
            return {k: self.objeto(v) for k, v in valor.items()}
        if isinstance(valor, (list, tuple)):
            return [self.objeto(v) for v in valor]
        return valor


def tapar(texto: str, datos: dict | None = None) -> tuple[str, dict[str, str]]:
    t = Tapador(datos)
    return t.texto(texto), t.mapa


def reponer(objeto, mapa: dict[str, str]):
    """Devuelve los marcadores de `mapa` a su forma original, en cualquier cadena del objeto."""
    if not mapa:
        return objeto
    if isinstance(objeto, str):
        return _MARCADOR.sub(lambda m: mapa.get(m.group(0), m.group(0)), objeto)
    if isinstance(objeto, dict):
        return {k: reponer(v, mapa) for k, v in objeto.items()}
    if isinstance(objeto, (list, tuple)):
        return [reponer(v, mapa) for v in objeto]
    return objeto
