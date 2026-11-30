---
type: clarifications
title: rediseno-2c — Aclaraciones
description: Preguntas abiertas del rediseño visual «Editorial» (dirección 2c) de todas las pantallas, resueltas con la persona antes de escribir la spec.
tags: [clarify, frontend, diseno, accesibilidad, tokens]
status: active
sources: [../system.md, ../constitution.md, ../002-perfil-recomendacion/spec.md, ../003-candidatura/clarifications.md, ../005-correcciones-profesor/spec.md]
generated: { at: 2026-11-19 }
verified: { by: human, at: 2026-11-19 }
stale_after: null
---

# rediseno-2c — Aclaraciones

Las respuestas que cita la spec, una línea cada una. Lo vigente está en la [spec](./spec.md); la versión
completa, en el historial de git.

- P1: ¿Columna «Condiciones» del diseño 2c? → R: sin «Condiciones» (RF-5.2).
- P2: ¿Las 5 pestañas del diseño o las 6 de Horma, con «Añadir oferta» (RF-5.3b)? → R: las 6 de entonces. Hoy
  son las de RF-10.1c (spec 010).
- P3: ¿Cómo se garantiza que las pantallas nuevas usen el diseño 2c? → R: `tokens.css` como única fuente de
  valores de diseño, la spec como guía de componentes y una regla en `AGENTS.md`. El material de diseño
  (`.dc.html`, el prompt y las capturas) no se sube.
