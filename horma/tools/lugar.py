"""Texto de un lugar → municipio, provincia y comunidad (códigos del INE), sin red ni modelo (RF-14.14).

Puro: lo usan la ingesta (`reconocer`) y «Qué buscas» (`entender_lugares`, RF-14.31 y 14.32). Nunca
adivina: un nombre que vale para dos sitios queda sin código en una oferta y propone opciones a la usuaria."""
import csv
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent / "assets" / "ine" / "municipios.csv"

# código de provincia → (comunidad, nombres)
PROVINCIAS = {
    "01": ("16", "alava", "araba"), "02": ("08", "albacete"), "03": ("10", "alicante", "alacant"),
    "04": ("01", "almeria"), "05": ("07", "avila"), "06": ("11", "badajoz"),
    "07": ("04", "balears", "illes balears", "islas baleares", "baleares"), "08": ("09", "barcelona"),
    "09": ("07", "burgos"), "10": ("11", "caceres"), "11": ("01", "cadiz"), "12": ("10", "castellon",
        "castello"),
    "13": ("08", "ciudad real"), "14": ("01", "cordoba"), "15": ("12", "coruna", "a coruna", "la coruna"),
    "16": ("08", "cuenca"), "17": ("09", "girona", "gerona"), "18": ("01", "granada"),
    "19": ("08", "guadalajara"), "20": ("16", "gipuzkoa", "guipuzcoa"), "21": ("01", "huelva"),
    "22": ("02", "huesca"), "23": ("01", "jaen"), "24": ("07", "leon"), "25": ("09", "lleida", "lerida"),
    "26": ("17", "rioja", "la rioja"), "27": ("12", "lugo"), "28": ("13", "madrid"), "29": ("01", "malaga"),
    "30": ("14", "murcia"), "31": ("15", "navarra", "nafarroa"), "32": ("12", "ourense", "orense"),
    "33": ("03", "asturias"), "34": ("07", "palencia"), "35": ("05", "las palmas"),
    "36": ("12", "pontevedra"), "37": ("07", "salamanca"), "38": ("05", "santa cruz de tenerife", "tenerife"),
    "39": ("06", "cantabria"), "40": ("07", "segovia"), "41": ("01", "sevilla", "seville"),
    "42": ("07", "soria"), "43": ("09", "tarragona"), "44": ("02", "teruel"), "45": ("08", "toledo"),
    "46": ("10", "valencia"), "47": ("07", "valladolid"), "48": ("16", "bizkaia", "vizcaya", "biscay"),
    "49": ("07", "zamora"), "50": ("02", "zaragoza", "saragossa"), "51": ("18", "ceuta"),
    "52": ("19", "melilla"),
}
COMUNIDADES = {
    "01": ("andalucia", "andalusia"), "02": ("aragon",), "03": ("principado de asturias",),
    "04": ("illes balears", "islas baleares", "balearic islands"), "05": ("canarias", "canary islands"),
    "06": ("cantabria",), "07": ("castilla y leon",), "08": ("castilla la mancha",),
    "09": ("cataluna", "catalunya", "catalonia"),
    "10": ("comunidad valenciana", "comunitat valenciana"), "11": ("extremadura",), "12": ("galicia",),
    "13": ("comunidad de madrid",), "14": ("region de murcia",),
    "15": ("comunidad foral de navarra",), "16": ("pais vasco", "euskadi", "basque country"),
    "17": ("la rioja",), "18": ("ceuta",), "19": ("melilla",),
}
PAIS_ESPANA = {"es", "esp", "spain", "espana", "espanya", "espainia"}
# Si el texto los nombra (y no nombra España), el municipio homónimo de España no vale: «Canada» no es La
# Cañada ni «Andorra» es Teruel. Países en inglés y en español, sin tildes.
OTROS_PAISES = {p.strip() for p in """
mexico, argentina, chile, colombia, peru, venezuela, usa, us, united states, united states of america,
united kingdom, uk, france, francia, germany, alemania, deutschland, portugal, italy, italia, ecuador,
uruguay, philippines, brazil, brasil, guatemala, bolivia, costa rica, panama, dominican republic, canada,
andorra, albania, austria, belarus, belgium, belgica, bosnia and herzegovina, bulgaria, croatia, croacia,
cyprus, chipre, czechia, czech republic, denmark, dinamarca, estonia, finland, finlandia, greece, grecia,
hungary, hungria, iceland, islandia, ireland, irlanda, kosovo, latvia, letonia, liechtenstein, lithuania,
lituania, luxembourg, luxemburgo, malta, moldova, monaco, montenegro, netherlands, the netherlands,
holanda, paises bajos, north macedonia, norway, noruega, poland, polonia, romania, rumania, russia,
rusia, serbia, slovakia, eslovaquia, slovenia, eslovenia, sweden, suecia, switzerland, suiza, turkey,
turquia, ukraine, ucrania, australia, china, india, japan, japon, singapore, south korea, taiwan,
thailand, vietnam, indonesia, malaysia, pakistan, bangladesh, israel, egypt, egipto, morocco, marruecos,
nigeria, kenya, south africa, sudafrica, ghana, ethiopia, new zealand, nueva zelanda, honduras, el
salvador, nicaragua, cuba, jamaica, haiti, paraguay
""".replace(chr(10), " ").split(",") if p.strip()}
ALIAS_MUNICIPIO = {"vitoria": "01059", "san sebastian": "20069", "donostia": "20069", "pamplona": "31201",
                   "iruna": "31201", "palma de mallorca": "07040", "la coruna": "15030", "coruna": "15030",
                   "castellon": "12040", "alicante": "03014", "hospitalet": "08101", "gerona": "17079",
                   "lerida": "25120", "orense": "32054"}
