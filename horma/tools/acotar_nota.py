"""Suelos y topes de la nota del `matcher` (spec 012, RF-12.35; D-080, D-081, D-085 y D-415).
Código puro, sin IA.

El modelo marca cada requisito y la relación con el puesto, y da su nota; aquí se acota. Solo cuentan las
marcas que aplican. «Pide menos de lo que tienes» no resta (D-081): ninguna regla baja la nota porque la
oferta sea de un nivel inferior. Los valores se ajustan solo sobre respuestas grabadas, de 5 en 5."""
import re
import unicodedata

from horma.schemas.match import Marca
from horma.schemas.oferta import Oferta
from horma.schemas.perfil_ciego import PerfilCiego
from horma.schemas.preferencias import Preferencias
from horma.tools.nivel_pedido import por_encima
from horma.tools.normalizar_titulo import (
    _MARCA_GENERO,
    casa_con_puestos,
    normalizar_titulo,
    variantes_genero,
)

SUELO_TODO_CUBIERTO = 90   # regla 1 (D-100 quita el 95 de D-092)
SUELO_SIN_EXIGIDOS = 80    # regla 2
SUELO_FALTA_VALORABLE = 85  # regla 3: manda sobre la 1
SUELO_TITULACION = 70      # regla 4
TOPE_SIN_LO_EXIGIDO = 30   # regla 5; también si cubre algún exigido (D-111)
TOPE_ADEMAS_LEJOS = 20     # regla 5, nivel superior u otro oficio, sin ningún exigido «sí»
TOPE_SUPERIOR_Y_DISTINTO = 15  # regla 5, nivel superior y no es el mismo puesto (D-091; 10 → 15, D-100)
OTRO_OFICIO = (30, 55)     # regla 6
TOPE_CENTRAL_A_MEDIAS = 69      # regla 7 (D-386): el primer exigido «a medias»
TOPE_OTRO_CON_TU_NOMBRE = 29    # regla 8 (D-386): «camarero de pisos» para un camarero, sin nada exigido
TOPE_SIN_EL_TITULO = 29         # regla 10 (D-386, D-407, D-413): sin el título o sin el permiso de conducir
TOPE_SIN_SABER_EL_CARNE = 69    # regla 10 (D-413): el perfil no dice qué carnés tiene
SUELO_TITULO_MIXTO = 30         # regla 11 (D-413): una parte del título es un puesto que busca
TOPE_CARGO_AJENO = 29           # regla 12 (D-413): un cargo de mando que ni ha tenido ni busca
SUELO_AFIN_MARCADO = 50         # regla 2: sin requisitos, puesto afín que tiene marcado en «Qué buscas»
TOPE_PROFESION_SIN_TITULO = 29  # regla 13 (D-415): enfermero, abogado… sin su título

_TITULACION = re.compile(r"(grado|master|licenciatura|ingenieria|diplomatura|doctorado|ciclo|bachillerato|"
                         r"fp|titulo)\b")
_ESTUDIOS = re.compile(
    r"(estudios|certificad|certificacion|titulo|titulacion|graduado|educacion|escolaridad|e\.?s\.?o\b|egb|"
    r"primera etapa|formacion|grado|master|licenciatura|ingenieria|"
    r"diplomatura|doctorado|ciclo|bachiller|fp\b)")
_PERMISO_DE_CONDUCIR = re.compile(r"(imprescindible )?(permisos?|carnet|carne) (de )?condu")
_CARGO = re.compile(r"(jef[ea]|coordinadora?|gestora?|responsable|encargad[oa])\b")
_ENLACES = {"de", "del", "la", "el", "en"}
_TECNICO_EN = re.compile(r"(titulo de )?tecnic[oa]( superior)? en ")
_UNIVERSITARIO = re.compile(r"(grado(?! (medio|superior))|licenciatura|diplomatura|master|doctorado|"
                            r"ingenieria)\b")
# Palabras de un título que no dicen de qué es.
_DE_TITULO = {"grado", "licenciatura", "diplomatura", "master", "doctorado", "ingenieria", "tecnico",
              "tecnica", "superior", "universitario", "universitaria", "universidad", "especialidad",
              "especializado", "titulo", "general", "atencion", "gestion", "sistemas", "servicios",
              "personas"}
