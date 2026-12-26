---
type: plan
title: calidad-cv-carta — Plan
description: Plan de la spec 013 (paso 3 del PRD), archivado salvo los costes; la versión completa está en el historial de git.
tags: [plan, cv, carta, pdf, panel, evals]
status: deprecated
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-11-26 }
verified: { by: human, at: 2026-11-26 }
stale_after: null
---

# calidad-cv-carta — Plan

Plan de la spec 013, ya construida. Archivado el 26-dic: la versión completa está en el historial de git. Lo vigente está
en la [spec](./spec.md) y en la [spec de sistema](../system.md). Se conservan los costes, que la spec y las tareas citan.

## Costes
Base: el eval `cv` real del 22-nov (33 casos, 1,74 USD: ~0,053 por caso). Con el lector y la relectura, ~0,06-0,065
por caso. Los evals reales suelen costar más de lo estimado: todo va en un sobre de 5,2 USD que Mar aprueba una vez
(D-262); el agente para si va a pasarlo.

| Qué | Modelo | Estimación |
|---|---|---|
| Set `lector-ia`: una pasada (~20 casos) y repetir los que fallan | pequeño | ~0,1-0,2 USD |
| Eval `perfil` con el caso del recorte (19 casos) | mayor y pequeño | ~0,3-0,6 USD |
| Eval `cv`: casos nuevos y los que fallan, por tandas | mayor y pequeño | ~0,5-1 USD |
| Eval `cv` entero (~45 casos), puerta | mayor y pequeño | ~2,5-3 USD |
| Set `ideas-logros` (~10 casos) y set `ofertas` (3 casos nuevos y una pasada entera) | pequeño | ~0,1-0,2 USD |
| **Total del paso** | | **~3,6-5,2 USD; sobre de 5,2** |

- **El tope de 1 USD por ejecución (RF-2.17) no basta para el `cv` entero:** se sube para esa ejecución, como el
  22-nov, dentro del sobre.
- **Por candidatura:** de 0,12-0,18 a unos 0,14-0,22 USD (lector: ~0,005 por lectura; relectura del juez, solo con
  vuelta). Dentro de NFR-06 (≤ 1 USD por candidatura).
- **Ideas para medirlo:** ~0,001 USD por experiencia, solo cuando ella lo pide, y gratis al repetir.
