"""Qué pasa con cada candidatura, de principio a fin (spec 017, RF-17.38). GASTA saldo.

Corre el flujo hasta `componer` con personas y ofertas inventadas y apunta, por caso: qué dispara la vuelta,
si retoca o rehace, cuántos trozos, qué queda sin arreglar y el coste por agente. Se para antes de pasar de
`--tope` USD.

    uv run python scripts/diagnostico_segunda_vuelta.py --salida diagnostico.json [--simulado]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from horma.evals import SETS, _entrada_cv, _estado_candidatura
from horma.flows.candidatura import definicion
from horma.llm import metricas
from horma.llm.simulado import ProveedorSimulado

EVALS = Path(__file__).resolve().parent.parent / "evals" / "cv"
MOTIVOS = ("errores_cv", "errores_formato", "palabras_sugeridas", "errores_carta", "panel_cv", "panel_carta")

# Personas inventadas con un CV largo, como el de quien lleva años trabajando (los de `evals/cv` son cortos).
LARGOS = {
    "tecnica": """# Experiencia
## Analista de datos · Distribuciones Albor · marzo de 2021 a junio de 2026
- Construí los informes semanales de ventas de 42 tiendas en Power BI.
- Pasé la previsión de pedidos de hojas de cálculo a un modelo en Python; las roturas bajaron un 12 %.
- Escribí las consultas SQL sobre un almacén de más de 30 tablas.
- Formé a 6 personas de tienda en la lectura de los informes.
- Automaticé el cierre mensual, que pasó de tres días a medio.

## Administrativa de operaciones · Logística Brisa · enero de 2018 a febrero de 2021
- Controlé las incidencias de transporte de unas 200 entregas al día.
- Mantuve el inventario en SAP y preparé los recuentos trimestrales.
- Redacté el procedimiento de devoluciones que se usó en los dos almacenes.
- Atendí por teléfono y correo a los transportistas en español e inglés.

## Dependienta · Librería Nube · septiembre de 2015 a diciembre de 2017
- Atendí en tienda, cobré en caja y gestioné los pedidos a editoriales.
- Organicé las presentaciones mensuales de libros.

# Formación
## Grado en Estadística · Universidad de Valencia · 2018 a 2023
## Curso de análisis de datos con Python (200 horas) · Centro Formativo Ribera · 2020

# Competencias
SQL, Python, pandas, Power BI, Excel avanzado, SAP, Git.

# Idiomas
Español nativo. Inglés B2. Valenciano C1.
""",
    "oficios": """# Experiencia
## Jefa de turno · Residencial Los Olmos · abril de 2022 a octubre de 2026
- Organicé los turnos de 14 auxiliares en una residencia de 80 plazas.
- Revisé a diario los registros de medicación y de cambios posturales.
- Hice la acogida de las 9 personas que entraron en el equipo.
- Hablé con las familias en las visitas y apunté sus quejas.

## Auxiliar de enfermería · Clínica Miramar · junio de 2017 a marzo de 2022
- Cuidé a pacientes de planta de traumatología: higiene, movilización y comidas.
- Preparé las habitaciones de ingreso y las altas.
- Repuse los carros de curas y avisé de las faltas de material.

## Camarera de piso · Hotel Dunas · mayo de 2014 a mayo de 2017
- Limpié y preparé entre 14 y 18 habitaciones por turno.
- Controlé la lencería de dos plantas.

# Formación
## Técnico en Cuidados Auxiliares de Enfermería · IES La Marina · 2015 a 2017
## Manipulador de alimentos · Academia Faro · 2019

# Competencias
Movilización de pacientes, registro en programa de residencias, trato con familias.

