---
type: tasks
title: candidatura — Desglose de tareas
description: Tareas pequeñas y comprobables derivadas del plan de la fase 3, con el bloque H (simplificar la candidatura). Cada una empieza con un test que falla.
tags: [tareas, candidatura, seguimiento]
status: active
sources: [./plan.md]
generated: { at: 2026-11-16 }
verified: { by: human, at: 2026-11-16 }
stale_after: null
---

# candidatura — Tareas

Los bloques A-G son la primera versión; el bloque H (T23-T32) la simplificó y quitó o cambió parte de lo que hacían.

### Bloque A · Contrato y código puro
- [x] T01 — Esquemas de `horma/schemas/candidatura.py` y funciones `transicion()` y `transicion_por_respuesta()` · cubre: RF-3.1, RF-3.7, RF-3.8b, RF-3.9
- [x] T02 — Herramienta `medir_ats` · cubre: RF-3.5
- [x] T03 — `verificar_trazabilidad` con varias fuentes y fórmulas de cortesía · cubre: RF-3.3, RF-3.6, RT-08
- [x] T04 — Herramientas `generar_pdf` y `comparar_versiones` · cubre: RF-3.8b, RF-3.8d

### Bloque B · Agentes
- [x] T05 — Agentes `redactor-cv` y `juez-cv` (`juez-cv`, fundido en `juez-candidatura` en T25) · cubre: RF-3.2, RF-3.4, RF-3.6b, RT-01, RT-13
- [x] T06 — Agentes `redactor-carta` y `juez-carta` (`juez-carta`, fundido en `juez-candidatura` en T25) · cubre: RF-3.6, RF-3.6b, RT-01
- [x] T07 — Agentes `clasificador-respuesta` y `selector-cv-base` (`selector-cv-base`, quitado en T25) · cubre: RF-3.1b, RF-3.9, RT-07

### Bloque C · Flujos y evals
- [x] T08 — Flujo `candidatura` con dos jueces y varias vueltas (reescrito en T26) · cubre: RF-3.1, RF-3.1b, RF-3.2, RF-3.3, RF-3.5, RF-3.6
- [x] T09 — Flujo `clasificar_respuesta` · cubre: RF-3.9, RT-07
- [x] T10 — Fixtures y eval `cv` (adaptado al juez único en T27) · cubre: RF-3.1b, RF-3.2 a RF-3.6b, RF-3.12, RT-11
- [x] T11 — Fixtures y eval `respuestas` (15 correos, 3 adversarios) · cubre: RF-3.9, RF-3.12, RT-07, RT-11

### Bloque D · Base de datos y worker
- [x] T12 — Migración 0006 (`candidaturas`, `candidatura_eventos`, `cv_base_versiones`, RLS «propia») · cubre: RF-3.7, RF-3.7b, RF-3.8d, RF-3.10
- [x] T13 — Worker con `candidatura` y `clasificar_respuesta` y topes de construcción (`clasificar_respuesta` sale del worker en T29) · cubre: RF-3.9, RF-3.11, RT-14

### Bloque E · API
- [x] T14 — `POST/GET /api/candidaturas` y detalle · cubre: RF-3.1b, RF-3.7b, RF-3.10
- [x] T15 — Editar, guardar encima del CV base, aprobar, enviada, entrevista, cerrar e historial (`guardar-cv-base` y la casilla de avisos, quitados en T30) · cubre: RF-3.7, RF-3.8, RF-3.8b, RF-3.8c, RF-3.8d, RT-10
- [x] T16 — Descargas `cv.pdf` y `carta.pdf` (el CV estético, quitado en T30) · cubre: RF-3.8b, RF-3.8c
- [x] T17 — Pegar la respuesta, confirmar y descartar la propuesta (rutas quitadas en T30) · cubre: RF-3.9

### Bloque F · Pantallas
- [x] T18 — Tablero `/candidaturas` y pestaña «Candidaturas» · cubre: RF-3.10
- [x] T19 — Pantalla de candidatura (rehecha en T31) · cubre: RF-3.8, RF-3.8b, RF-3.9, RF-3.10
- [x] T20 — Botón «Preparar candidatura» en Recomendadas e historial en la pantalla de CV base · cubre: RF-3.7b, RF-3.8d

### Bloque G · Consola y cierre
- [x] T21 — Consola de los agentes, `flujo correr candidatura` y `clasificar_respuesta`, `eval correr cv|respuestas` (ajustada en T32) · cubre: RF-3.11, RT-04, RT-05
- [x] T22 — CI, `.env.example`, README, `specs/system.md`, `specs/index.md` y plan de pruebas manuales (gitignorado) · cubre: RF-3.11, RF-3.12, RT-11

### Bloque H · Simplificar la candidatura (P12-P17)

**H1 · Contrato y motor**
- [x] T23 — Esquemas: `Aviso` (`documento`, `frase`, `mensaje`) con la tabla de textos en llano por tipo de problema y de error; `Problema` con `documento`; `EstadoCandidatura` con `vuelta_hecha`, `redacciones_cv`, `redacciones_carta` y `problemas_juez` · cubre: RF-3.4, RF-3.6c
  - Test: un `Aviso` sin prefijos técnicos para cada tipo; un `repite_cv` con `documento = cv` no valida; `transicion()` sin cambios.
