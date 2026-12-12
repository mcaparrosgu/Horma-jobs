---
type: plan
title: simplificacion — Plan técnico
description: Plan del bloque S11 (lo que sobra, F26) — quitar LangGraph y el código de reserva, ordenar la cola, Ofertas sin esperas en fila y dos arreglos internos, en cinco ramas y a 0 USD. El plan de S1 a S10, ya construido, está archivado (D-168) en el historial de git.
tags: [plan, simplificacion, arquitectura]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md, ../constitution.md]
generated: { at: 2026-11-21 }
verified: { by: human, at: 2026-12-12 }
stale_after: null
---

# simplificacion — Plan

**S1 a S10,** ya construidos: archivado el 30-nov (D-168); la versión completa está en el historial de git. Lo vigente
está en la [spec](./spec.md); las decisiones de diseño de S9 y S10, en sus apartados «Decisiones de diseño».

## S11 · Lo que sobra (F26)
**Firmado por Mar el 12-dic** (D-358). Rutas relativas a `horma/`, de `a633528`. Las tareas, en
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
  `envios` que no han salido (todos menos `enviando`, `enviada` y `sin_confirmar`; RF-10.19d). El `downgrade` recrea las tablas vacías, con sus
  permisos y la política `por_hilo`; **lo borrado no vuelve.**
- **La 0008** crea las tablas con SQL fijo (el final de la librería), sin importarla. La 0054 no se toca.
- **`s11_cola`:** la función nueva; el `downgrade`, la de la 0046.
- Antes de aplicarlas en la Horma de Mar, copia de la base, como siempre.

### Ramas, orden y cruces (comprobado con #138, #139 y #163 el 12-dic)
**Regla:** nada que corra en la pasada diaria de la ingesta se fusiona hasta cerrar T50 de la 014 (16-dic, tras la
pasada), para que no llegue a la Horma de Mar antes de tiempo. Construir, sí.

| Rama | Tareas | Sale de | Cruces | Se fusiona |
|---|---|---|---|---|
| `previas-s11` | T80, T85 | `main`, con #163 dentro (tocan los dos `cuenta.py`) | Ninguno | Al acabar |
| `un-agente-oferta` | T89, T90, T84 | `main` | Con #138, solo `tests/test_s18_gasto.py` y líneas separadas de `config.py` y `tests/conftest.py`. Toca `procesar_oferta.py`, `lotes.py` y `gateway.py`, que usa la ingesta | Tras T50, detrás de #139 |
| `sin-langgraph` | T77 a T79 | `gasto-pantallas`, ya al día | `worker.py`, `services/candidaturas.py`, `registro.py`, `config.py`, `conftest.py`; migración detrás de la 0064 | Tras T50, detrás de #139 |
| `esperas` | T81 a T83 | `main`, con todo lo anterior | `worker.py`, `ofertas.js` | Al acabar |
| `sin-cv-base` | T86 a T88 | `main`, con todo lo anterior | `worker.py`, `repositories/candidaturas.py`, `services/ofertas.py` | Al acabar |

`sin-langgraph` va cuanto antes: arregla el PDF y borra copias del CV **antes de mudar datos a OVH** (018, T18).

### Cuándo (orden de trabajo del 12-dic)
El carril A queda libre el 12-dic (bloque O, #163), no el 16. Días estimados, sin medir: de 5,5 a 6,5, entre el 13 y el
19-dic.

| Fechas | Carril A | Carril B |
|---|---|---|
| 12 y 13-dic | #138 y #139 al día, sin fusionar; `previas-s11` (0,5) | Bloque G de la 011 |
| 13 a 15-dic | `un-agente-oferta` (1-1,5) y empezar `sin-langgraph` (1-1,5) | `matcher` (2 días): el hueco entre el bloque G y el cierre de T50 |
| 16-dic | Cerrada T50: fusionar #138 → #139 → `un-agente-oferta` → `sin-langgraph` (0,5) | Cierre de T50 |
| 17 a 19-dic | `esperas` (1,5), `sin-cv-base` (1) y cierre (T91, T92) | 5b |
| 20-dic | Margen; si sobra, la 020 empieza un día antes | |
| 21-dic | **020: no se mueve** | |

**Pendiente de Mar:** los ~12 días de la 020 no caben en los 10 que hay hasta el 3-ene (24, 25 y 31-dic y 1-ene, libres):
acabaría hacia el 5-ene, y el correo de ofertas (015, bloque N, 2 días) iría justo antes del cobro (7-ene). Y si el
`matcher` no cabe en B, dónde va (recomendado: detrás de la 020 y antes de las cinco personas).

### Documentación: qué dice cada sitio al construirlo
Se cambia en el mismo PR que quita la pieza, no antes: hasta entonces describen el código de verdad.

| Sitio | Texto nuevo |
|---|---|
| `constitution.md`, «Stack» | «LangGraph (fase 4)» → «flujos propios en Python, sin motor externo (`PlainFlow`; D-356)» |
| `system.md`, RT-12 | «Los flujos DEBERÁN depender de la interfaz `Flow` y no de su implementación (`PlainFlow`). La interfaz admite pausas: el flujo se para antes de un paso y `reanudar` lo continúa con el estado que se le pasa (en `candidatura`, antes de `entregar`). \| Suite de flujos» |
| `system.md`, resto | Líneas de `LangGraphFlow`, checkpointer, flujo en línea, lista y cuenta de agentes |
| `prd.md`, sección 4 | Hecho al firmar (T76): una línea en el paso 12, que el bloque S11 de la spec 010 va antes. Al construir: la mención de los puntos de control (paso 4) |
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
