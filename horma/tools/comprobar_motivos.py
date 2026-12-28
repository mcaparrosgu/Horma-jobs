"""¿Un motivo de la explicación dice algo que el perfil o la oferta no sostienen? (spec 012, RF-12.38).

Código puro. Rechaza el motivo que:
- da a un puesto o título un periodo que no es el suyo, o un solo periodo a dos con fechas distintas
  (`periodo`);
- habla de las tareas de un puesto sin descripción, o junta las de un puesto con otro (`tareas`);
- da por pedido algo que no está en los requisitos, los idiomas ni las tareas de la oferta, aunque esté en
  su título (`pedido`).

Trabaja sobre la copia ciega del perfil y la oferta tal como las recibió el modelo. Con la duda, deja
pasar: un motivo bueno rechazado cuesta una llamada; uno grave que pasa, la confianza de la usuaria."""
import re
import unicodedata
from dataclasses import dataclass

PERIODO = "periodo"
TAREAS = "tareas"
PEDIDO = "pedido"

_PARADA = set("""para pero como tiene tienes constan consta oferta puesto puestos perfil sobre entre
    desde hasta donde cuando tambien ademas aunque mismo misma estos estas otros otras cada esta este esos
    esas tanto mucho pide piden pedido pedida exige requiere tareas funciones habilidades formacion
    experiencia nivel anos ano""".split())


def _plano(texto: str) -> str:
    sin = unicodedata.normalize("NFKD", texto.casefold())
    sin = "".join(c for c in sin if not unicodedata.combining(c))
    sin = re.sub(r"(?<=\w)/(?:a|as|ra|ora|na|ina|esa)\b|\((?:a|as)\)", "", sin)  # «Camarero/a» → «camarero»
    return " ".join(sin.split())


def _palabras(texto: str) -> list[str]:
    """Palabras con contenido: de cinco letras o más, o con una cifra (C1, B2), sin las de relleno."""
    return [p for p in re.findall(r"[a-z0-9+]+", _plano(texto))
            if (len(p) >= 5 and p not in _PARADA) or (len(p) >= 2 and any(c.isdigit() for c in p))]


def _raiz(palabra: str) -> str:
    return palabra[:5]


def _tallo(palabra: str) -> str:
    """La palabra sin género ni plural (camarera, camareros: camarer), para no confundir «administrativa» con
    «administración»."""
    return re.sub(r"(?:os|as|es|o|a|e|s)$", "", palabra) if len(palabra) > 4 else palabra


def _raices(texto: str) -> set[str]:
    return {_raiz(p) for p in _palabras(texto)}


def _anio(valor: str | None) -> int | None:
    m = re.match(r"\s*(\d{4})", valor or "")
    return int(m.group(1)) if m else None


@dataclass
class _Dato:
    """Una experiencia o una formación del perfil."""
    indice: int
    nombres: list[str]  # lo que lo identifica: empresa o centro y puesto o título, ya normalizados
    puesto: str
    inicio: int | None
    fin: int | None
    en_curso: bool
    descripcion: str


def _datos(perfil: dict) -> list[_Dato]:
    datos = []
    for x in perfil.get("experiencias") or []:
        fin = (x.get("fin") or "").strip().casefold()
        empresa = [_plano(x["empresa"])] if x.get("empresa") else []
        actual = fin in ("", "actual", "actualidad", "presente")
        datos.append(_Dato(len(datos), empresa, _plano(x["puesto"]), _anio(x.get("inicio")), _anio(fin),
                           actual, (x.get("descripcion") or "").strip()))
    for x in perfil.get("formacion") or []:
        fin = (x.get("fin") or "").strip().casefold()
        datos.append(_Dato(len(datos), [], _plano(x["titulo"]), _anio(x.get("inicio")), _anio(fin),
                           fin in ("actual", "actualidad", "presente"), ""))
    return datos


def _menciones(texto: str, datos: list[_Dato]) -> list[tuple[int, _Dato]]:
    """Dónde nombra el texto (ya normalizado) cada dato del perfil: por su empresa o por todas las palabras de
    su puesto o título. Si el nombre se repite en el perfil, solo cuenta con la otra pista; sin ella, no se
    sabe de cuál habla."""
    tallos = {}
    for m in re.finditer(r"[a-z0-9]+", texto):
        tallos.setdefault(_tallo(m.group()), m.start())

    def raices(d: _Dato) -> list[str]:
        return [_tallo(p) for p in re.findall(r"[a-z0-9]+", d.puesto) if len(p) >= 4 and p not in _PARADA]

    def por_empresa(d: _Dato) -> list[int]:
        return [texto.find(n) for n in d.nombres if len(n) >= 3 and n in texto]

    def por_puesto(d: _Dato) -> list[int]:
        hallos = [tallos.get(r, -1) for r in raices(d)]
        return [min(hallos)] if hallos and all(h >= 0 for h in hallos) else []

    encontrados = []
    for d in datos:
        otros = [o for o in datos if o.indice != d.indice]
        empresa = por_empresa(d)
        puesto = por_puesto(d)
        if empresa and any(o.nombres == d.nombres for o in otros):  # misma empresa: hace falta el puesto
            repetido = any(o.puesto == d.puesto and por_puesto(o) for o in otros)
            posiciones = puesto if puesto and not repetido else []
        elif empresa:
            posiciones = empresa
        elif puesto and all(o.puesto != d.puesto for o in otros):
            posiciones = puesto
        else:
            posiciones = []
        if posiciones:
            encontrados.append((min(posiciones), d))
    return sorted(encontrados, key=lambda t: t[0])