# Profesiones que no se ejercen sin título: cómo empieza el puesto y qué título o certificado las acredita.
_PROFESIONES = {
    "enfermeria": (r"enfermer[oa]\b", r"enfermer"),
    "fisioterapia": (r"fisioterapeuta\b", r"fisioterap"),
    "medicina": (r"medic[oa]\b", r"medicina\b|medic[oa]\b"),
    "farmacia": (r"farmaceutic[oa]\b", r"farmac"),
    "psicologia": (r"psicolog[oa]\b", r"psicolog"),
    "derecho": (r"abogad[oa]\b", r"derecho\b|abogac"),
    "veterinaria": (r"veterinari[oa]\b", r"veterinari"),
    # «Maestro» solo suelto o de enseñanza: un maestro pizzero o industrial no es maestro de escuela.
    "magisterio": (r"maestr[oa]( (de |en )?"
                   r"(educacion|infantil|primaria|ingles|audicion|pedagogia|musica)\b|$)",
                   r"magisterio|maestr[oa]\b|educacion (infantil|primaria)|pedagogia"),
}
_NO_ACREDITA = re.compile(r"\b(tecnic[oa]|auxiliar|ayudante|ciclo|fp|curso|certificado)\b")
# El perfil dice qué carnés tiene: «carnet de conducir», «carnet B»…
_DICE_CARNE = re.compile(
    r"\b(permiso|carnet|carne|licencia) (de )?(condu|(clase |tipo )?(am|a1|a2|a|b|c1|c|d1|d|e)\b)")


def _plano(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in plano if not unicodedata.combining(c)).strip()


def _es_titulacion(requisito: str) -> bool:
    return bool(_TITULACION.match(_plano(requisito)))


def _es_titulo_exigido(requisito: str) -> bool:
    return _es_titulacion(requisito) or _plano(requisito).startswith("titulacion")


def _son_estudios(requisito: str) -> bool:
    """Pide estudios o un certificado, sin experiencia."""
    plano = _plano(requisito)
    return bool(_ESTUDIOS.match(plano)) and "experiencia" not in plano


def _ambito(texto: str) -> set[str]:
    return {p[:6] for p in re.findall(r"[a-z]+", texto) if len(p) >= 5 and p not in _DE_TITULO}


def le_falta_el_tecnico(marcas: list[Marca], requisitos: list[str], titulo: str | None,
                        perfil: PerfilCiego) -> bool:
    """¿Exige «Técnico en…», no lo tiene entero y tampoco un título universitario de lo mismo? (D-415)"""
    for m in marcas:
        if m.tipo != "exigido" or m.cubierto == "si":
            continue
        pedido = _plano(_MARCA_GENERO.sub("", requisitos[m.requisito - 1]))
        if not _TECNICO_EN.match(pedido) or "experiencia" in pedido:
            continue
        lo_pedido = _ambito(f"{pedido} {_plano(titulo or '')}")
        if not any(_UNIVERSITARIO.match(t := _plano(f.titulo)) and _ambito(t) & lo_pedido
                   for f in perfil.formacion):
            return True
    return False


def dice_sus_carnes(perfil: PerfilCiego) -> bool:
    """Sin este dato, un permiso marcado «no» solo significa que no consta (D-407)."""
    textos = perfil.model_dump(exclude={"taxonomia"}).values()
    return bool(_DICE_CARNE.search(_plano(str(list(textos)))))


def relacion_que_cuenta(relacion: str, titulo: str | None, prefs: Preferencias, familia_perfil: str | None,
                        familia_oferta: str | None) -> str:
    """RF-12.37 (D-085): una oferta que casa con un puesto marcado en «Qué buscas» no es de otro oficio."""
    if relacion == "otro_oficio" and casa_con_puestos(
            titulo, prefs.puestos, familia_perfil=familia_perfil, familia_oferta=familia_oferta,
            sinonimos=prefs.sinonimos):
        return "buscada"
    return relacion