_ARTICULO = re.compile(r"^(.*), (el|la|los|las|l'|a|o|as|os|es|sa|els|les)$")


@dataclass(frozen=True)
class Lugar:
    municipio: str | None = None
    provincia: str | None = None
    comunidad: str | None = None
    espana: bool = False


def _normal(texto: str) -> str:
    sin = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9']+", " ", sin.casefold().replace("’", "'")).split())


@lru_cache
def municipios() -> dict[str, set[str]]:
    """Nombre normalizado → códigos (más de uno si se repite). Vale cada lengua de «A/B» y el artículo
    delante."""
    indice: dict[str, set[str]] = {}
    with RUTA.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            for nombre in [fila["nombre"], *fila["nombre"].split("/")]:
                if m := _ARTICULO.match(nombre.casefold()):
                    articulo = m.group(2)
                    nombre = f"{articulo}{'' if articulo.endswith(chr(39)) else ' '}{m.group(1)}"
                indice.setdefault(_normal(nombre), set()).add(fila["municipio"])
    for nombre, codigo in ALIAS_MUNICIPIO.items():
        indice[nombre] = {codigo}
    return indice


def _indice(tabla: dict, desde: int) -> dict[str, str]:
    return {nombre: codigo for codigo, valores in tabla.items() for nombre in valores[desde:]}


_PROVINCIA = _indice(PROVINCIAS, 1)
_COMUNIDAD = _indice(COMUNIDADES, 0)


def _trozos(texto: str) -> tuple[list[str], bool]:
    """Las partes de «Alcobendas (Madrid), España», sin país, código postal ni «provincia de»."""
    partes, pais = [], False
    entero = _normal(texto)
    for bruto in [texto, *re.split(r"[,;|()]| - | – |/", texto)]:
        t = re.sub(r"^(provincia de|province of|remote|remoto|hibrido|hybrid)\b", "", _normal(bruto)).strip()
        t = re.sub(r"^\d{5} | \d{5}$", "", t).strip()
        if t in PAIS_ESPANA:
            pais = True
        elif t:
            partes.append(t)
    if len(partes) > 1 and partes[0] == entero:
        pais = pais or bool(PAIS_ESPANA & set(entero.split()))
    return list(dict.fromkeys(partes)), pais


def reconocer(texto: str | None, pais: str | None = None) -> Lugar:
    """El lugar de España que nombra `texto`. `pais` es el que declara la fuente, si lo declara."""
    declarado = _normal(pais or "")
    if declarado and declarado not in PAIS_ESPANA:
        return Lugar()
    partes, nombra_espana = _trozos(texto or "")
    espana = bool(declarado) or nombra_espana
    provincias = [_PROVINCIA[p] for p in partes if p in _PROVINCIA]
    if not declarado and not nombra_espana and (paises := OTROS_PAISES & set(partes)):
        # «Andorra, Teruel»: el homónimo vale si su provincia va escrita al lado
        if not any(c[:2] in provincias for p in paises for c in municipios().get(p, ())):
            return Lugar()
    comunidades = [_COMUNIDAD[p] for p in partes if p in _COMUNIDAD]
    repetido = False
    for p in partes:
        codigos = municipios().get(p, set())
        if len(codigos) > 1:  # solo desempata una provincia o comunidad escrita al lado
            repetido = True
            codigos = {c for c in codigos if c[:2] in provincias or PROVINCIAS[c[:2]][0] in comunidades}
        if len(codigos) == 1:
            codigo = next(iter(codigos))
            if not provincias or codigo[:2] in provincias:
                return Lugar(codigo, codigo[:2], PROVINCIAS[codigo[:2]][0], True)
    if provincias:
        return Lugar(None, provincias[0], PROVINCIAS[provincias[0]][0], True)
    if comunidades:
        return Lugar(None, None, comunidades[0], True)
    return Lugar(espana=espana or repetido)


