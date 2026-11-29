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
- [Spec de sistema](./system.md) — contrato, arquitectura, RT-01…RT-19 (RT-15 a RT-19, de ingesta, añadidos el 25-nov).

## Features (una por fase)
Cada carpeta lleva `clarifications.md`, `spec.md`, `plan.md` y `tasks.md`. Los requisitos que la spec 010
sustituyó llevan en su spec una línea que apunta a ella.

Formato: carpeta — qué es. **Estado.**
- `000-cimientos/` — base, contrato y `extractor-oferta`. **Construida (16 tareas).**
- `001-ofertas/` — fuentes, ingesta y auditoría de ofertas. **Construida y verificada; evals reales el 14-nov.**
- `002-perfil-recomendacion/` — perfil desde el CV y recomendación. **Cerrada el 15-nov.** El `matcher` tiene
  `nota` 0,907-0,926 sobre 60 casos en tres pasadas (28-nov; era 0,67 sobre 21), sin pasar la puerta por un rechazo grave del revisor: se perfecciona en la spec 012 (paso 2 del [PRD](./prd.md)), antes de usuarias reales.
- `003-candidatura/` — CV y carta adaptados y seguimiento. **Cerrada el 16-nov con el bloque H (T01-T32, P1-P17).**
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Fusionada; T24 firmada el 17-nov.** Despliegue
  local con Compose; Vercel, después (P6).
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Fusionada y probada por
  Mar el 19-nov; falta el correo a Greenhouse.** Jobicy y Himalayas activas; Greenhouse, Remotive, Adzuna e
  InfoJobs inactivas.