_FIN = r"(\d{4}|hoy|la actualidad|actualidad|actual|presente)"
_PERIODOS = (
    re.compile(rf"\b(?:de|entre)\s+(?:\w+\s+de\s+)?(\d{{4}})\s+(?:a|y|hasta)\s+(?:\w+\s+de\s+)?{_FIN}"),
    re.compile(rf"\b(\d{{4}})\s*[-–—]\s*{_FIN}"),
    re.compile(r"\bdesde\s+(?:el\s+)?(?:(?:\w+\s+)?(?:de|del)\s+)?(\d{4})\b()"),
)


def _periodos(texto: str) -> list[tuple[int, int, str | None]]:
    """(posición, año de inicio, fin) de cada periodo; el fin es `None` si no lo da («desde 2018»)."""
    hallados: dict[int, tuple[int, int, str | None]] = {}
    for patron in _PERIODOS:
        for m in patron.finditer(texto):
            if not any(m.start() <= p < m.end() or p <= m.start() < p + 14 for p in hallados):
                fin = m.group(2) or None
                hallados[m.start()] = (m.start(), int(m.group(1)), fin)
    return sorted(hallados.values())


def _periodo_ajeno(motivo: str, datos: list[_Dato]) -> bool:
    """RF-12.38 a): cada periodo se compara con los puestos o títulos nombrados desde el periodo anterior."""
    eventos = ([(p, "p", (i, f)) for p, i, f in _periodos(motivo)]
               + [(p, "d", d) for p, d in _menciones(motivo, datos)])
    grupo: list[_Dato] = []
    pendiente: tuple[int, str | None] | None = None
    for _, tipo, valor in sorted(eventos, key=lambda e: e[0]):
        if tipo == "d":
            if all(valor.indice != g.indice for g in grupo):
                grupo.append(valor)
            if pendiente and _no_es_suyo(valor, *pendiente):
                return True
        else:
            if not grupo:
                pendiente = valor
            elif any(_no_es_suyo(d, *valor) for d in grupo):
                return True
            else:
                grupo, pendiente = [], None
    return False


def _no_es_suyo(d: _Dato, inicio: int, fin: str | None) -> bool:
    if d.inicio is None:
        return False
    if d.inicio != inicio:
        return True
    if fin is None:
        return False  # «desde 2018»: solo se mira el principio
    if fin.isdigit():
        return not (d.fin == int(fin) or (d.fin is None and not d.en_curso))
    return d.fin is not None and not d.en_curso  # «hasta hoy» con un puesto que acabó


_TAREAS = re.compile(r"\b(tareas|funciones|responsabilidades|te encargas|te dedicas|encargas de)\b")


# «las tareas de la oferta», «la oferta describe tareas»: son del anuncio, no de un puesto suyo (D-415).
_DEL_ANUNCIO = re.compile(r"^\s+(?:de (?:la |esta )?oferta|del (?:anuncio|puesto ofertado))\b")
_ANUNCIO_ANTES = re.compile(r"\b(?:oferta|anuncio)\b[^,;.]{0,20}$")
_SUYAS = re.compile(r"\b(?:tu|tus|su|sus)\s+$")


def _son_del_anuncio(motivo: str, m: re.Match) -> bool:
    antes = motivo[:m.start()]
    return bool(_DEL_ANUNCIO.match(motivo[m.end():])
                or (_ANUNCIO_ANTES.search(antes) and not _SUYAS.search(antes)))


_NO_CONSTA = re.compile(
    r"\b(?:no|sin)\s+(?:consta|constan|figura|figuran|tiene|tienes|hay|aparece|aparecen|se)\b")


