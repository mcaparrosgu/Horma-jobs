"""Por qué la primera versión de una candidatura no se da por buena (spec 017, D-320). GASTA saldo.

Corre el flujo hasta el primer juicio (sin pagar la vuelta) con personas y ofertas inventadas y apunta qué
la dispara: comprobaciones de código, palabras ATS, panel o juez. Se para antes de pasar de `--tope` USD.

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


def hasta_el_juicio(estado: dict, proveedor) -> dict:
    d = definicion(proveedor)
    paso = d.inicio
    while True:
        estado = d.pasos[paso](estado)
        if paso == "juzgar":
            return estado
        destino = d.aristas[paso]
        paso = destino if isinstance(destino, str) else destino(estado)


def resumen(e: dict) -> dict:
    return {"rehacer": e["rehacer"], **{k: e[k] for k in MOTIVOS}, "problemas_juez": e["problemas_juez"],
            "cv": e["cv_contenido"], "carta": e["carta_contenido"]}


def _simulado(entrada: dict) -> ProveedorSimulado:
    """Las respuestas simuladas del set `cv`: prueban el recorrido, no miden nada."""
    s = SETS["cv"]
    esperado = s.esperado.model_validate({"tipo": "flujo", "cv_base_id": None})
    return ProveedorSimulado(s.simuladas(esperado, entrada))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--salida", required=True, type=Path)
    p.add_argument("--tope", type=float, default=0.65)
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
                fila = {"caso": nombre, **resumen(hasta_el_juicio(_estado_candidatura(entrada), proveedor))}
        except Exception as e:  # noqa: BLE001 - un caso que falla no tira los ya pagados
            fila = {"caso": nombre, "error": f"{type(e).__name__}: {e}"[:300]}
        coste = sum(x.coste for x in llamadas)
        total, caro = total + coste, max(caro, coste)
        fila["coste"] = {x.agente: round(x.coste, 4) for x in llamadas}
        filas.append(fila)
        disparan = [k for k in MOTIVOS if fila.get(k)]
        disparan += sorted({f"juez:{x['documento']}:{x['tipo']}" for x in fila.get("problemas_juez", [])})
        cuenta.update(disparan)
        a.salida.write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{nombre}: rehacer={fila.get('rehacer', fila.get('error'))} {coste:.4f} USD {disparan}")
    print(f"Total {total:.4f} USD en {len(filas)} casos. Disparadores: {dict(cuenta.most_common())}")


if __name__ == "__main__":
    main()