- `006-rediseno-2c/` — rediseño visual «Editorial». **Fusionada; prueba de Mar firmada el 20-nov.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Fusionada (PR #24); cerrada el 20-nov.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Fusionada (PR #25); prueba
  firmada el 21-nov.** RF-8.5 es provisional: mejorarlo antes de usuarias reales.
- `009-cv-maestro-entrevista/` — 9a (huecos, avisos, puestos sugeridos) y 9b (entrevista). **9a fusionada
  (PR #26) y firmada el 21-nov. 9b sin construir y retirada:** la entrevista se especifica de nuevo en la spec 016.
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, 1 USD al día,
  orden interno y correcciones. Por bloques ([tasks.md](./010-simplificacion/tasks.md)):
  - **S1-S7: fusionadas** (PR #28 a #31) y probadas por Mar; el repaso a 390 px, más adelante.
  - **S8 (correcciones de la pasada del 22-nov): fusionada en `main`** (PR #34, 23-nov; T38-T49, T54-T67).
    El eval `cv` real pasó (22-nov, 33/33, 1,74 USD) y la prueba de cierre Q pasó por DOM/API (T50). Visual de Mar
    (1280/390 px, claro/oscuro) hecho y firmado (23-nov).
  - **S9 («Corregir explicación» amplía la información): fusionada en `main`** (PR #35, 23-nov; suite verde, R1-R9 por
    DOM/API). Visual de Mar hecho y firmado (23-nov).
  - **S10 (subir varios documentos a la vez): fusionada en `main`** (PR #36, 23-nov; T70-T74, probada por DOM/API). Visual de Mar hecho y firmado (23-nov, T75). **Fase 10 cerrada.**

## Pendiente
Qué es cada una, por qué y en qué orden se construye: [PRD](./prd.md), sección 4. La tabla va por número de spec.

| Spec | Qué | PRD | Estado |
|---|---|---|---|
| `011-aplicacion-autonoma/` | Parte 1: medición de destinos y mejoras pequeñas. Partes 2 y 3 (envío y correo; envío real): se especifican al llegar su paso | US-001, US-007 · RF-001 a 005, RF-016 | **Parte 1 fusionada (PR #44, 25-nov; T01-T09; la lectura por URL se retoma al volver a Ofertas (T08f); T05 arreglada tras la prueba de Mar: la edición a mano de una experiencia no vigilaba el dato personal; la barra tras borrar un CV dice «Actualizando tu perfil»; tras la segunda prueba de Mar: la barra de avance nunca parece parada (T08g), el aviso de dato personal sale al subir un CV (T08h), los cuadros de texto no se ensanchan (T08i) y la barra de la lectura por URL se ve al cerrar la ventana (T08j); y, por decisión de Mar: una URL ya añadida no se vuelve a leer (T08k), una sola barra al añadir una oferta (T08l), el filtro de datos personales también al rehacer el perfil (T08m) y el borrado de ofertas caducadas con notas (T08n); tercera prueba de Mar: M12a a M18 funcionan, M17 a trompicones (la barra parecía congelada al volver de otra pestaña); tras ella: el visor de documentos ocupa la ventana (T08o), «Mostrar» tiene «Añadidas por mí» (T08p, D-033), «Más recientes» ordena por la llegada a Horma (T08q, D-034), «Por URL» se abre vacío (T08r) y la barra avanza según lo que suele tardar cada tarea y cuenta el tiempo fuera (T08s, D-035); cuarta prueba de Mar: M17 y M19 a M22 bien, a 1280 y 390 px)** (paso 1). La spec del 23-nov, anterior al PRD, está archivada como insumo |
| `012-matcher-puestos/` | `matcher` y puestos afines | US-002 · RF-006, RF-007 | **Firmada el 25-nov; paso 2 cerrado como «medido, B11 sin aprobar»** (28-nov, D-127). **Bloque P (puestos) fusionado** (PR #46, 27-nov; T02-T09, T22-T25 y T27; T26 retirada; D-043 a D-064; con cambios pequeños a 390 px, iconos, visor de PDF y `tests/capturas.js`). **Bloque N (nota y explicación) fusionado** (PR #47, 28-nov) (rama `matcher-n`: T10 a T13 y T28 a T31 hechas, 27-nov, D-069 a D-076; T14 medida una vez y sin llegar al umbral, D-077; revisor repetido con D-078: 0,90 de 100 %; prompts de `matcher` y revisor corregidos (D-079), aún sin llegar; causa investigada y corrección decidida (D-080 a D-086), con T14a a T14e construidas (D-087 a D-090) y T14f hecha en dos tandas (0,73 USD; 18 de 21 y 6 de 6 en orden; D-091 y D-092); T14g medida (2,36 USD) y sin llegar (nota 0,85-0,87; orden 0,67-1,0; revisor 0,92-0,97); T14h construida; cierre decidido (D-098 a D-100): T14i a T14k hechas (revisor con dos juicios más, etiquetas 03 y 10, tope 15 sin D-092 y `horma eval repuntuar`, 0 USD) y pasada 1 de T14m (0,76 USD) sin llegar (nota 0,889; orden 4 de 6; revisor 0,988), con el prompt de T14g repuesto; investigado y decidido (D-108 a D-113; F4, apartado 13): el rechazo del 58 es grave y esa pasada no vale; se cierra con tres pasadas nuevas por etapas (tope 3,1 USD) y, si una no llega, T14 queda «medida»; llevado a la spec 012 y construido a 0 USD (T14o a T14s; T14g y la pasada 1 vueltas a puntuar: nota 0,926 · 0,944 · 0,944 · 0,907 y orden 6 de 6); tres pasadas nuevas (T14t y T14u, 2,28 USD) que llegan a los umbrales (nota 0,907 · 0,926 · 0,926; orden 6 de 6; revisor 0,988 · 0,988 · 1,0), pero Mar ve grave el rechazo del 47 (D-115): **T14 cerrada como «medida»** y T15 sin hacer; el examen es la revisión a ciegas de 20 recomendaciones (T21); T16 medida (0,305 USD): el modelo pequeño no pasa (nota 0,72-0,78) y sigue el mayor (D-117); incluye los evals de `sinonimos-puestos`, D-068). **Lote 1 de pruebas** hecho (28-nov: B6, B9 y B10 pasan, 0,057 USD, solo a 1280 px; B4 pasa al lote 2, D-124). **Bloque V fusionado** (PR #48, 28-nov; T18 a T20, 28-nov, D-118 a D-125); T21 sin dar por hecha: B11 15 de 20 en la misma franja (mínimo 17), 3 a dos franjas o más y 0 datos inventados; B4 y V1 a V6 pasan (28-nov, 0 USD). Arreglos de Ofertas (28-nov, 0 USD; D-128 a D-130; PR #49, fusionado el 29-nov). «Todas» en «Mostrar» y explicación en 2 o 3 motivos en lista (29-nov; D-132 a D-135; motivos cerrados como «medidos», con dos rechazos graves en la última pasada; PR #50, fusionado el 29-nov). Se vuelve al `matcher` antes de usuarias reales |
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **Firmada el 26-nov (aclaraciones, spec, plan y tareas; D-054 a D-060), sin construir** (paso 3; tras el paso 5, D-095) |
| `014` | Ingesta programada, conectores, ritmo (RT-15 a RT-19) y vigilancia | US-005 · RF-010, RF-011 | **Sin spec.** Agregación de ofertas públicas en alcance (PRD, 7.1; 25-nov). Investigación del banco de ofertas (F5) entregada y decidida (25-nov). Va justo después del paso 2 (paso 5, D-095); la ampliación de la investigación (F10) está entregada y decidida (28-nov; D-101 a D-107); prueba práctica terminada (fases 0 a 3, 29-nov, 0 USD; D-131); decisiones del 29-nov (D-136 a D-143) en el [PRD](./prd.md), paso 5 y sección 7; censo de canales entregado y decidido (29-nov; D-144 a D-152); repesca dirigida del censo entregada (29-nov; F5, 12.6; D-152), con sus decisiones F12b-D1 a D7 por tomar; después la planifica Fable (D-097) |
| `015` | Privacidad y cuenta (RGPD y Configuración) | US-003 · RF-012, RF-013 | **Sin spec** |
| `016` | Entrevista por texto (sustituye a la parte 9b de la 009) | US-008 · RF-014 | **Sin spec** |
| `017` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d) | US-006 · RF-015 | **Sin spec;** espera a su investigación |

**Antes de usuarias reales, además:** `evals-reales` en la CI, red-teaming y prueba con cinco personas.