# Idiomas
Español nativo. Inglés A2.
""",
}


def _oferta(titulo: str, empresa: str, sector: str, requisitos: list[str]) -> dict:
    base = json.loads((EVALS / "ofertas" / "camarera-bar-luna.json").read_text(encoding="utf-8"))
    base.update(titulo=titulo, empresa=empresa, ubicacion="Valencia", requisitos=requisitos, idiomas=[])
    base["taxonomia"] = {**base["taxonomia"], "sector": sector, "stack": []}
    return base


def casos() -> list[tuple[str, dict]]:
    """Primero los CV largos (los que más se parecen a uno real); detrás, los del set `cv`."""
    largas = [
        ("tecnica-datos", "tecnica", _oferta("Analista de datos", "Grupo Marisma", "tecnologia",
            ["SQL y Power BI", "Python", "Experiencia en previsión de demanda", "Inglés B2", "dbt"])),
        ("tecnica-operaciones", "tecnica", _oferta("Responsable de operaciones", "Almacenes Cierzo",
            "logistica_transporte", ["Gestión de inventario con SAP", "Mejora de procesos",
                                     "Coordinar un equipo", "Excel avanzado"])),
        ("oficios-coordinadora", "oficios", _oferta("Coordinadora de auxiliares", "Residencia El Pinar",
            "sanidad", ["Título de Cuidados Auxiliares de Enfermería", "Organizar turnos",
                        "Trato con familias", "Carné de conducir"])),
    ]
    salida = []
    base = _entrada_cv(EVALS / "casos" / "24-flujo-camarera-sin-cv-base")
    for nombre, persona, oferta in largas:
        salida.append((nombre, {**base, "cv_maestro": LARGOS[persona], "oferta": oferta, "cvs_base": []}))
    for caso in ("24-flujo-camarera-sin-cv-base", "25-flujo-huecos-jefa-de-sala-sin-cv-base",
                 "28-flujo-condensacion-administrativa-otro-sector",
                 "29-flujo-condensacion-dependienta-otro-sector", "32-flujo-carta-camarera"):
        salida.append((caso[:2] + "-ana", _entrada_cv(EVALS / "casos" / caso)))
    return salida


def hasta_el_final(estado: dict, proveedor) -> dict:
    """El flujo entero salvo los PDF. `primera` guarda lo que se decidió tras el primer juicio."""
    d = definicion(proveedor)
    paso, primera = d.inicio, None
    while True:
        estado = d.pasos[paso](estado)
        if paso == "juzgar" and primera is None:
            primera = {"vuelta": estado["vuelta"], "problemas_juez": list(estado["problemas_juez"]),
                       **{k: list(estado[k]) for k in MOTIVOS}}
        if paso == "componer":
            return {**estado, "primera": primera}
        destino = d.aristas[paso]
        paso = destino if isinstance(destino, str) else destino(estado)


def resumen(e: dict) -> dict:
    plan = e["primera"]["vuelta"]
    return {**e["primera"], "vuelta": {k: plan[k] for k in ("cv", "carta", "saludo")},
            "trozos": plan["trozos"], "cambios": e["cambios"], "preparacion": e["preparacion"],
            "avisos": e["avisos"], "cv": e["cv_contenido"], "carta": e["carta_contenido"]}


def _simulado(entrada: dict) -> ProveedorSimulado:
    """Las respuestas simuladas del set `cv`: prueban el recorrido, no miden nada."""
    s = SETS["cv"]
    esperado = s.esperado.model_validate({"tipo": "flujo", "cv_base_id": None})
    return ProveedorSimulado(s.simuladas(esperado, entrada))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", required=True, type=Path)
    p.add_argument("--tope", type=float, default=1.0)
    p.add_argument("--simulado", action="store_true")
    a = p.parse_args()
    total, caro, filas, cuenta = 0.0, 0.0, [], Counter()
    for nombre, entrada in casos():
        if total + caro > a.tope:
            print(f"Se para antes de {nombre}: van {total:.4f} USD de {a.tope}.")
            break
        proveedor = _simulado(entrada) if a.simulado else None
        llamadas: list = []
        try:
            with metricas.capturar() as llamadas:
                fila = {"caso": nombre, **resumen(hasta_el_final(_estado_candidatura(entrada), proveedor))}
        except Exception as e:  # noqa: BLE001 - un caso que falla no tira los ya pagados
            fila = {"caso": nombre, "error": f"{type(e).__name__}: {e}"[:300]}
        coste = sum(x.coste for x in llamadas)
        total, caro = total + coste, max(caro, coste)
        por_agente: Counter = Counter()
        for x in llamadas:
            por_agente[x.agente] += x.coste
        fila["coste"] = {k: round(v, 4) for k, v in por_agente.items()}
        filas.append(fila)
        disparan = [k for k in MOTIVOS if fila.get(k)]
        disparan += sorted({f"juez:{x['documento']}:{x['tipo']}" for x in fila.get("problemas_juez", [])})
        cuenta.update(disparan)
        a.salida.write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
        que = (f"{fila['vuelta']} trozos={len(fila['trozos'])} {fila['preparacion']}"
               if "vuelta" in fila else fila.get("error"))
        print(f"{nombre}: {que} {coste:.4f} USD {disparan}")
    media = total / len(filas) if filas else 0.0
    print(f"Total {total:.4f} USD en {len(filas)} casos (media {media:.4f}). "
          f"Disparadores: {dict(cuenta.most_common())}")


if __name__ == "__main__":
    main()
