---
type: clarifications
title: ajustes-pantalla — Aclaraciones
description: Preguntas abiertas de la fase 7 (ajustes de pantalla pedidos por Mar) y sus respuestas, antes de escribir la spec.
tags: [clarify, frontend, preferencias, perfil, ingesta, matcher]
status: active
sources: [../system.md, ../002-perfil-recomendacion/spec.md, ../005-correcciones-profesor/spec.md, ../006-rediseno-2c/spec.md]
generated: { at: 2026-11-20 }
verified: { by: human, at: 2026-11-20 }
stale_after: null
---

# ajustes-pantalla — Aclaraciones

Las respuestas que cita la spec, una línea cada una. Lo vigente está en la [spec](./spec.md); la versión
completa, en el historial de git.

## Preguntas y respuestas
- P1: ¿Se vuelven a procesar las ofertas guardadas para sacar la modalidad? → R: no; quedan sin dato.
- P2: ¿«Fantasma» en las ofertas propias? → R: en las propias, la falta de fecha deja de ser motivo de fantasma y
  se muestra «No consta fecha de publicación»; «repetida» y «genérica» se mantienen.
- P3: ¿Orden de Perfil? → R: Tus CV · Mi perfil · Preguntas pendientes · Tu estilo. Hoy, RF-10.5b (spec 010).
- P4: ¿Texto del aviso de Mi perfil? → R: uno literal. Hoy, el de RF-10.14m (spec 010).
- P5: ¿Cómo se compacta el estilo? → R: sustituida por P10.
- P6: ¿Segunda persona también en las explicaciones ya guardadas? → R: no, solo en las nuevas.
- P7: ¿Remoto, híbrido y presencial? → R: una sola casilla «Solo remoto», estricta: cualquier presencialidad
  obligatoria, aunque sea un día al mes, es híbrida, y una oferta sin el dato no sale.
- P8: ¿Resto de la fase? → R: idiomas y países con su nombre entero, buscador y filtro en Ingesta y pestaña
  «Admin» solo para administradoras.

## Correcciones de la prueba manual (T14)
- P9: «Volver a analizar mi estilo» se queda deshabilitado tras editar la guía → R: es un fallo; se corrige.
- P10: ¿Cómo se condensa más el estilo? → R: párrafo corto (una frase de tono, «Usas» y «Evitas»), sin «Ver
  detalle», con rasgos de 8 palabras como máximo; las citas se siguen guardando. Sustituye a P5.
- P11: ¿Experiencia, Formación, Idiomas y Proyectos en Mi perfil? → R: desplegables.
- P12: ¿Condiciones? → R: simétricas; cada casilla con su ayuda debajo.
- P13: ¿Costes? → R: cada tabla termina con una fila «Total».
- P14: ¿Unir Recomendadas con Candidaturas, retomar el avance y barra con %? → R: fase 8.
