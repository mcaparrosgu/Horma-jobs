"""Construye la consulta SQL del filtro duro y el pre-orden de la recomendación (RF-2.11, RF-1.9).

Código puro: NO ejecuta nada ni abre la base de datos; devuelve el texto SQL y sus parámetros y el
repositorio los ejecuta (frontera «solo la API y el worker leen Postgres»).

Reglas:
- Solo ofertas procesadas y recomendables (ni fantasma ni fraude), SALVO las propias de la usuaria
  (`usuaria_id` con valor; la RLS deja ver solo las suyas): a esas no se les exige `recomendable`, y
  la usuaria decide qué hacer con ellas (RF-5.3e, P17). Los filtros de Preferencias valen igual para
  las propias y para las del catálogo (RF-7.1f).
- Solo se descarta una oferta si el dato EXISTE y no coincide con el filtro. Si falta (o no es
  comparable), pasa (P2, P17). Un grupo de preferencias vacío no filtra.
  EXCEPCIÓN (RF-7.1c): con «solo remoto», solo pasan las de `modalidad = 'remoto'`;
  sin dato, no pasan.
- Una oferta remota o sin país fijo pasa el filtro de país; si la usuaria marca «REMOTO», también
  pasan las ofertas con `remoto = true` de cualquier país.
- El sueldo mínimo es en euros brutos al año y se compara con el máximo (o el mínimo si no hay
  máximo) de la oferta; `sueldo_comparable` dice si la oferta traía un sueldo que se pudo comparar.
- Puestos y excluidos (RF-9.3c, 9.3d): el título normalizado de la oferta casa con un puesto si lo contiene
  como frase de palabras completas. Con familias o puestos, la oferta pasa si cumple la familia O el título
  casa con un puesto (una oferta de otra familia entra por su título). Un término excluido en el título
  saca la oferta. Sin familias ni puestos no se filtra por puesto. Un puesto genérico («Manager») solo
  casa con ofertas de la familia del perfil o sin familia (RF-12.9).
- Contrato y jornada (RF-14.41): sin dato, pasa; con «solo las que lo dicen», no.
- Lugares (RF-14.33): con alguno, la oferta tiene que casar con uno de ellos; aquí, sin dato, NO pasa.
- Orden «compatibles»: primero la coincidencia de taxonomía con el perfil y con los puestos marcados,
  después la fecha. Orden «recientes»: solo la fecha. No se descarta nada por el orden."""
from dataclasses import dataclass, field

from horma.schemas.preferencias import Preferencias
from horma.schemas.taxonomia import Taxonomia
from horma.tools import lugar
from horma.tools.normalizar_titulo import es_generico, normalizar_titulo, variantes_genero
from horma.tools.sinonimos_puestos import otras_formas

# RF-14.19, 14.20 y 14.13: ni cerrada, ni sin verse hace dos intervalos, ni pasada su fecha, ni copia de otra
# que sigue en la lista. Todo por código, sin red.
VIGENTE = ("cerrada_en IS NULL", "(vigente_hasta IS NULL OR vigente_hasta > now())",
           "(caduca_en IS NULL OR caduca_en > now())",
           "NOT EXISTS (SELECT 1 FROM ofertas p WHERE p.id = ofertas.repetida_de AND p.cerrada_en IS NULL "
           "AND p.estado = 'procesada' AND p.recomendable)")


