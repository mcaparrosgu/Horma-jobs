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

Este es el único sitio con el estado de cada spec, en una línea por spec. El README enlaza aquí; el detalle de lo que
falta, en las casillas de su `tasks.md`. Qué es cada una, por qué y en qué orden se construye: [PRD](./prd.md),
sección 4. El número de una spec es su nombre fijo: no indica el orden de construcción.

## Transversales
- [PRD](./prd.md) — qué se construye, por qué y en qué orden. **Firmado por Mar el 25-nov (D-021).**
- [Constitución](./constitution.md) — principios y líneas rojas.
- [Spec de sistema](./system.md) — contrato, arquitectura y RT-01…RT-22.

## Features
Cada carpeta lleva `clarifications.md`, `spec.md`, `plan.md` y `tasks.md`. Un requisito sustituido por una spec
posterior lleva una línea que apunta a la que lo sustituye. En algunas specs cerradas, el plan o las aclaraciones
están archivados (D-168): el archivo lo dice y la versión completa está en el historial de git.

Formato: carpeta — qué es. **Estado.**
- `000-cimientos/` — base, contrato y `extractor-oferta`. **Construida.**
- `001-ofertas/` — fuentes, ingesta y auditoría de ofertas. **Construida y verificada.**
- `002-perfil-recomendacion/` — perfil desde el CV y recomendación. **Cerrada.**
- `003-candidatura/` — CV y carta adaptados y seguimiento. **Cerrada, con el bloque H (T01-T32).**
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Cerrada.**
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Cerrada.**
- `006-rediseno-2c/` — rediseño visual «Editorial» y guía de diseño. **Cerrada.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Cerrada.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Cerrada.**
- `009-cv-maestro-entrevista/` — huecos, avisos y puestos sugeridos (9a); la entrevista (9b) es la 016. **9a, cerrada; 9b, retirada.**
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, gasto y orden interno. **Cerrada.**
- `011-aplicacion-autonoma/` — medición de destinos (parte 1), envío y correo en modo prueba (parte 2) y envío real (parte 3). **Parte 1, cerrada; parte 2, construida salvo las alertas (bloque I), con seguir respuestas (G2) apagado (#68); faltan los dos lotes de Mar (T30 y T47); parte 3: canal de Teamtailor sobre una copia (bloque J), construido (#76), falta el lote de Mar; envío real, sin especificar.**
- `012-matcher-puestos/` — `matcher` y puestos afines. **Cerrada, medida sin aprobar; parte 2, medida y no publicada (D-452).**
- `013-calidad-cv-carta/` — calidad de CV y carta, con PDF comprobado. **Cerrada.**
- `014-ingesta-vigilancia/` — ingesta programada, conectores, vigilancia y búsqueda por lugar (pasos 5 y 5b). **Paso 5, cerrado; paso 5b, en construcción: bloques I y J (lector de enlaces, #66), construidos.**
- `015-privacidad-cuenta/` — privacidad y cuenta, con el CV original y el correo de ofertas nuevas (bloque N). **Construida, con los bloques O y P; bloque N: T24 a T27 hechas y publicadas apagadas de fábrica (#73); faltan el lote de Mar (T22), la tabla de proveedores «Por leer» (antes del paso 9) y T28, con el PR de las alertas.**
- `016-entrevista/` — entrevista por texto, con respuesta sugerida y dictado. **Construida; móvil y dictado se prueban en la 021 (T14).**
- `017-gasto-usuaria/` — gasto por usuaria: planes, pase, paquete y topes. **Construida hasta el bloque V y, del X, el registro y el borrado de lotes (T21 y T22); faltan la puerta (T12, lote de Mar), el resto del bloque X (lotes) y el Y (traza por candidatura), firmados.**
- `018-despliegue/` — Horma en un servidor propio (Netcup). **Partes 1 y 2, cerradas (Horma en producción en hormajobs.com); falta T20, en el paso 9.**
- `019-cobro/` — cobro y condiciones de uso (paso 8b). **Firmada; condiciones de uso, publicadas; cobro construido y apagado; faltan T04, probarlo con Stripe en modo de prueba (T19 y T20) y encenderlo (T21).**
- `020-perfil-cuenta/` — Perfil por vistas, la entrevista como vista y «Cuenta» (paso 12). **Construida; el lote de Mar (T21) se hace en la 021 (T14).**
- `021-rediseno-calma/` — rediseño «Calma» de todas las pantallas, «Avísame» y la demo pública (paso 13). **En construcción: hechas T01 a T11 («Avísame», apagada), T13 y T15 (demo, sin publicar); faltan T12, T14, T16 y T17.**

**Antes de usuarias reales:** lo que pide el [PRD](./prd.md), paso 9 (qué incluye y de qué depende), y además
`evals-reales` con el set `ofertas` estable, el repaso a 390 px de todas las pantallas (006 T17 y 010 T36, con
`tests/capturas.js`) y `/costes` revisado en el móvil.
