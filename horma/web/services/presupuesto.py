"""El margen de una usuaria (spec 017, RF-17.5 a 17.8): un solo cálculo, al encolar y al empezar cada tarea.
Es el menor de lo que queda del día, del periodo y, en lo que Horma hace sola con pase, de su tope propio; una
candidatura que aún no ha contado exige además cupo. Los topes salen de `planes` y de `ajustes_sistema`."""
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from horma.web.repositories import tareas

MIN_USD = 0.01  # por debajo de esto no merece la pena lanzar una tarea
TEXTO = "Hoy ya hemos trabajado todo lo posible para ti. Mañana seguimos."
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


@dataclass(frozen=True)
class Periodo:
    plan: str          # «gratuito» o «pase»
    desde: object      # timestamptz
    fin: date          # día de Madrid en que acaba el pase o empieza el mes siguiente
    dia: date          # hoy en Madrid


@dataclass(frozen=True)
class Margen:
    usd: float
    plan: str
    motivo: str | None = None   # sin margen: «cupo», «periodo», «dia» o «sola»
    vuelve: date | None = None
    candidaturas: int = 0       # las que entran en el plan, para el aviso
    cupo: int | None = None     # las que le quedan; solo al preguntar por una candidatura


class SinPresupuesto(Exception):
    """No queda margen: no se encola nada (RF-17.23). Lleva el motivo y el día en que vuelve."""

    def __init__(self, mensaje: str = TEXTO, motivo: str = "dia", vuelve: date | None = None):
        super().__init__(mensaje)
        self.motivo, self.vuelve = motivo, vuelve


class CuentaCerrada(SinPresupuesto):
    """Con la baja pedida no se trata ningún dato suyo: no se encola nada (RF-15.10)."""


def fecha(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]}"


def euros(cent: int) -> str:
    """Un importe en céntimos, con IVA, como se escribe a la usuaria (spec 019)."""
    return f"{cent // 100},{cent % 100:02d} €"


def mensaje(m: Margen) -> str:
    """El texto de la usuaria (RF-17.16 y 17.17): candidaturas y fechas, nunca dinero."""
    if m.motivo == "cupo":
        if m.plan == "pase":
            return (f"Has usado las {m.candidaturas} candidaturas de tu pase. "
                    "Todo lo que has hecho sigue aquí.")
        return "Preparamos tu CV y tu carta para esta oferta, con la cita de cada línea."
    if m.motivo == "periodo":
        if m.plan == "pase":
            return ("Con tu pase ya hemos trabajado todo lo posible para ti. Tu pase acaba el "
                    f"{fecha(m.vuelve)}. Todo lo que has hecho sigue aquí.")
        return (f"Este mes ya hemos trabajado todo lo posible para ti. Seguimos el {fecha(m.vuelve)}. "
                "Todo lo que has hecho sigue aquí.")
    return TEXTO


def periodo(s: Session, usuaria_id: int) -> Periodo:
    """El pase en vigor o el mes natural de Madrid (RF-17.4)."""
    f = s.execute(text(
        "select plan, desde, (hasta at time zone 'Europe/Madrid')::date as fin, "
        "(now() at time zone 'Europe/Madrid')::date as dia from periodo_usuaria(:u, now())"),
        {"u": usuaria_id}).one()
    return Periodo(f.plan, f.desde, f.fin, f.dia)


def puede_puntuar(s: Session, usuaria_id: int) -> bool:
    """La compatibilidad es de pago: pase en vigor o saldo de paquete (RF-17.1c, 17.11b)."""
    return periodo(s, usuaria_id).plan == "pase" or \
        s.execute(text("select saldo_paquete(:u)"), {"u": usuaria_id}).scalar_one() > 0


def las_del_gratuito(s: Session, usuaria_id: int) -> int | None:
    """Cuántas ofertas puntúa el gratuito la única vez (RF-17.11b); `None` si no está en el gratuito."""
    if periodo(s, usuaria_id).plan != "gratuito":
        return None
    return int(s.execute(
        text("select valor from ajustes_sistema where clave = 'gratuito_puntuar'")).scalar_one())


def margen(s: Session, usuaria_id: int, tipo: str, sola: bool = False,
           candidatura_id: int | None = None) -> Margen:
    p = periodo(s, usuaria_id)
    f = s.execute(text(
        "select pl.*, saldo_paquete(:u) as saldo, "
        "coalesce((select del_pase from consumo where usuaria_id = :u and periodo_desde = :d), 0) "
        "as del_pase, "
        "coalesce((select de_paquete from consumo where usuaria_id = :u and periodo_desde = :d), 0) "
        "as de_paquete, "
        "(select valor from ajustes_sistema where clave = 'paquete_usd') as paquete_usd, "
        "(select valor from ajustes_sistema where clave = 'paquete_candidaturas') as paquete_n, "
        "gasto_periodo_usuaria(:u, :d) as del_periodo "
        "from planes pl where pl.clave = :plan"),
        {"u": usuaria_id, "d": p.desde, "plan": p.plan}).one()
    # Cada candidatura de paquete, la que queda o la gastada en el periodo, trae su margen (RF-17.1c).
    extra = float(f.paquete_usd) / max(1, float(f.paquete_n)) * (f.saldo + f.de_paquete)
    tope_dia = f.tope_dia_paquete_usd if f.saldo else f.tope_dia_usd
    quedan = {"periodo": float(f.tope_periodo_usd) + extra - float(f.del_periodo),
              "dia": float(tope_dia) - tareas.gasto_hoy(s, usuaria_id)}
    if sola and p.plan == "pase":   # las 10 del gratuito las acota su número (RF-17.12)
        quedan["sola"] = float(f.puntuar_dia_usd) - float(
            s.execute(text("select gasto_sola_hoy(:u)"), {"u": usuaria_id}).scalar_one())
    cupo = None
    if tipo == "candidatura":
        cupo = _cupo(s, usuaria_id, f, candidatura_id)
    manana = p.dia + timedelta(days=1)
    vuelve = {"periodo": p.fin, "cupo": p.fin, "dia": manana, "sola": manana}
    motivo = "cupo" if cupo is not None and cupo <= 0 else next(
        (k for k in ("periodo", "dia", "sola") if quedan.get(k, MIN_USD) < MIN_USD - 1e-9), None)
    usd = 0.0 if motivo else round(min(quedan.values()), 6)
    return Margen(usd, p.plan, motivo, vuelve.get(motivo), f.candidaturas_periodo, cupo)


