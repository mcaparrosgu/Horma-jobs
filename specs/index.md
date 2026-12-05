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
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017 | **Firmada el 30-nov (D-165); en construcción.** En `main`: ramas `ingesta-a` y `ingesta-b` (PR #55 y #56), arreglos de T30 (#58), «Buscar por lugar» (T48, #59), `ingesta-c` (#61; sus fuentes, inactivas y sin calificar) y arreglos de los lotes B y D y de la carga inicial (#62 y #64). Lotes A, B y D pasados (B.8, el 5-dic). **Carga inicial (T31), lanzada el 4-dic (D-213):** 7.116 ofertas sin analizar y tope de 0,50 USD al día, que sube a 1 USD hasta vaciar la cola (D-220, 5-dic); tarea diaria (T14) registrada el 4-dic. **Fuentes ya construidas, calificadas el 5-dic (D-218):** Feina Activa apta y activada (3.531 nuevas); Roche y Santander, reactivadas; 7 dudosas por sus condiciones, que no se activan sin permiso escrito o feed (D-222); Mapfre, apta por silencio y activada con una calificación manual (D-223 y D-225), y Meliá, a permiso (D-223); Telefónica y Manfred, no aptas. **Regla de calificación de cuatro resultados (D-228, 5-dic), en las specs; construida hasta T54 el 5-dic, en la rama `ingesta-e`, en Docker, sin fusionar (bloque E; falta T56):** no apta, a permiso, sin copiar y apta, también para las activas Recalificadas el 5-dic (T55): Santander, Vithas, Sanofi, Roche y Teamtailor, a permiso y desactivadas (las cuatro últimas se esperaban «sin copiar»). Teamtailor, reactivada «sin copiar» a mano (D-237); Vithas, Sanofi y Roche, a permiso (D-238). Lidl, sin activar hasta su «sí» (D-239). Arreglados ese día el programador con los datos abiertos (Lanbide) y el veto tras una redirección (Workday, D-219), en `main` (#67) y en Docker. Lanbide, sin activar: su servidor no respondía. **Empleo público (5-dic, D-226 y D-227):** BOA y BOE, activadas como dato abierto con licencia; Andalucía, lista y sin activar hasta vaciar la cola. **Lector de feeds construido (5-dic, D-203, D-234 y D-235), en la rama `ingesta-permisos`;** con sus «sí» anotados y en Docker; **Infoempleo, Stratos y Hacesfalta, activadas el 5-dic.** Falta: terminar T31, Personio completo (T26), el texto de Lanbide (T27), de T36 a T47, las pruebas de D-228 (T56), los cambios pequeños de F13 y la puerta (T50). Gi Group, pendiente de una vía permitida (D-188). Fuentes y detalle, en su `tasks.md` |
| `015` | Privacidad y cuenta (RGPD y Configuración) | US-003 · RF-012, RF-013 | **Sin spec** |
| `016` | Entrevista por texto (sustituye a la parte 9b de la 009) | US-008 · RF-014 | **Sin spec** |
| `017` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d) | US-006 · RF-015 | **Sin spec;** espera a su investigación |

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming, repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
