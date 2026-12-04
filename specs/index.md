---
type: index
title: Horma — Índice de specs
description: Índice OKF que enlaza todas las specs del proyecto por carpeta, con el estado real de cada fase.
tags: [indice, sdd]
status: draft
sources: [./constitution.md]
generated: { at: 2026-11-11 }
verified: { by: human, at: 2026-11-14 }
stale_after: null
---

# Índice de specs

Este es el único sitio con el estado de cada fase. El README enlaza aquí; los `tasks.md` solo llevan las casillas.
El número de una spec es su nombre fijo: no indica el orden de construcción.

## Transversales
- [PRD](./prd.md) — qué se construye y por qué: objetivos, requisitos y fuera de alcance. **Firmado por Mar el 25-nov.** Cada spec nueva cita los RF, NFR y US del PRD que desarrolla.
- [Constitución](./constitution.md) — principios y líneas rojas.
- [Spec de sistema](./system.md) — contrato, arquitectura y RT-01…RT-20.

## Features (una por fase)
Cada carpeta lleva `clarifications.md`, `spec.md`, `plan.md` y `tasks.md`. Un requisito sustituido por una spec
posterior lleva una línea que apunta a la que lo sustituye. En algunas specs cerradas, el plan o las aclaraciones
están archivados (D-168): el archivo lo dice y la versión completa está en el historial de git.

Formato: carpeta — qué es. **Estado.**
- `000-cimientos/` — base, contrato y `extractor-oferta`. **Construida.**
- `001-ofertas/` — fuentes, ingesta y auditoría de ofertas. **Construida y verificada (evals reales, 14-nov).**
- `002-perfil-recomendacion/` — perfil desde el CV y recomendación. **Cerrada el 15-nov.** El `matcher` se rehízo en la 012.
- `003-candidatura/` — CV y carta adaptados y seguimiento. **Cerrada el 16-nov, con el bloque H (T01-T32).**
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Cerrada el 17-nov.** Despliegue local con Compose; Vercel, después.
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Cerrada el 19-nov; quedó sin enviar el
  correo a Greenhouse.** Jobicy y Himalayas activas; Adzuna e InfoJobs inactivas; Greenhouse, activada el 1-dic desde la 014 (D-187). Remotive, fuera de la semilla (D-144).
- `006-rediseno-2c/` — rediseño visual «Editorial» y guía de diseño. **Cerrada el 20-nov.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Cerrada el 20-nov.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Cerrada el 21-nov.** RF-8.5 es
  provisional: se sustituye en la spec 017.
- `009-cv-maestro-entrevista/` — 9a (huecos, avisos, puestos sugeridos) y 9b (entrevista). **9a cerrada el 21-nov.
  9b retirada:** la entrevista es la spec 016.
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, 1 USD al día, orden
  interno y correcciones (bloques S1 a S10). **Cerrada el 23-nov.**

## Pendiente
Qué es cada una, por qué y en qué orden se construye: [PRD](./prd.md), sección 4. La tabla va por número de spec.

| Spec | Qué | PRD | Estado |
|---|---|---|---|
| `011-aplicacion-autonoma/` | Parte 1: medición de destinos y mejoras pequeñas. Parte 2: envío y correo, en modo prueba. Parte 3 (envío real): se especifica al llegar su paso | US-001, US-007 · RF-001 a 005, RF-016 | **Parte 1 cerrada el 25-nov** (paso 1). La lectura por URL se retoma al volver a Ofertas (T08f). **Parte 2 escrita por adelantado y firmada el 1-dic (D-178 a D-181), sin construir** (paso 7; tras los pasos 3, 4 y 6); sus cambios de constitución y `system.md`, ya aplicados (PR #57). **D-214 (4-dic):** entran las alertas de empleo (InfoJobs, Indeed y LinkedIn, este tras su prueba); constitución y PRD actualizados; **requisito redactado (RF-11.36 a 11.36i), firmado el 4-dic (con RF-11.18, D-215)** |
| `012-matcher-puestos/` | `matcher` y puestos afines | US-002 · RF-006, RF-007 | **Paso 2 cerrado como «medido, B11 sin aprobar»** (28-nov, D-127). Bloques P, N y V construidos. La nota llega a los umbrales (0,907-0,926; orden 6 de 6), pero hay rechazos graves (D-115) y la revisión a ciegas (B11) da 15 de 20, con 17 como mínimo. T15 y T21 sin dar por hechas. **Se vuelve al `matcher` antes de usuarias reales** |
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **Firmada el 26-nov, sin construir** (paso 3; tras el paso 5, D-095) |
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017 | **Firmada el 30-nov (D-165); en construcción: rama `ingesta-a` fusionada (PR #55)**, con el lote A pasado el 30-nov. Rama `ingesta-b` construida (30-nov, D-174 a D-176) y fusionada el 1-dic (PR #56). El 1-dic se añadió dar la URL de condiciones al calificar (migración 0036) y que cada empresa de Workday se califique aparte. Con la regla abierta (D-177; evals reales de `fuentes` aprobados), las 25 de la tanda 1 dan el 30-nov: 13 aptas, 2 no aptas, 9 pendientes de revisar y Personio sin veredicto (0,80 USD, en una copia). **1-dic, noche (D-182): 9 calificadas en Horma y 8 activadas (Roche, desactivada después por un fallo); T30 hecha: 100 ofertas por lotes, 0,058 USD; el catálogo pasa a 73 ofertas reales de España.** «Buscar por lugar» (T48), con las comarcas de Cataluña, fusionada el 2-dic (PR #59), con la prueba manual pasada el 3-dic (T49) y sus cambios (D-190 a D-193) comprobados. El 3-dic, en la base local: cerradas las 35 ofertas inventadas de las pruebas (D-185) y corregido el lugar de las ya guardadas. Rama `ingesta-c` integrada con `main` y fusionada el 3-dic (PR #61): T34, T35 y el código de T37 (sin la imagen), con sus fuentes inactivas y sin calificar (migración 0038). Gi Group sigue pendiente de una vía permitida (D-188) y la sede de Madrid, fuera. Falta T36 (decide Mar) y de T38 a T44. **T31, lanzada el 4-dic (D-213):** 7.116 ofertas sin analizar y tope de 0,50 USD al día. Faltan Personio completo (T26), el texto de Lanbide (T27), T14, terminar T31 y, de T32, B.7 y B.8. Los cinco fallos vistos en T30 están arreglados (1-dic) en la rama `ingesta-arreglos-t30` (PR #58, fusionada el 2-dic); Teamtailor/Sanofi resueltos y Greenhouse recalificada apta, con sus 24 fuentes activadas (D-187). Cuatro ramas, `ingesta-a` a `ingesta-d` |
| `015` | Privacidad y cuenta (RGPD y Configuración) | US-003 · RF-012, RF-013 | **Sin spec** |
| `016` | Entrevista por texto (sustituye a la parte 9b de la 009) | US-008 · RF-014 | **Sin spec** |
| `017` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d) | US-006 · RF-015 | **Sin spec;** espera a su investigación |

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming, repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
