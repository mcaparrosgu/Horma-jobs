---
type: plan
title: simplificacion — Plan técnico
description: Plan del bloque S11 (lo que sobra, F26) — quitar LangGraph y el código de reserva, ordenar la cola, Ofertas sin esperas en fila y dos arreglos internos, en cuatro ramas y a 0 USD. El plan de S1 a S10, ya construido, está archivado (D-168) en el historial de git.
tags: [plan, simplificacion, arquitectura]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md, ../constitution.md]
generated: { at: 2026-11-21 }
verified: { by: human, at: 2026-11-21 }
stale_after: null
---

# simplificacion — Plan

**S1 a S10,** ya construidos: archivado el 30-nov (D-168); la versión completa está en el historial de git. Lo vigente
está en la [spec](./spec.md); las decisiones de diseño de S9 y S10, en sus apartados «Decisiones de diseño».

## S11 · Lo que sobra (F26)
**Propuesta del 12-dic, pendiente de la firma de Mar** (T76). Rutas relativas a `horma/`, de `4840768`. Las tareas, en
[tasks.md](./tasks.md).

### Piezas
| Pieza | Dónde | Qué cambia |
|---|---|---|
| Motor | `flows/grafo.py`, `web/checkpointer.py` | Se borran |
| | `flows/registry.py`, `flows/candidatura.py`, `flows/base.py`, `config.py` | Fuera `impl`, `crear_grafo`, `CLAVES_ESTADO`, `.destinos`, `horma_flow_impl` y el `hilo` de `run` y `reanudar` |
| | `web/queue/worker.py` (`_Candidatura.ejecutar`), `web/services/candidaturas.py` (`_entregar` y los `borrar_hilo`) | `crear_flujo("candidatura", …)` directo; `reanudar` recibe el estado completo |
| | `cli.py` (`evals correr --flujo`), `.github/workflows/ci.yml` (una pasada de `cv --simulado` y el `env`), contrato de import-linter en `pyproject.toml` | Fuera |
| Dependencias | `pyproject.toml`, `uv.lock` | Fuera `langgraph` y `langgraph-checkpoint-postgres`; **PyYAML pasa a declararse** en las de desarrollo (tres tests la usan y llegaba con ellas). `uv lock --system-certs` |
| Privacidad | `web/privacidad/registro.py`, `web/services/cuenta.py` | Fuera las tres tablas y la vía «hilo»; el ZIP pide el PDF que falte a `documento_pdf` |
| Un agente por oferta | `agents/{extractor,clasificador,auditor}_oferta`, `agents/registry.py`, `flows/procesar_oferta.py`, `web/queue/lotes.py`, `evals.py`, `config.py` | Se borran los tres y `un_agente`; `SalidaAuditor` pasa a `procesar_oferta.py` (contrato interno de `componer`) |
| CV base | `agents/generador_cv_base`, `flows/generar_cv_base.py`, `tools/elegir_cv_base.py`, `tools/cv_base_afectado.py`, `evals/cv-base`, `evals/umbrales.json`, `evals.py` | Se borran. El primer paso del flujo pasa a llamarse `empezar` (prepara el estado) |
| | `web/repositories/perfiles.py`, `repositories/candidaturas.py`, `tools/visibilidad_cv.py` | Solo las funciones sin llamador; `otros_resumenes`, `clave_experiencia`, `normalizar` y la lectura de candidaturas antiguas se quedan |
| Flujo en línea | `config.py`, `routers/ingesta.py`, `routers/ofertas.py`, `services/ofertas.py` | Fuera `procesar_en_linea` y el ajuste |
| Cola | Migración: `CREATE OR REPLACE FUNCTION reclamar_tarea()` | `ORDER BY` sin dueña al final; `analizar_estilo` al final de las de dueña, salvo candidatura pendiente de la misma; `id` |
| Ofertas | `web/static/ofertas.js`, `comun.js` | `Promise.all` en la carga; el perfil que ya pide la cabecera se comparte; `seguirPuntuacion` y `sondearAnadidas` solo recargan la lista si hay tanda nueva o al acabar |
| `worker` | `web/queue/worker.py` | Una lista `PERIODICAS` y una función en vez de nueve `comprobar_*` y nueve variables |
| Cliente | `llm/gateway.py` | El cliente de Anthropic se guarda por clave; lo usa también `queue/lotes.py` |

### Datos (el número, al fusionar; detrás de la 0064)
- **`s11_sin_langgraph`:** `DROP TABLE` de las cuatro tablas; `cv_pdf` y `carta_pdf` a nulo en `candidaturas` y en los
  `envios` en `en_tanda` o `pendiente_de_ti`. El `downgrade` recrea las tablas vacías, con sus
  permisos y la política `por_hilo`; **lo borrado no vuelve.**