- [x] T24 — Herramientas `elegir_cv_base` y `avisos_vigentes` · cubre: RF-3.1b, RF-3.6c, RF-3.8
  - Test: gana familia y sector, después familia, después sector, después el más reciente; a igualdad, el más reciente; ignora rechazados y ajenos; lista vacía → error; cada caso da su motivo en llano; `avisos_vigentes` conserva solo los problemas cuya frase sigue literal en el texto.
- [x] T25 — Agente `juez-candidatura` y baja de `selector-cv-base`, `juez-cv` y `juez-carta` (carpetas, registro, contrato «independence», tests T05-T07 adaptados) · cubre: RF-3.4, RT-01, RT-13
  - Test: con la puerta simulada devuelve su esquema; el prompt prohíbe reescribir, pide documento y frase en cada problema y conserva el criterio suavizado de `repite_cv`; `horma agente listar` ya no muestra los tres agentes quitados.
- [x] T26 — Flujo `candidatura` reescrito · cubre: RF-3.1, RF-3.1b, RF-3.3, RF-3.5, RF-3.6c
  - Test: con respuestas simuladas, sin problemas, 3 llamadas; problemas solo en la carta, 4; problemas en el CV, 5 (CV y después carta); solo palabras ATS con origen y juez aprobado, se usa la vuelta; nunca hay segundo juicio; las palabras sin origen van a huecos; `elegir_cv_base` no llama al modelo; `componer` deja avisos estructurados y vigentes y `lista` o `pendiente_de_ti`; cada paso valida `EstadoCandidatura`; pasa la suite parametrizada (RT-12).
- [x] T27 — Eval `cv` adaptado (14 casos) · cubre: RF-3.1 a RF-3.6c, RF-3.12
  - Test: los sembrados pasan por `comprobar` + juez único y se rechazan al 100 %; los 2 de selección comprueban `elegir_cv_base` sin coste; los de flujo cuentan ≤ 5 llamadas; `respuestas` sigue igual.

**H2 · Base de datos y worker**
- [x] T28 — Migración 0007 (P16) · cubre: RF-3.8d, P16
  - Test: `upgrade` quita y añade las columnas del plan, convierte los avisos de texto a `Aviso` y los orígenes `candidatura`/`respuesta`; `downgrade` vuelve a dejar el esquema de 0006; RLS sin cambios (una usuaria no lee lo de otra).
- [x] T29 — Tope de coste en la puerta única y worker · cubre: RF-3.11, RT-14
  - Test: `capturar(tope=…)` lanza `TopeSuperado` antes de una llamada cuando lo acumulado supera el tope y no llama al proveedor; una tarea que no falla pero supera el tope queda en `error` con motivo y sin reintento (cualquier tipo de tarea); sale el manejador `clasificar_respuesta`; `cargar` da `creado_en` de cada CV base.

**H3 · API y pantalla**
- [x] T30 — API · cubre: RF-3.8 a RF-3.9, RT-10
  - Test: `/aprobar` sin casilla ni documento aprueba con avisos; `/guardar-cv-base` y `/respuesta*` dan 404; `PATCH` del CV conserva los avisos del juez sobre la carta y los del CV cuya frase sigue, y viceversa; `/reintentar` solo con `preparacion = error` (si no, 409) y encola; `/enviada` sin fecha usa la de hoy y el canal es opcional; «Me han llamado» (`/entrevista`) y «Me han rechazado» (`/cerrar` con `rechazo`) solo cuando son legales; los PDF siempre del CV adaptado; editar un CV base sigue dejando versión (orígenes `edicion`/`restauracion`).
- [x] T31 — Pantalla de candidatura · cubre: RF-3.8, RF-3.8a, RF-3.8b, RF-3.8e, RF-3.9
  - Test: «Revisa esto» une huecos y avisos, cada aviso junto a su frase y sin prefijos; «Detalles» plegado con CV base, motivo y % ATS; «Aprobar y descargar» sin casilla; «Marcar como enviada» con canal opcional; dos botones de respuesta según el estado; «Reintentar» solo con error; no quedan «Guardar como mi CV base», elección de CV ni «pegar la respuesta»; JS sin `innerHTML`; textos de Recomendadas y CV base sin selector ni CV estético.

**Cierre**
- [x] T32 — Consola, CI y documentos: `.env.example` (sin `tope_coste_respuesta`), README, `specs/system.md` (agentes de la fase 3), `specs/index.md`, el plan de pruebas manual (gitignorado) y el documento de mejora de Mar (fuera del repo) · cubre: RF-3.9b, RF-3.11, RF-3.12, RT-04, RT-11
  - Test: `agente correr juez-candidatura` en simulado; los comandos de los agentes quitados fallan con un mensaje claro; `flujo correr clasificar_respuesta` sigue; CI corre `cv` y `respuestas`; import-linter sin los agentes quitados; una candidatura real hace ≤ 5 llamadas y cuesta < 1 USD.