# --- «Qué buscas»: los lugares que escribe la usuaria (RF-14.31 a 14.33; D-163) -----------------------------
NOMBRE_PROVINCIA = {
    "01": "Álava", "02": "Albacete", "03": "Alicante", "04": "Almería", "05": "Ávila", "06": "Badajoz",
    "07": "Illes Balears", "08": "Barcelona", "09": "Burgos", "10": "Cáceres", "11": "Cádiz",
    "12": "Castellón", "13": "Ciudad Real", "14": "Córdoba", "15": "A Coruña", "16": "Cuenca", "17": "Girona",
    "18": "Granada", "19": "Guadalajara", "20": "Gipuzkoa", "21": "Huelva", "22": "Huesca", "23": "Jaén",
    "24": "León", "25": "Lleida", "26": "La Rioja", "27": "Lugo", "28": "Madrid", "29": "Málaga",
    "30": "Murcia", "31": "Navarra", "32": "Ourense", "33": "Asturias", "34": "Palencia", "35": "Las Palmas",
    "36": "Pontevedra",
    "37": "Salamanca", "38": "Santa Cruz de Tenerife", "39": "Cantabria", "40": "Segovia", "41": "Sevilla",
    "42": "Soria", "43": "Tarragona", "44": "Teruel", "45": "Toledo", "46": "Valencia", "47": "Valladolid",
    "48": "Bizkaia", "49": "Zamora", "50": "Zaragoza", "51": "Ceuta", "52": "Melilla",
}
NOMBRE_COMUNIDAD = {
    "01": "Andalucía", "02": "Aragón", "03": "Asturias", "04": "Illes Balears", "05": "Canarias",
    "06": "Cantabria", "07": "Castilla y León", "08": "Castilla-La Mancha", "09": "Cataluña",
    "10": "Comunitat Valenciana", "11": "Extremadura", "12": "Galicia", "13": "Comunidad de Madrid",
    "14": "Región de Murcia", "15": "Navarra", "16": "País Vasco", "17": "La Rioja", "18": "Ceuta",
    "19": "Melilla",
}
# Los países de los filtros (horma.schemas.filtros.Pais, sin REMOTO ni OTRO): nombre y otras formas.
NOMBRE_PAIS = {
    "ES": ("España", *PAIS_ESPANA), "PT": ("Portugal",), "FR": ("Francia", "france"),
    "DE": ("Alemania", "germany", "deutschland"), "IT": ("Italia", "italy"),
    "NL": ("Países Bajos", "holanda", "netherlands"), "BE": ("Bélgica", "belgium"),
    "LU": ("Luxemburgo", "luxembourg"), "IE": ("Irlanda", "ireland"),
    "GB": ("Reino Unido", "united kingdom", "uk"), "AT": ("Austria",), "CH": ("Suiza", "switzerland"),
    "DK": ("Dinamarca", "denmark"), "SE": ("Suecia", "sweden"), "NO": ("Noruega", "norway"),
    "FI": ("Finlandia", "finland"), "IS": ("Islandia", "iceland"), "PL": ("Polonia", "poland"),
    "CZ": ("Chequia", "republica checa", "czechia"), "SK": ("Eslovaquia", "slovakia"),
    "HU": ("Hungría", "hungary"), "RO": ("Rumanía", "rumania", "romania"), "BG": ("Bulgaria",),
    "GR": ("Grecia", "greece"), "HR": ("Croacia", "croatia"), "SI": ("Eslovenia", "slovenia"),
    "EE": ("Estonia",), "LV": ("Letonia", "latvia"), "LT": ("Lituania", "lithuania"), "MT": ("Malta",),
    "CY": ("Chipre", "cyprus"), "US": ("Estados Unidos", "ee uu", "eeuu", "usa", "united states"),
    "CA": ("Canadá", "canada"), "MX": ("México", "mexico"), "AR": ("Argentina",), "CO": ("Colombia",),
    "CL": ("Chile",), "PE": ("Perú", "peru"), "UY": ("Uruguay",), "BR": ("Brasil", "brazil"),
}
REMOTO = {"remoto", "remote", "en remoto", "teletrabajo", "a distancia", "full remote", "100 remoto"}
TIPOS = ("municipio", "comarca", "provincia", "comunidad", "pais", "remoto")
MAX_OPCIONES = 12
_PAIS = {_normal(n): codigo for codigo, nombres in NOMBRE_PAIS.items() for n in nombres}
_PISTA = re.compile(r"^(.*?)\s*\(([^()]*)\)\s*$")
_ORDEN = {"comunidad": 0, "provincia": 1, "comarca": 2, "pais": 3, "municipio": 4, "remoto": 5}