def acotar_nota(nota: int, marcas: list[Marca], relacion: str, requisitos: list[str],
                nivel_oferta: str | None, nivel_perfil: str | None, con_experiencia: bool,
                con_tu_nombre: bool = False, marcado: bool = False, con_carne: bool = False,
                mixto: bool = False, cargo_ajeno: bool = False, sin_profesion: bool = False,
                sin_tecnico: bool = False) -> int:
    permisos = [m for m in marcas
                if m.tipo == "exigido" and _PERMISO_DE_CONDUCIR.match(_plano(requisitos[m.requisito - 1]))]
    if not con_carne and any(m.cubierto != "si" for m in permisos):
        # D-413: «no» solo dice que no consta; se acota como si lo tuviera, sin pasar de «Compatible».
        con_el = [m.model_copy(update={"cubierto": "si"}) if m in permisos else m for m in marcas]
        acotada = acotar_nota(nota, con_el, relacion, requisitos, nivel_oferta, nivel_perfil, con_experiencia,
                              con_tu_nombre, marcado, con_carne, mixto, cargo_ajeno, sin_profesion,
                              sin_tecnico)
        return min(acotada, TOPE_SIN_SABER_EL_CARNE)
    exigidos = [m for m in marcas if m.tipo == "exigido"]
    cercano = relacion in ("mismo_puesto", "afin")
    todo = bool(exigidos) and all(m.cubierto == "si" for m in exigidos)
    sin_cubrir = sum(m.cubierto == "no" for m in exigidos)
    mayoria = sin_cubrir * 2 > len(exigidos)
    ninguno = not any(m.cubierto == "si" for m in exigidos)
    # D-093: una oferta sin requisitos no permite comprobar nada; solo sube si ya ha tenido ese puesto.
    if not exigidos and (relacion == "mismo_puesto" or (cercano and requisitos)):
        nota = max(nota, SUELO_SIN_EXIGIDOS)
    if marcado and not requisitos and relacion == "afin":  # antes que los topes: ellos mandan
        nota = max(nota, SUELO_AFIN_MARCADO)
    if mixto and not exigidos:
        nota = max(nota, SUELO_TITULO_MIXTO)
    # D-407: en un puesto afín, tener solo los estudios que piden no dice que sepa el trabajo.
    if relacion == "afin" and todo and all(_son_estudios(requisitos[m.requisito - 1]) for m in exigidos):
        if marcado:
            nota = max(nota, SUELO_AFIN_MARCADO)
    elif cercano and todo:
        falta = any(m.tipo == "valorable" and m.cubierto == "no" for m in marcas)
        nota = max(nota, SUELO_FALTA_VALORABLE if falta else SUELO_TODO_CUBIERTO)
    if relacion == "mismo_puesto" and not mayoria and any(
            m.cubierto == "si" and _es_titulacion(requisitos[m.requisito - 1]) for m in exigidos):
        nota = max(nota, SUELO_TITULACION)
    if mayoria or (ninguno and sin_cubrir and sin_cubrir * 2 == len(exigidos)):
        superior = por_encima(nivel_oferta, nivel_perfil)
        if not ninguno:  # D-111: los topes 20 y 15 solo si ningún exigido sale «sí»
            tope = TOPE_SIN_LO_EXIGIDO
        elif superior and relacion != "mismo_puesto":
            tope = TOPE_SUPERIOR_Y_DISTINTO
        elif superior or relacion == "otro_oficio":
            tope = TOPE_ADEMAS_LEJOS
        else:
            tope = TOPE_SIN_LO_EXIGIDO
        nota = min(nota, tope)
    if relacion == "otro_oficio" and todo and con_experiencia:
        minimo, maximo = OTRO_OFICIO
        nota = min(max(nota, minimo), maximo)
    # D-386: falta la experiencia central. Lo primero que se exige se toma como lo central.
    if exigidos and min(exigidos, key=lambda m: m.requisito).cubierto == "a_medias":
        nota = min(nota, TOPE_CENTRAL_A_MEDIAS)
    # D-415: cumplir solo los estudios no dice que sepa hacer ese otro trabajo.
    solo_estudios = all(_son_estudios(r) or _es_titulo_exigido(r)
                        for r in (requisitos[m.requisito - 1] for m in exigidos if m.cubierto == "si"))
    if con_tu_nombre and solo_estudios and relacion == "afin":
        nota = min(nota, TOPE_OTRO_CON_TU_NOMBRE)
    if sin_tecnico or any(m.cubierto != "si" and _es_titulo_exigido(requisitos[m.requisito - 1])
                          for m in exigidos):
        nota = min(nota, TOPE_SIN_EL_TITULO)
    if any(m.cubierto != "si" for m in permisos):  # aquí el perfil sí dice sus carnés
        nota = min(nota, TOPE_SIN_EL_TITULO)
    if cargo_ajeno:
        nota = min(nota, TOPE_CARGO_AJENO)
    if sin_profesion:
        nota = min(nota, TOPE_PROFESION_SIN_TITULO)
    return nota


def _como_recepcionista(parte: str) -> str:
    return re.sub(r"(?i)\brecepci[oó]n\b", "recepcionista de hotel", parte)


def _otra_parte_buscada(titulo: str, buscados: list[str], sinonimos: dict | None) -> bool:
    """¿Lo que va tras «y» o «/» es un puesto marcado en «Qué buscas»? «Recepción» es recepcionista."""
    otras = re.split(r"\s+y\s+|/", _MARCA_GENERO.sub("", titulo))[1:]
    return any(casa_con_puestos(_como_recepcionista(parte), buscados, sinonimos=sinonimos) for parte in otras)


def es_titulo_mixto(titulo: str | None, buscados: list[str], sinonimos: dict | None = None) -> bool:
    """¿El título ofrece varios puestos y alguno es uno que busca? (D-413)"""
    partes = re.split(r"\s+y\s+|/|\|", _MARCA_GENERO.sub("", titulo or ""))
    return len(partes) > 1 and any(
        casa_con_puestos(_como_recepcionista(parte), buscados, sinonimos=sinonimos) for parte in partes)


