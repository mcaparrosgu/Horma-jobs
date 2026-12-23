"""Admin › Costes: «Topes por usuaria» y «Uso por usuaria» (spec 017, RF-17.2, 17.24 y 17.25). Solo agregados,
sin identificadores (RF-15.24). Un cambio vale al momento: `presupuesto.margen` los lee cada vez."""
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from horma.web.db import sesion_sistema

PLAN = ("candidaturas_periodo", "tope_periodo_usd", "tope_dia_usd", "tope_dia_paquete_usd", "puntuar_dia_usd")
AJUSTES = ("pase_dias", "paquete_candidaturas", "paquete_usd", "gratuito_puntuar")


def _usd(n: float, entero: bool = False) -> str:
    """«9,40» en lo calculado; «8» o «1,2» en los topes, como están escritos."""
    return (f"{n:g}" if entero else f"{n:.2f}").replace(".", ",")


def _avisos(planes: list[dict], ajustes: dict, coste: float) -> list[str]:
    """RF-17.25: con el coste medido, lo que se promete no cabe en lo que se deja gastar."""
    if coste <= 0:
        return []
    pase = next(p["valores"] for p in planes if p["clave"] == "pase")
    avisos = []
    n, tope = int(pase["candidaturas_periodo"]), pase["tope_periodo_usd"]
    total = n * coste + ajustes["pase_dias"] * pase["puntuar_dia_usd"]
    if total > tope + 1e-9:
        avisos.append(f"Con el coste de ahora, {n} candidaturas y lo que Horma puntúa sola cuestan "
                      f"{_usd(total)} USD por pase: más que el tope del pase ({_usd(tope, True)} USD).")
    n, sube = int(ajustes["paquete_candidaturas"]), ajustes["paquete_usd"]
    if n * coste > sube + 1e-9:
        avisos.append(f"Con el coste de ahora, {n} candidaturas cuestan {_usd(n * coste)} USD: más de lo que "
                      f"sube el tope cada paquete ({_usd(sube, True)} USD).")
    return avisos


def _leer(s: Session) -> dict:
    planes = [{"clave": f["clave"], "nombre": f["nombre"],
               "valores": {k: float(f[k]) for k in PLAN},
               "fabrica": {k: float(f["fabrica"][k]) for k in PLAN}}
              for f in s.execute(text("select * from planes order by clave desc")).mappings()]
    filas = {f.clave: f for f in s.execute(text(
        "select clave, valor, fabrica from ajustes_sistema where clave = any(:c)"), {"c": list(AJUSTES)})}
    return {"planes": planes,
            "ajustes": {k: float(filas[k].valor) for k in AJUSTES},
            "ajustes_fabrica": {k: float(filas[k].fabrica) for k in AJUSTES}}


def valores_publicos(engine: Engine) -> dict[str, int]:
    """Lo que las condiciones de uso dicen de cada plan, con los valores de Admin (spec 019, RF-19.20)."""
    with sesion_sistema(engine) as s:
        topes = _leer(s)
    pase = next(p["valores"] for p in topes["planes"] if p["clave"] == "pase")
    return {"gratuito_puntuar": int(topes["ajustes"]["gratuito_puntuar"]),
            "pase_dias": int(topes["ajustes"]["pase_dias"]),
            "pase_candidaturas": int(pase["candidaturas_periodo"]),
            "paquete_candidaturas": int(topes["ajustes"]["paquete_candidaturas"])}


def resumen(s: Session) -> dict:
    """Para `GET /api/costes`: los topes con sus avisos y el uso agregado."""
    topes = _leer(s)
    uso = s.execute(text("select uso_por_usuaria()")).scalar_one()
    topes["avisos"] = _avisos(topes["planes"], topes["ajustes"], float(uso["coste_candidatura"]))
    return {"topes": topes, "uso": uso}


def guardar_plan(engine: Engine, clave: str, valores: dict) -> bool:
    # Las columnas salen de PLAN, nunca de lo que llega.
    cambios = ", ".join(f"{k} = :{k}" for k in PLAN if k in valores)
    if not cambios:
        return True
    with sesion_sistema(engine) as s:
        return s.execute(text(f"update planes set {cambios} where clave = :clave returning 1"),
                         {**valores, "clave": clave}).first() is not None


def plan_de_fabrica(engine: Engine, clave: str) -> bool:
    cambios = ", ".join(f"{k} = (fabrica->>'{k}')::numeric" for k in PLAN)
    with sesion_sistema(engine) as s:
        return s.execute(text(f"update planes set {cambios} where clave = :clave returning 1"),
                         {"clave": clave}).first() is not None


def guardar_ajustes(engine: Engine, valores: dict) -> None:
    with sesion_sistema(engine) as s:
        for clave in AJUSTES:
            if clave in valores:
                s.execute(text("update ajustes_sistema set valor = :v where clave = :c"),
                          {"v": valores[clave], "c": clave})


def ajustes_de_fabrica(engine: Engine) -> None:
    with sesion_sistema(engine) as s:
        s.execute(text("update ajustes_sistema set valor = fabrica where clave = any(:c)"),
                  {"c": list(AJUSTES)})
