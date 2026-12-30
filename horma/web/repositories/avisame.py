"""Tablas de «Avísame» (spec 021): solo con la sesión del sistema."""
from datetime import date, datetime

from sqlalchemy import text

HOY = "(now() AT TIME ZONE 'Europe/Madrid')::date"
CONTADORES = ("clics", "correos", "confirmados")


def contar(s, contador: str, plan: str, dia: date | None = None, n: int = 1) -> None:
    assert contador in CONTADORES
    s.execute(text(
        f"insert into avisos_venta_dias (dia, plan, {contador}) values (coalesce(:d, {HOY}), :p, :n) "
        f"on conflict (dia, plan) do update set {contador} = avisos_venta_dias.{contador} + :n"),
        {"d": dia, "p": plan, "n": n})


def reservar_correo(s, plan: str, tope: int) -> date | None:
    """Cuenta un correo de confirmación de hoy si quedan; devuelve el día, o None con el tope gastado."""
    s.execute(text("select pg_advisory_xact_lock(hashtext('avisame_correos'))"))
    dia, van = s.execute(text(
        f"select {HOY}, coalesce(sum(correos), 0) from avisos_venta_dias where dia = {HOY}")).one()
    if van >= tope:
        return None
    contar(s, "correos", plan, dia)
    return dia


def guardar(s, correo_cifrado: bytes, huella: str, plan: str, version: str) -> bool:
    """Una fila por correo: confirmar otra vez la pone al día. Devuelve si es nueva."""
    return s.execute(text(
        "insert into avisos_venta (correo_cifrado, correo_huella, plan, version_consentimiento) "
        "values (:c, :h, :p, :v) on conflict (correo_huella) do update set correo_cifrado = :c, plan = :p, "
        "version_consentimiento = :v, confirmado_en = now() returning (xmax = 0)"),
        {"c": correo_cifrado, "h": huella, "p": plan, "v": version}).scalar_one()


def leer(s, aviso_id: int):
    return s.execute(text("select correo_cifrado, plan from avisos_venta where id = :i"),
                     {"i": aviso_id}).one_or_none()


def reclamar(s) -> int | None:
    """La siguiente sin intentar, marcada antes de enviar: nunca se intenta dos veces (RF-21.54)."""
    return s.execute(text(
        "update avisos_venta set enviando_en = now() where id = (select id from avisos_venta "
        "where enviando_en is null order by id limit 1 for update skip locked) "
        "returning id")).scalar_one_or_none()


def borrar_avisado(s, aviso_id: int) -> None:
    s.execute(text("delete from avisos_venta where id = :i"), {"i": aviso_id})


def por_avisar(s) -> dict:
    return dict(s.execute(text(
        "select count(*) filter (where enviando_en is null) as por_avisar, "
        "count(*) filter (where enviando_en is not null) as sin_salir from avisos_venta")).mappings().one())


def borrar(s, huella: str) -> None:
    s.execute(text("delete from avisos_venta where correo_huella = :h"), {"h": huella})


def borrar_vencidos(s, ahora: datetime) -> int:
    return s.execute(text("delete from avisos_venta where confirmado_en < :a - interval '6 months'"),
                     {"a": ahora}).rowcount


def totales(s) -> list[dict]:
    """Los dos planes, siempre, con lo contado desde el principio (RF-21.58)."""
    filas = s.execute(text(
        "select p.plan, coalesce(sum(d.clics), 0) as clics, coalesce(sum(d.correos), 0) as correos, "
        "coalesce(sum(d.confirmados), 0) as confirmados from (values ('pase'), ('paquete')) as p(plan) "
        "left join avisos_venta_dias d on d.plan = p.plan group by p.plan order by p.plan = 'paquete'"))
    return [dict(f) for f in filas.mappings()]