def _tareas_ajenas(motivo: str, datos: list[_Dato]) -> bool:
    """RF-12.38 b): las tareas se atribuyen a un puesto que tiene descripción, y a ninguno que no."""
    if _NO_CONSTA.search(motivo):  # decir que no constan es lo correcto
        return False
    nombrados = _menciones(motivo, datos)
    for m in _TAREAS.finditer(motivo):
        if nombrados and not _son_del_anuncio(motivo, m):
            cerca = min(nombrados, key=lambda t: (abs(t[0] - m.start()), t[0] > m.start()))[1]
            if not cerca.descripcion:
                return True
    for i, (pos, d) in enumerate(nombrados):
        if d.descripcion:
            continue
        fin = nombrados[i + 1][0] if i + 1 < len(nombrados) else len(motivo)
        propias = _raices(" ".join([d.puesto, *d.nombres]))
        otras = [o.descripcion for o in datos if o.descripcion and o.indice != d.indice]
        ajenas = set().union(*(_raices(t) for t in otras), set())
        hacia_delante = [p for p in _palabras(_quitar_periodos(motivo[pos:fin])) if _raiz(p) not in propias]
        if any(_raiz(p) in ajenas for p in hacia_delante):
            return True
    return False


def _quitar_periodos(texto: str) -> str:
    for patron in _PERIODOS:
        texto = patron.sub(" ", texto)
    return texto


_DESPUES = re.compile(
    r"\b(?:la oferta |oferta )?(?P<verbo>pide|piden|exige|exigen|requiere|requieren)\b"
    r"(?!\s+(?:que|como)\b)(.*)")
_NEGADO = re.compile(r"\b(?:no|sin|ni)\s+(?:se\s+)?(?:la oferta\s+|oferta\s+)?$")
_ANTES = re.compile(r"^(.*?)[,;]?\s*(?:,\s*)?"
                    r"(?:como|que|igual que|lo que|lo mismo que|el mismo puesto que)\s+"
                    r"(?:la oferta\s+)?(?:pide|piden|exige|exigen|requiere|requieren)\b")
_PEDIDO = re.compile(r"^(.*?)\b(?:pedid[oa]s?|exigid[oa]s?)\b")
_CORTE = re.compile(r"[,;.]| y (?=no |ese |esa |eso |tu |tus |consta|en tu |ya |se )| pero | aunque | y que ")


def _lo_pedido(motivo: str) -> list[str]:
    """Lo que el motivo da por pedido: lo que sigue a «pide» o lo que precede a «que pide la oferta»."""
    pedidos = []
    desde = 0
    while m := _DESPUES.search(motivo, desde):
        if _NEGADO.search(motivo[:m.start("verbo")]):  # «no pide X»: X no se da por pedido
            desde = m.end("verbo")
            continue
        pedidos.append(_CORTE.split(m.group(2))[0])
        desde = m.end()
    for patron in (_ANTES, _PEDIDO):
        m = patron.search(motivo)
        if m:
            pedidos.append(_CORTE.split(m.group(1))[-1] if "," in m.group(1) else m.group(1))
    return pedidos


def _pedido_ajeno(motivo: str, perfil: dict, oferta: dict) -> bool:
    """RF-12.38 c): lo dado por pedido está en el título de la oferta, no en sus requisitos, idiomas ni
    tareas."""
    pedidos = _lo_pedido(motivo)
    if not pedidos:
        return False
    sostenido = _raices(" ".join([*(oferta.get("requisitos") or []), *(oferta.get("idiomas") or []),
                                  *(oferta.get("tareas") or [])]))
    del_titulo = _raices(oferta.get("titulo") or "")
    del_perfil = _raices(" ".join(x["puesto"] for x in perfil.get("experiencias") or []))
    del_perfil |= _raices(" ".join(x["titulo"] for x in perfil.get("formacion") or []))
    return any(r in del_titulo and r not in sostenido and r not in del_perfil
               for pedido in pedidos for r in _raices(pedido))


def motivo_rechazado(motivo: str, perfil: dict, oferta: dict) -> str | None:
    """La razón por la que se rechaza el motivo (`periodo`, `tareas` o `pedido`), o `None` si pasa."""
    texto = _plano(motivo)
    datos = _datos(perfil)
    if _periodo_ajeno(texto, datos):
        return PERIODO
    if _tareas_ajenas(texto, datos):
        return TAREAS
    if _pedido_ajeno(texto, perfil, oferta):
        return PEDIDO
    return None


def comprobar_motivos(motivos: list[str], perfil: dict,
                      oferta: dict) -> tuple[list[str], list[tuple[str, str]]]:
    """Separa los motivos que valen de los rechazados (con su razón). No cambia el orden de los que valen."""
    buenos, rechazados = [], []
    for motivo in motivos:
        razon = motivo_rechazado(motivo, perfil, oferta)
        if razon:
            rechazados.append((motivo, razon))
        else:
            buenos.append(motivo)
    return buenos, rechazados
