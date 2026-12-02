"""Texto de un lugar → municipio, provincia y comunidad (códigos del INE), sin red ni modelo (RF-14.14).

Puro: lo usan la ingesta y, en la rama D, las preferencias. Nunca adivina: un nombre que vale para dos sitios
queda sin código."""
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
