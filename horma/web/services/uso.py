"""Lo que ve la usuaria de su uso (spec 017, U): candidaturas, avisos y fechas. Nunca importes (RF-17.19)."""
from sqlalchemy import Engine, text

from horma.web.db import sesion_de
from horma.web.repositories import candidaturas as repo
from horma.web.repositories import ofertas as repo_ofertas
from horma.web.repositories import tareas as repo_tareas
from horma.web.services import cobro, presupuesto

POCAS = 0.2  # RF-17.15: aviso al quedar el 20 % o menos de las del pase


def uso(engine: Engine, usuaria_id: int, con_cobro: bool = False) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        p = presupuesto.periodo(s, usuaria_id)
        nueva = presupuesto.margen(s, usuaria_id, "candidatura")   # pedir una candidatura
        resto = presupuesto.margen(s, usuaria_id, "puntuar")       # lo demás: sin cupo de por medio
        sola = presupuesto.margen(s, usuaria_id, "recomendar", sola=True)
        f = s.execute(text(
            "select saldo_paquete(:u) as paquete, "
            "coalesce((select del_pase from consumo where usuaria_id = :u and periodo_desde = :d), 0) "
            "as usadas, "
            "(select (max(hasta) at time zone 'Europe/Madrid')::date from pases "
            "where usuaria_id = :u and hasta <= now()) as acabo"),
            {"u": usuaria_id, "d": p.desde}).one()
        gratuito = p.plan == "gratuito"
        con_paquete = f.paquete > 0
        quedan = max(0, nueva.cupo)
        if gratuito and (not con_paquete or nueva.motivo == "cupo"):
            aviso = "sin_plan"
        elif nueva.motivo:
            aviso = "agotadas" if nueva.motivo == "cupo" else nueva.motivo
        elif not gratuito and quedan <= nueva.candidaturas * POCAS:
            aviso = "quedan_pocas"
        else:
            aviso = None
        guardadas = None
        ids = [] if nueva.motivo else repo.guardadas(s)
        if ids:
            abiertas = sum(not repo_ofertas.vigencia_para_redactar(s, repo.oferta_de(s, i))["cerrada"]
                           for i in ids)
            guardadas = {"total": len(ids), "abiertas": abiertas} if abiertas else None
        compra = cobro.productos_de(cobro.valores(s), p.plan, aviso, resto.motivo) if con_cobro else []
        return {
            "plan": p.plan,
            "candidaturas": {"usadas": f.usadas, "total": nueva.candidaturas, "quedan": quedan,
                             "paquete": f.paquete, "pase_hasta": None if gratuito else p.fin,
                             "pase_acabo": f.acabo if gratuito else None},
            "aviso": aviso,
            "margen": resto.motivo,
            "vuelve": resto.vuelve or (nueva.vuelve if nueva.motivo in ("dia", "periodo") else None),
            "puntuar_sola_agotado": sola.motivo == "sola",
            "en_lote": repo_tareas.sin_nota_en_lote(s),   # RF-17.43: las que siguen en un lote sin volver
            "puntuar_ahora": resto.motivo is None and presupuesto.puede_puntuar(s, usuaria_id),
            "guardadas": guardadas,
            "compra": compra or None,   # los botones de compra (spec 019, RF-19.4)
        }