def es_cargo_ajeno(titulo: str | None, puestos: list[str], sinonimos: dict | None = None) -> bool:
    """¿Es un cargo de mando que no casa con ningún puesto que busca ni haya tenido? (D-413). Las palabras de
    enlace no cuentan: «Jefe de Partida Cocina» es «Jefe de partida de cocina»."""
    def sin_enlaces(texto: str) -> str:
        return " ".join(p for p in normalizar_titulo(texto).split() if p not in _ENLACES)

    if not _CARGO.match(normalizar_titulo(titulo)):
        return False
    return not (casa_con_puestos(titulo, puestos, sinonimos=sinonimos)
                or casa_con_puestos(sin_enlaces(titulo), [sin_enlaces(p) for p in puestos]))


def _profesion(puesto: str | None) -> str | None:
    """La profesión con título por la que empieza un puesto, si es una de ellas."""
    primera = re.sub(r"(?i)^\s*due\s*[-–/]\s*", "", puesto or "")
    primera = re.split(r"\s+[yo]\s+|/|\|", _MARCA_GENERO.sub("", primera))[0]
    norm = normalizar_titulo(primera)
    return next((k for k, (empieza, _) in _PROFESIONES.items() if re.match(empieza, norm)), None)


def le_falta_la_profesion(titulo: str | None, perfil: PerfilCiego, buscados: list[str],
                          sinonimos: dict | None = None) -> bool:
    """¿La oferta es de una profesión con título que ni consta ni ha ejercido? (D-415). Si además ofrece un
    puesto que busca, no cuenta."""
    profesion = _profesion(titulo)
    if not profesion or _otra_parte_buscada(titulo, list(buscados), sinonimos):
        return False
    if any(_profesion(e.puesto) == profesion for e in perfil.experiencias):
        return False
    acredita = _PROFESIONES[profesion][1]
    titulos = [f.titulo for f in perfil.formacion] + [c.nombre for c in perfil.certificaciones]
    return not any(re.search(acredita, t) and not _NO_ACREDITA.search(t) for t in map(_plano, titulos))


def nombra_tu_puesto(titulo: str | None, puestos: list[str], buscados: list[str] = (),
                     sinonimos: dict[str, list[str]] | None = None) -> bool:
    """¿El título lleva el nombre de un puesto que ya ha tenido y algo más? Con otra relación, es otro trabajo
    que solo se parece en el nombre (regla 8). Si el título es justo su puesto, es su puesto; si además ofrece
    otro que busca, tampoco (D-410)."""
    if titulo and _otra_parte_buscada(titulo, list(buscados), sinonimos):
        return False
    propios = {v for p in puestos for v in variantes_genero(normalizar_titulo(p))}
    return normalizar_titulo(titulo) not in propios and casa_con_puestos(titulo, puestos)


def nota_acotada(m: dict, oferta: Oferta, perfil: PerfilCiego, prefs: Preferencias) -> int:
    """La nota de un resultado del `matcher` (`nota_modelo`, `marcas` y `relacion`) para esa oferta, ese
    perfil y lo que ella busca. La usan el flujo y el eval al volver a puntuar lo grabado (RF-12.12)."""
    tax = perfil.taxonomia
    relacion = relacion_que_cuenta(m["relacion"], oferta.titulo, prefs, tax.familia if tax else None,
                                   oferta.taxonomia.familia)
    marcado = casa_con_puestos(oferta.titulo, prefs.puestos, familia_oferta=oferta.taxonomia.familia,
                               familia_perfil=tax.familia if tax else None, sinonimos=prefs.sinonimos)
    propios = [e.puesto for e in perfil.experiencias]
    marcas = [Marca.model_validate(x) for x in m["marcas"]]
    return acotar_nota(m["nota_modelo"], marcas, relacion,
                       oferta.requisitos, oferta.taxonomia.nivel, tax.nivel if tax else None,
                       bool(perfil.experiencias),
                       nombra_tu_puesto(oferta.titulo, propios, prefs.puestos, prefs.sinonimos), marcado,
                       dice_sus_carnes(perfil),
                       es_titulo_mixto(oferta.titulo, prefs.puestos, prefs.sinonimos),
                       es_cargo_ajeno(oferta.titulo, prefs.puestos + propios, prefs.sinonimos),
                       le_falta_la_profesion(oferta.titulo, perfil, prefs.puestos, prefs.sinonimos),
                       le_falta_el_tecnico(marcas, oferta.requisitos, oferta.titulo, perfil))
