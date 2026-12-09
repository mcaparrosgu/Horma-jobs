"""La regla de envío (RF-11.3b y 11.3c): ¿sale sola esta oferta? Código puro, sin modelo ni red.

Una oferta entra solo si cumple todo a la vez; si falla algo se queda como oferta normal. Con un requisito
eliminatorio que no consta en el perfil no sale sola: queda «pendiente» de ella (D-179)."""
from collections.abc import Collection
from dataclasses import dataclass

from horma.tools.normalizar_titulo import casa_con_puestos, normalizar_titulo

COMPATIBILIDAD_DE_FABRICA = 75
TOPE_DE_FABRICA, TOPE_MAXIMO = 3, 10
DIAS_SIN_REPETIR_EMPRESA = 90
_FORMAS_JURIDICAS = {"s", "l", "a", "sl", "sa", "slu", "sau", "u"}


@dataclass(frozen=True)
class Puesto:
    titulo: str
    activo: bool


@dataclass(frozen=True)
class Regla:
    compatibilidad_minima: int = COMPATIBILIDAD_DE_FABRICA
    excluidos: tuple[str, ...] = ()   # los términos excluidos de la copia de filtros


@dataclass(frozen=True)
class Candidata:
    """Lo que la regla mira de una oferta. `pasa_filtros` (la copia de «Qué buscas») y `vigente` (RF-14.20)
    los decide la consulta; `portal`, `automatico` y `exige_cuenta`, `resolver_destino`."""

    titulo: str | None
    empresa: str | None
    nota: int | None
    pasa_filtros: bool
    vigente: bool
    portal: str | None
    automatico: bool
    exige_cuenta: bool
    admitido: bool = True
    eliminatorios: tuple[str, ...] = ()
    familia_perfil: str | None = None
    familia_oferta: str | None = None


@dataclass(frozen=True)
class Resultado:
    estado: str          # «entra», «pendiente» o «fuera»
    motivo: str = ""


def empresa_norm(empresa: str | None) -> str:
    """La misma clave para «Bar Luna S.L.» y «BAR LUNA, SL»."""
    return " ".join(p for p in normalizar_titulo(empresa).split() if p not in _FORMAS_JURIDICAS)


def _excluida(empresa: str | None, excluidos: Collection[str]) -> bool:
    nombre = f" {empresa_norm(empresa)} "
    return any((n := normalizar_titulo(x)) and f" {n} " in nombre for x in excluidos)


def entra(oferta: Candidata, regla: Regla, puestos: Collection[Puesto], *,
          recientes: Collection[str] = (), sinonimos: dict[str, list[str]] | None = None) -> Resultado:
    """`recientes`: claves (`empresa_norm`) de las empresas con candidatura suya en los últimos 90 días."""
    def fuera(motivo: str) -> Resultado:
        return Resultado("fuera", motivo)

    if not oferta.pasa_filtros:
        return fuera("filtros")
    if not oferta.vigente:
        return fuera("vigente")
    activos = [p.titulo for p in puestos if p.activo]
    if not casa_con_puestos(oferta.titulo, activos, familia_perfil=oferta.familia_perfil,
                            familia_oferta=oferta.familia_oferta, sinonimos=sinonimos):
        return fuera("puesto")
    if oferta.nota is None or oferta.nota < regla.compatibilidad_minima:
        return fuera("compatibilidad")
    if _excluida(oferta.empresa, regla.excluidos):
        return fuera("empresa_excluida")
    if (clave := empresa_norm(oferta.empresa)) and clave in recientes:
        return fuera("candidatura_reciente")
    if not (oferta.automatico and oferta.portal and oferta.admitido) or oferta.exige_cuenta:
        return fuera("canal")
    if oferta.eliminatorios:
        return Resultado("pendiente", "eliminatorios")
    return Resultado("entra")