def _casa_algun_lugar(prefs: Preferencias, lista) -> str:
    """RF-14.33: casa con cualquiera de sus lugares. Un municipio, una provincia o una comunidad casan por el
    código del INE de la oferta, y no si la oferta dice que es de otro país (una «Canada» leída como La
    Cañada). Una oferta sin lugar reconocido casa solo por su país; «España» vale también para las que
    tienen lugar de España."""
    tipos = ("municipio", "provincia", "comunidad", "pais")
    codigos = {t: [x.codigo for x in prefs.lugares if x.tipo == t] for t in tipos}
    for x in prefs.lugares:  # una comarca vale por los municipios de su lista oficial
        if x.tipo == "comarca":
            codigos["municipio"] += lugar.municipios_de_comarca(x.codigo)
    en_espana = "(pais IS NULL OR pais = 'ES')"
    partes = [f"({columna}_ine = ANY({lista('lugar_' + tipo, codigos[tipo])}) AND {en_espana})"
              for tipo, columna in (("municipio", "municipio"), ("provincia", "provincia"),
                                    ("comunidad", "comunidad")) if codigos[tipo]]
    if codigos["pais"]:
        pais = f"pais = ANY({lista('lugar_pais', codigos['pais'])})"
        if "ES" in codigos["pais"]:
            pais = f"({pais} OR (pais IS NULL AND comunidad_ine IS NOT NULL))"
        partes.append(pais)
    if any(x.tipo == "remoto" for x in prefs.lugares):
        partes.append("(modalidad = 'remoto' OR remoto IS TRUE OR pais = 'REMOTO')")
    return "(" + " OR ".join(partes) + ")"


@dataclass(frozen=True)
class Consulta:
    sql: str
    parametros: dict = field(default_factory=dict)