- **La 0008** crea las tablas con SQL fijo (el final de la librería), sin importarla. La 0054 no se toca.
- **`s11_cola`:** la función nueva; el `downgrade`, la de la 0046.
- Antes de aplicarlas en la Horma de Mar, copia de la base, como siempre.

### Ramas y orden
1. `sin-langgraph` (A): primero, porque arregla el PDF y borra copias del CV **antes de mudar datos a OVH** (018, T18).
2. `esperas` (A): cola, Ofertas, `worker` y cliente. Tras #138 y #139, que tocan `worker.py` y `ofertas.js`.
3. `sin-cv-base` (A): CV base y flujo en línea.
4. `un-agente-oferta` (B, propuesto): solo los tres agentes y sus ~28 archivos de tests. Cruces con la 3, pequeños:
   `agents/registry.py`, `evals.py`, `config.py` y `tests/conftest.py`.

### Cuándo (lo decide Mar; aquí, la propuesta)
Entre el 16 y el 20-dic hay 5 días, y el 16 empieza fusionando #138 (con conflictos) y #139. Todo estimado, sin medir:

| Trabajo | Días | Propuesta |
|---|---|---|
| Fusionar #138 y #139 | 0,5 | A, 16-dic |
| `sin-langgraph` | 1-1,5 | A, 16 a 18-dic |
| `esperas` | 1,5 | A, 18 a 19-dic |
| `sin-cv-base` | 1 | A, 20-dic |
| `un-agente-oferta` | 1-1,5 | **Carril B**, mientras espera el VPS (D-357); D-355 le quitó trabajo |
| `matcher`, con las tandas de 10 (hallazgo 3) | 2 | **Carril B**, antes de las cinco personas |

Así **la 020 no se mueve del 21-dic.** Aviso: sus ~12 días no caben en los 10 que hay hasta el 3-ene (24, 25 y 31-dic y
1-ene, libres): acabaría hacia el 5-ene, y el correo de ofertas (015, bloque N, 2 días) iría justo antes del cobro (7-ene).

### Documentación: qué dice cada sitio al construirlo
Se cambia en el mismo PR que quita la pieza, no antes: hasta entonces describen el código de verdad.

| Sitio | Texto nuevo |
|---|---|
| `constitution.md`, «Stack» | «LangGraph (fase 4)» → «flujos propios en Python, sin motor externo (`PlainFlow`; D-356)» |
| `system.md`, RT-12 | «Los flujos DEBERÁN depender de la interfaz `Flow` y no de su implementación (`PlainFlow`). La interfaz admite pausas: el flujo se para antes de un paso y `reanudar` lo continúa con el estado que se le pasa (en `candidatura`, antes de `entregar`). \| Suite de flujos» |
| `system.md`, resto | Líneas de `LangGraphFlow`, checkpointer, flujo en línea, lista y cuenta de agentes |
| `prd.md`, sección 4 | Al firmar (T76): una línea en el paso 12, que el bloque S11 de la spec 010 va antes. Al construir: la mención de los puntos de control (paso 4) |
| 004 (RF-4.1 a 4.3e), 015 (RF-15.8, 15.14 y 15.23), 018 (conexiones) | «Sustituido por RF-10.19»; el resto del texto, como historial |
| 000, 001, 002, 003, 005 y 007 | «Sustituido por RF-10.20» donde un requisito pida un agente borrado |
| README, `.env.example`, `.env.produccion.example` | Fuera LangGraph, `HORMA_FLOW_IMPL`, `HORMA_FLUJO_EN_LINEA`, `HORMA_OFERTA_UN_AGENTE` y los del CV base |
| `docs/revision-lineas-rojas.md` | Fuera las filas de los cuatro agentes borrados. Mar la vuelve a firmar en el paso 9 (D-343) |

### Coste
0 € al mes y 0 USD de evals (proveedor simulado). Cada candidatura cuesta lo mismo.

### Riesgos
- **Lo que no se deshace:** las cuatro tablas. Los PDF vaciados se rehacen del texto; el contacto será el de hoy, no el
  del día en que se aprobó.
- **Una candidatura a medias durante la actualización** empieza de cero (~0,16 USD). Se actualiza con la cola vacía.
- **Los ~28 archivos de tests** pasan de tres respuestas simuladas a una: se cambia la respuesta, no lo que comprueban.
- **Una tarea del sistema podría esperar** si una usuaria encadena muchas. Con cinco `worker` y topes por usuaria, no
  preocupa; `/salud/cola` avisaría.