@dataclass(frozen=True)
class LugarElegible:
    tipo: str
    codigo: str | None
    nombre: str


@dataclass(frozen=True)
class Reconocimiento:
    """Lo que se hace con un trozo de lo que escribe: «reconocido», «opciones» o «no_reconocido»."""
    texto: str
    estado: str
    lugar: LugarElegible | None = None
    opciones: tuple[LugarElegible, ...] = ()
    hay_mas: bool = False


RUTA_COMARCAS = RUTA.with_name("comarcas.csv")


@lru_cache
def _comarcas() -> dict[str, tuple[str, tuple[str, ...]]]:
    """Código de comarca → (nombre, códigos INE de sus municipios). Solo las comunidades con lista oficial
    abierta (D-186): hoy, Cataluña (`scripts/generar_comarcas.py`)."""
    nombres: dict[str, str] = {}
    municipios_de: dict[str, list[str]] = {}
    with RUTA_COMARCAS.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            nombres[fila["comarca"]] = fila["nombre"]
            municipios_de.setdefault(fila["comarca"], []).append(fila["municipio"])
    return {c: (nombres[c], tuple(sorted(m))) for c, m in municipios_de.items()}


@lru_cache
def _indice_comarcas() -> dict[str, str]:
    return {_normal(nombre): codigo for codigo, (nombre, _) in _comarcas().items()}


def municipios_de_comarca(codigo: str) -> tuple[str, ...]:
    return _comarcas()[codigo][1]


