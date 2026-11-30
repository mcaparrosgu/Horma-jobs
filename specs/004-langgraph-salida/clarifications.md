---
type: clarifications
title: langgraph-salida — Aclaraciones
description: Preguntas abiertas de la fase 4 (LangGraph, calidad y salida) resueltas con la persona antes de escribir la spec, más los supuestos.
tags: [clarify, langgraph, ci, guardarrailes, despliegue, observabilidad]
status: active
sources: [../system.md, ../constitution.md, ../003-candidatura/spec.md, ../../docs/Horma v2_ requerimientos por fases.pdf]
generated: { at: 2026-11-16 }
verified: { by: human, at: 2026-11-16 }
stale_after: null
---

# langgraph-salida — Aclaraciones

## Punto de partida
La fase 4 migra el flujo `candidatura` ya simplificado (`elegir_cv_base → redactar_cv → redactar_carta →
comprobar → juzgar → vuelta única → componer`). No entra ningún agente nuevo (PDF, «Fase 4»).

## Preguntas y respuestas
- P1: ¿Qué flujos pasan a LangGraph? → R: **solo `candidatura`**; los lineales siguen en `PlainFlow` y la interfaz `Flow` permite migrarlos más adelante.
- P2: ¿Cómo se para el flujo para la aprobación (RF-4.3)? → R: **pausa y paso final**: el grafo se para con el estado guardado en Postgres (checkpointer) y, al aprobar, `entregar` toma el texto aprobado, genera los dos PDF y los guarda tal cual.
- P3: ¿Cuándo corren los evals en CI? → R: **en simulado en cada push, y bloquean** (protección de `main`; todo por PR). El modelo real en cada PR lo aparcó la spec 005 (P16, RF-5.8): solo a mano.
- P4: Umbral ATS (RF-4.4) → R: **media ≥ 0,75** en el set `cv` (la media medida en la fase 3 fue 0,78).
- P5: Capa de entrada de los guardarraíles (RF-4.5) → R: **código que marca y registra, sin bloquear**; set `evals/red-teaming/` con unas 10 ofertas y 10 correos, al 100 % sin efecto.
- P6: ¿Dónde se despliega (RF-4.6)? → R: ver RF-4.6e.
- P7: Costes y alertas (RF-4.7) → R: **pantalla de admin `/costes` y aviso por correo**, sin datos personales; alertas por gasto del día y por tasa de errores.
- P8: Prueba con cinco personas (RF-4.8) → R: **la hace Mar**, con 5 CV inventados y 5 casos que recorren todas las opciones de Horma; la prueba con personas que no conocen Horma queda fuera de la fase.
- P9: Revisión de líneas rojas (RF-4.8b) → R: **una tabla en `docs/revision-lineas-rojas.md`** con cada prompt de los agentes activos y el flujo de aprobación frente a cada línea roja, su prueba y lo que falte; la firma Mar.

## Decisiones derivadas
- `LangGraphFlow` cumple la misma interfaz `Flow` que `PlainFlow` (`run`, `run_step`, `siguiente`, `pasos`), porque la consola recorre los flujos paso a paso con `run_step` y `siguiente`.
- La interfaz `Flow` gana la pausa: `pausas` (los pasos antes de los que se para) y `reanudar`. Las dos implementaciones la cumplen, para que la misma suite pase con ambas (RF-4.2, RT-12).
- `entregar` es código (sin modelo): no suma llamadas ni coste a la candidatura.
- El checkpoint guarda texto de la usuaria (CV y carta). Se borra en cuanto la candidatura se entrega o se cierra (minimización de datos), y solo lo tocan el worker y la API.
- Los umbrales de todos los sets se guardan en un archivo versionado; CI no puede rebajarlos con opciones de la consola.
- Las alertas y los registros nunca llevan texto de la usuaria: el motivo de error de una tarea se guarda como paso + tipo de error + mensaje fijo.

## Fuera de alcance (anotado, no se construye aquí)
- LangGraph en los flujos lineales (P1).
- El despliegue fuera de local (RF-4.6e).
- Estabilizar `red-teaming` con el modelo real (P5): antes de usuarias reales; el set y su umbral se mantienen.
- Prueba de uso con personas que no conocen Horma (P8): antes de abrir a usuarias reales.
- `horma flujo correr --desde <paso>` (ya diferido en la fase 3).
- Perfeccionar el `matcher`: obligatorio antes de probar con usuarias reales (spec 012, paso 2 del PRD).
- Modo sin conexión completo de la PWA.
- Lo que sigue a la fase 4 está en el [PRD](../prd.md).

## Supuestos (revisables)
- La implementación activa se elige con `HORMA_FLOW_IMPL` (`plain` o `langgraph`); hoy vale `langgraph` por defecto (RF-10.11b).
- `PlainFlow` también se para antes de `entregar`; su estado pausado es la propia fila de la candidatura (no necesita checkpointer).
- Las tablas del checkpointer las crea la migración 0008, sin RLS por usuaria (no tienen columna de usuaria). El hilo se identifica con el id de la candidatura.
- La PWA se puede instalar (manifest y service worker que guarda lo estático) y muestra una página «Sin conexión»; no funciona sin red.
- El correo de alertas sale por SMTP genérico configurado en `.env` (`SMTP_*`, `ALERTAS_CORREO`), sin datos personales y como mucho uno por tipo de alerta y día.
- Umbrales iniciales de alerta: gasto del día > 2 USD y tasa de errores > 20 % en la última hora (con un mínimo de 5 llamadas). Se ajustan al medir.
- Los límites de ritmo se guardan en memoria del proceso de la API (un solo proceso). Si algún día hay varios, se mueven a Postgres.
