"""Suelos y topes de la nota del `matcher` (spec 012, RF-12.35; D-080, D-081 y D-085). Código puro, sin IA.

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
TOPE_SIN_EL_TITULO = 29         # regla 10 (D-386, D-407): sin el título o sin el permiso de conducir
SUELO_AFIN_MARCADO = 50         # regla 2: sin requisitos, puesto afín que tiene marcado en «Qué buscas»

_TITULACION = re.compile(r"(grado|master|licenciatura|ingenieria|diplomatura|doctorado|ciclo|bachillerato|"
                         r"fp|titulo)\b")
_ESTUDIOS = re.compile(
    r"(estudios|certificad|certificacion|titulo|titulacion|graduado|educacion|escolaridad|e\.?s\.?o\b|egb|"
    r"primera etapa|formacion|grado|master|licenciatura|ingenieria|"
    r"diplomatura|doctorado|ciclo|bachiller|fp\b)")
_PERMISO_DE_CONDUCIR = re.compile(r"(imprescindible )?(permisos?|carnet|carne) (de )?condu")
# El perfil dice qué carnés tiene: «carnet de conducir», «carnet B»…
_DICE_CARNE = re.compile(
    r"\b(permiso|carnet|carne|licencia) (de )?(condu|(clase |tipo )?(am|a1|a2|a|b|c1|c|d1|d|e)\b)")


def _plano(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in plano if not unicodedata.combining(c)).strip()


def _es_titulacion(requisito: str) -> bool:
    return bool(_TITULACION.match(_plano(requisito)))


def _son_estudios(requisito: str) -> bool:
    """Pide estudios o un certificado, sin experiencia."""
    plano = _plano(requisito)
    return bool(_ESTUDIOS.match(plano)) and "experiencia" not in plano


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
                con_tu_nombre: bool = False, marcado: bool = False, con_carne: bool = False) -> int:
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
    if con_tu_nombre and not exigidos and relacion == "afin":
        nota = min(nota, TOPE_OTRO_CON_TU_NOMBRE)
    if any(m.cubierto == "no" and _es_titulacion(requisitos[m.requisito - 1]) for m in exigidos):
        nota = min(nota, TOPE_SIN_EL_TITULO)
    permisos = [m for m in exigidos if _PERMISO_DE_CONDUCIR.match(_plano(requisitos[m.requisito - 1]))]
    if con_carne and any(m.cubierto != "si" for m in permisos):
        nota = min(nota, TOPE_SIN_EL_TITULO)
    return nota


def _otra_parte_buscada(titulo: str, buscados: list[str], sinonimos: dict | None) -> bool:
    """¿Lo que va tras «y» o «/» es un puesto marcado en «Qué buscas»? «Recepción» es recepcionista."""
    otras = re.split(r"\s+y\s+|/", _MARCA_GENERO.sub("", titulo))[1:]
    return any(casa_con_puestos(re.sub(r"(?i)\brecepci[oó]n\b", "recepcionista de hotel", parte), buscados,
                                sinonimos=sinonimos) for parte in otras)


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
    return acotar_nota(m["nota_modelo"], [Marca.model_validate(x) for x in m["marcas"]], relacion,
                       oferta.requisitos, oferta.taxonomia.nivel, tax.nivel if tax else None,
                       bool(perfil.experiencias),
                       nombra_tu_puesto(oferta.titulo, propios, prefs.puestos, prefs.sinonimos), marcado,
                       dice_sus_carnes(perfil))