@lru_cache
def _nombres_municipio() -> dict[str, str]:
    """Código → nombre para enseñarlo, con el artículo delante («Las Rozas de Madrid»)."""
    nombres = {}
    with RUTA.open(encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            nombre = fila["nombre"]
            if m := _ARTICULO.match(nombre.casefold()):
                articulo = nombre[len(m.group(1)) + 2:]
                nombre = f"{articulo}{'' if articulo.endswith(chr(39)) else ' '}{nombre[:len(m.group(1))]}"
            nombres[fila["municipio"]] = nombre
    return nombres


def _elegible(tipo: str, codigo: str | None) -> LugarElegible:
    if tipo == "municipio":
        nombre = f"{_nombres_municipio()[codigo]} ({NOMBRE_PROVINCIA[codigo[:2]]})"
    elif tipo == "provincia":
        nombre = f"{NOMBRE_PROVINCIA[codigo]} (provincia)"
    elif tipo == "comarca":
        nombre = f"{_comarcas()[codigo][0]} (comarca)"
    elif tipo == "comunidad":
        nombre = f"{NOMBRE_COMUNIDAD[codigo]} (comunidad)"
    elif tipo == "pais":
        nombre = f"{NOMBRE_PAIS[codigo][0]} (país)"
    else:
        nombre = "Remoto"
    return LugarElegible(tipo, codigo, nombre)


def es_valido(tipo: str, codigo: str | None) -> bool:
    """Que un lugar guardado exista: su código está en la tabla de su tipo."""
    if tipo == "remoto":
        return codigo is None
    tabla = {"municipio": _nombres_municipio(), "provincia": PROVINCIAS, "comunidad": COMUNIDADES,
             "comarca": _comarcas(), "pais": NOMBRE_PAIS}.get(tipo)
    return tabla is not None and codigo in tabla


def _comunidad_de(c: LugarElegible) -> str | None:
    if c.tipo == "comunidad":
        return c.codigo
    if c.tipo == "comarca":
        return c.codigo.split("-")[0]
    return PROVINCIAS[c.codigo[:2]][0] if c.tipo in ("municipio", "provincia") else None


def _exactos(nombre: str) -> list[LugarElegible]:
    if nombre in REMOTO:
        return [_elegible("remoto", None)]
    candidatos = [_elegible("municipio", c) for c in sorted(municipios().get(nombre, ()))]
    if nombre in _PROVINCIA:
        candidatos.append(_elegible("provincia", _PROVINCIA[nombre]))
    if nombre in _COMUNIDAD:
        candidatos.append(_elegible("comunidad", _COMUNIDAD[nombre]))
    if nombre in _indice_comarcas():
        candidatos.append(_elegible("comarca", _indice_comarcas()[nombre]))
    if nombre in _PAIS:
        candidatos.append(_elegible("pais", _PAIS[nombre]))
    return candidatos


def _sin_lo_que_ya_cubre_otro(candidatos: list[LugarElegible]) -> list[LugarElegible]:
    """Con el mismo nombre, la comunidad cubre a su provincia y la provincia a su capital («Madrid»,
    «Cantabria»): queda lo más amplio. Lo que no se cubre (dos municipios, un país y un municipio) sigue."""
    provincias = {c.codigo for c in candidatos if c.tipo == "provincia"}
    comunidades = {c.codigo for c in candidatos if c.tipo == "comunidad"}
    return [c for c in candidatos
            if not (c.tipo == "municipio" and (c.codigo[:2] in provincias or _comunidad_de(c) in comunidades))
            and not (c.tipo == "provincia" and _comunidad_de(c) in comunidades)]


def _por_delante(nombre: str) -> list[LugarElegible]:
    """Los que empiezan por lo escrito como palabra entera («Santiago» → «Santiago de Compostela»)."""
    inicio = nombre + " "
    candidatos = [_elegible("municipio", c) for n, codigos in municipios().items() if n.startswith(inicio)
                  for c in codigos]
    candidatos += [_elegible("provincia", c) for n, c in _PROVINCIA.items() if n.startswith(inicio)]
    candidatos += [_elegible("comunidad", c) for n, c in _COMUNIDAD.items() if n.startswith(inicio)]
    candidatos += [_elegible("comarca", c) for n, c in _indice_comarcas().items() if n.startswith(inicio)]
    candidatos += [_elegible("pais", c) for n, c in _PAIS.items() if n.startswith(inicio)]
    return candidatos


def _pista(texto: str) -> tuple[str, str | None, str | None, str | None] | None:
    """«Sada (Navarra)» → ("sada", None, "31", None). Devuelve (nombre, tipo, provincia, comunidad); None si
    lo que va entre paréntesis no se entiende."""
    m = _PISTA.match(texto)
    if not m:
        return _normal(texto), None, None, None
    nombre, pista = _normal(m.group(1)), _normal(m.group(2))
    if pista in TIPOS:
        return nombre, pista, None, None
    if pista in _PROVINCIA:
        return nombre, None, _PROVINCIA[pista], None
    if pista in _COMUNIDAD:
        return nombre, None, None, _COMUNIDAD[pista]
    return None


def _uno(texto: str) -> Reconocimiento:
    pista = _pista(texto)
    if pista is None or not pista[0]:
        return Reconocimiento(texto, "no_reconocido")
    nombre, tipo, provincia, comunidad = pista
    candidatos = _exactos(nombre)
    if tipo:
        candidatos = [c for c in candidatos if c.tipo == tipo]
    elif provincia or comunidad:   # la pista sitúa un municipio (o una provincia en su comunidad)
        candidatos = [c for c in candidatos if c.tipo in ("municipio", "provincia")
                      and (c.codigo[:2] == provincia if provincia else _comunidad_de(c) == comunidad)]
    else:
        candidatos = _sin_lo_que_ya_cubre_otro(candidatos)
    if len(candidatos) == 1:
        return Reconocimiento(texto, "reconocido", candidatos[0])
    if not candidatos:
        candidatos = [c for c in _por_delante(nombre) if not tipo or c.tipo == tipo]
        if provincia or comunidad:
            candidatos = [c for c in candidatos if c.tipo in ("municipio", "provincia")
                          and (c.codigo[:2] == provincia if provincia else _comunidad_de(c) == comunidad)]
    candidatos = list({(c.tipo, c.codigo): c for c in candidatos}.values())
    if not candidatos:
        return Reconocimiento(texto, "no_reconocido")
    candidatos.sort(key=lambda c: (_ORDEN[c.tipo], _normal(c.nombre)))
    return Reconocimiento(texto, "opciones", None, tuple(candidatos[:MAX_OPCIONES]),
                          len(candidatos) > MAX_OPCIONES)


def entender_lugares(texto: str) -> list[Reconocimiento]:
    """Lo que escribe en «Lugares», separado por comas o punto y coma: un resultado por lugar distinto.
    Uno solo posible, reconocido; varios, opciones; ninguno, «no reconocido». Las comarcas, solo con lista
    oficial abierta (D-163, D-186): hoy las de Cataluña; las demás salen «no reconocidas»."""
    vistos, resultados = set(), []
    for trozo in re.split(r"[,;]", texto or ""):
        trozo = " ".join(trozo.split())[:120]
        if not trozo or _normal(trozo) in vistos:
            continue
        vistos.add(_normal(trozo))
        resultados.append(_uno(trozo))
    return resultados