def _cupo(s: Session, usuaria_id: int, f, candidatura_id: int | None) -> int | None:
    """Candidaturas que le quedan, contando las que se están preparando (RF-17.7). `None`: esta ya contó y
    rehacerla no gasta cupo (RF-17.9)."""
    if candidatura_id is not None and s.execute(
            text("select 1 from candidaturas where id = :i and contada_en is not null"),
            {"i": candidatura_id}).first():
        return None
    preparandose = s.execute(text(
        "select count(*) from candidaturas where usuaria_id = :u and preparacion = 'en_curso' "
        "and contada_en is null and id is distinct from :i"),
        {"u": usuaria_id, "i": candidatura_id}).scalar_one()
    return max(0, f.candidaturas_periodo - f.del_pase) + f.saldo - preparandose


def exigir(s: Session, usuaria_id: int, tipo: str, sola: bool = False,
           candidatura_id: int | None = None) -> float:
    """El margen en USD o `SinPresupuesto` con su texto."""
    m = margen(s, usuaria_id, tipo, sola, candidatura_id)
    if m.motivo:
        raise SinPresupuesto(mensaje(m), m.motivo, m.vuelve)
    return m.usd


def encolar(s: Session, usuaria_id: int, tipo: str, entidad_id: int, tope_tipo: float,
            tope_reintentos: int, sola: bool = False, limite: int | None = None) -> int:
    """Único punto de encolado de las tareas de una usuaria. El tope de la tarea es su margen, sin pasar del
    tope de su tipo (la red de seguridad de RT-14)."""
    if s.execute(text("select cuenta_cerrada(:u)"), {"u": usuaria_id}).scalar_one():
        raise CuentaCerrada("Tu cuenta está cerrada.")
    queda = exigir(s, usuaria_id, tipo, sola, entidad_id if tipo == "candidatura" else None)
    return tareas.encolar(s, usuaria_id, tipo, entidad_id, min(tope_tipo, queda), tope_reintentos, sola,
                          limite)


def encolar_oferta_propia(s: Session, usuaria_id: int, oferta_id: int, tope_tipo: float,
                          tope_reintentos: int) -> int:
    """El análisis de una oferta que ella añadió es una tarea del sistema (sin usuaria), pero gasta de su
    margen: `gastos_usuaria` lo cuenta por la dueña de la oferta."""
    queda = exigir(s, usuaria_id, "procesar_oferta")
    return tareas.encolar(s, None, "procesar_oferta", oferta_id, min(tope_tipo, queda), tope_reintentos)


def contar(s: Session, usuaria_id: int, candidatura_id: int) -> None:
    """Una candidatura cuenta una sola vez, la primera que queda preparada (RF-17.9): del pase mientras le
    queden y después del paquete. El contador vive en `consumo`: borrarla no la devuelve (RF-17.10)."""
    nueva = s.execute(text(
        "update candidaturas set contada_en = now() where id = :i and contada_en is null "
        "and preparacion in ('lista', 'pendiente_de_ti') returning id"), {"i": candidatura_id}).first()
    if not nueva:
        return
    p = periodo(s, usuaria_id)
    del_pase, saldo = s.execute(text(
        "select candidaturas_periodo - coalesce((select del_pase from consumo where usuaria_id = :u "
        "and periodo_desde = :d), 0), saldo_paquete(:u) from planes where clave = :plan"),
        {"u": usuaria_id, "d": p.desde, "plan": p.plan}).one()
    # Sin saldo de paquete (el pase acabó mientras se preparaba), no se deja el saldo en negativo.
    de = "paquete" if del_pase <= 0 and saldo > 0 else "pase"
    s.execute(text(
        "insert into consumo (usuaria_id, periodo_desde, del_pase, de_paquete) values (:u, :d, :p, :q) "
        "on conflict (usuaria_id, periodo_desde) do update "
        "set del_pase = consumo.del_pase + excluded.del_pase, "
        "de_paquete = consumo.de_paquete + excluded.de_paquete"),
        {"u": usuaria_id, "d": p.desde, "p": int(de == "pase"), "q": int(de == "paquete")})
    s.execute(text("update candidaturas set contada_de = :de where id = :i"), {"de": de, "i": candidatura_id})