def buscar_ofertas(prefs: Preferencias, taxonomia: Taxonomia | None = None, *,
                   excluir_ids: list[int] | tuple[int, ...] = (), limite: int | None = None,
                   alertas: bool = True) -> Consulta:
    condiciones: list[str] = []
    p: dict = {}

    def lista(nombre: str, valores: list) -> str:
        p[nombre] = list(valores)
        return f"CAST(:{nombre} AS text[])"

    def frases(nombre: str, terminos: list[str]) -> str | None:
        """Condición «el título contiene alguno». Los puestos llegan ya con sus otras formas."""
        normalizados = [n for n in dict.fromkeys(normalizar_titulo(t) for t in terminos) if n]
        if not normalizados:
            return None
        p[nombre] = [f"% {v} %" for n in normalizados for v in variantes_genero(n)]
        return f"((' ' || coalesce(titulo_norm, '') || ' ') LIKE ANY(CAST(:{nombre} AS text[])))"

    # RF-12.4c: también sus otras formas (no las de los excluidos); las genéricas, con RF-12.9.
    buscados = [f for puesto in prefs.puestos for f in otras_formas(puesto, prefs.sinonimos.get(puesto, ()))]
    concretos = frases("puestos", [t for t in buscados if not es_generico(t)])
    genericos = frases("genericos", [t for t in buscados if es_generico(t)])
    if genericos and taxonomia is not None:
        p["familia_perfil"] = taxonomia.familia
        genericos = f"({genericos} AND (familia IS NULL OR familia = :familia_perfil))"
    casan = [c for c in (concretos, genericos) if c]
    casa_puesto = f"({' OR '.join(casan)})" if casan else None
    por_puesto = []
    if prefs.familias:
        por_puesto.append(f"(familia IS NULL OR familia = ANY({lista('familias', prefs.familias)}))")
    if casa_puesto:
        por_puesto.append(casa_puesto)
    if por_puesto:
        condiciones.append("(" + " OR ".join(por_puesto) + ")")
    casa_excluido = frases("excluidos", prefs.excluidos)
    if casa_excluido:
        condiciones.append(f"NOT {casa_excluido}")
    if prefs.sectores:
        condiciones.append(f"(sector IS NULL OR sector = ANY({lista('sectores', prefs.sectores)}))")
    if prefs.niveles:
        condiciones.append("(nivel IS NULL OR nivel = 'sin_especificar' OR "
                           f"nivel = ANY({lista('niveles', prefs.niveles)}))")
    # RF-14.41: sin el dato, la oferta pasa, salvo con «solo las que lo dicen».
    for columna, grupo, dicho in (("tipo_contrato", "contratos", prefs.solo_contrato_dicho),
                                  ("jornada", "jornadas", prefs.solo_jornada_dicha)):
        valores = getattr(prefs, grupo)
        casa = f"{columna} = ANY({lista(grupo, valores)})" if valores else None
        if dicho:
            condiciones.append(casa or f"{columna} IS NOT NULL")
        elif casa:
            condiciones.append(f"({columna} IS NULL OR {casa})")
    if prefs.paises:
        extra = " OR remoto IS TRUE" if "REMOTO" in prefs.paises else ""
        condiciones.append("(pais IS NULL OR pais = 'REMOTO' OR "
                           f"pais = ANY({lista('paises', prefs.paises)}){extra})")
    if prefs.idiomas:
        condiciones.append("(idiomas_norm IS NULL OR cardinality(idiomas_norm) = 0 OR "
                           f"idiomas_norm && {lista('idiomas', prefs.idiomas)})")
    if prefs.solo_salario:
        condiciones.append("salario_publicado IS NOT FALSE")
    if prefs.sueldo_minimo is not None:
        p["sueldo_minimo"] = prefs.sueldo_minimo
        condiciones.append("((salario_anual_eur_min IS NULL AND salario_anual_eur_max IS NULL) OR "
                           "coalesce(salario_anual_eur_max, salario_anual_eur_min) >= :sueldo_minimo)")
    if prefs.solo_remoto:
        condiciones.append("modalidad = 'remoto'")
    if prefs.lugares:
        condiciones.append(_casa_algun_lugar(prefs, lista))
    # RF-10.6g (sustituye a RF-7.1f): con «Incluir las ofertas que añado», las propias pasan siempre, sin
    # filtros ni «recomendable» (llevan el aviso del auditor, RF-5.3e); sin ella, no salen.
    # RF-11.36e: las de sus alertas pasan los filtros como las del catálogo, no la regla de las añadidas (la
    # RLS solo le deja ver las suyas). Sin `alertas` quedan fuera: no se envían solas (RF-11.36f).
    origen = "(usuaria_id IS NULL OR alerta_portal IS NOT NULL)" if alertas else "usuaria_id IS NULL"
    del_catalogo = " AND ".join([origen, "recomendable", *VIGENTE, *condiciones])
    anadidas = "(usuaria_id IS NOT NULL AND alerta_portal IS NULL)"
    donde = ["estado = 'procesada'",
             f"({anadidas} OR ({del_catalogo}))" if prefs.incluir_propias else del_catalogo]
    if excluir_ids:
        p["excluir_ids"] = list(excluir_ids)
        donde.append("NOT (id = ANY(CAST(:excluir_ids AS int[])))")

    orden = ["creada_en DESC", "id DESC"]
    if prefs.orden == "compatibles":
        puntos = []
        if taxonomia is not None:
            p["t_familia"], p["t_sector"], p["t_nivel"] = taxonomia.familia, taxonomia.sector, taxonomia.nivel
            puntos += ["(CASE WHEN familia = :t_familia THEN 3 ELSE 0 END)",
                       "(CASE WHEN sector = :t_sector THEN 2 ELSE 0 END)",
                       "(CASE WHEN nivel = :t_nivel THEN 1 ELSE 0 END)"]
        if casa_puesto:
            puntos.append(f"(CASE WHEN {casa_puesto} THEN 2 ELSE 0 END)")
        if prefs.familias:
            puntos.append("(CASE WHEN familia = ANY(CAST(:familias AS text[])) THEN 2 ELSE 0 END)")
        if puntos:
            orden.insert(0, "(" + " + ".join(puntos) + ") DESC")

    sql = ("SELECT id, (salario_anual_eur_min IS NOT NULL OR salario_anual_eur_max IS NOT NULL) "
           "AS sueldo_comparable FROM ofertas WHERE " + " AND ".join(donde)
           + " ORDER BY " + ", ".join(orden))
    if limite is not None:
        p["limite"] = limite
        sql += " LIMIT :limite"
    return Consulta(sql=sql, parametros=p)
