---
type: clarifications
title: candidatura — Aclaraciones
description: Preguntas abiertas de la fase 3 resueltas con la persona antes de escribir la spec, más los supuestos. Incluye el cambio «simplificar la candidatura» (bloque H, P12-P17).
tags: [clarify, candidatura, seguimiento]
status: active
sources: [../system.md, ../002-perfil-recomendacion/clarifications.md, ../../docs/Horma v2_ requerimientos por fases.pdf]
generated: { at: 2026-11-16 }
verified: { by: human, at: 2026-11-16 }
stale_after: null
---

# candidatura — Aclaraciones

## Preguntas y respuestas
- P1: ¿Carta desde una «carta base del sector» (RF-3.6 del PDF)? → R: **sin carta base**: `redactor-carta` escribe desde el CV adaptado, la oferta y el sector, y no repite el CV (el juez tiene el problema `repite_cv`). La carta nacida de una entrevista a la usuaria queda fuera de la fase.
- P2: Formato de descarga del CV adaptado y la carta (RF-3.8) → R: **PDF**, generado por código (`generar_pdf`); sin .docx.
- P3: Canal de envío → R: **lista cerrada ampliable** (correo, web de la empresa, LinkedIn y «otro» con texto corto), más la fecha.
- P4: Qué puede hacer la usuaria con la preparación en `pendiente_de_ti` → R: **ver problemas y huecos, editar a mano o descartar**; lo editado vuelve a pasar `verificar_trazabilidad` sin llamar al modelo. Con la preparación en `error`, «Reintentar» (bloque H).
- P5: Tablero (RF-3.10) → R: una columna por estado, tarjeta con puesto, empresa y fecha del último cambio, e historial al abrir la candidatura. *(Aspecto sustituido por la spec 006.)*
- P6: Evals y tope → R: **variantes de CV con errores sembrados** (`evals/cv/`), **15 correos** (`evals/respuestas/`, 3 adversarios) y **1 USD por ejecución de eval**, solo para las pruebas de construcción; el tope de uso real se fija al medir el coste, antes de usuarias reales.
- P7: Leer el correo de la usuaria para ver si las empresas contestan → R: **después de cerrar privacidad y RGPD**. El estado de la candidatura acepta la respuesta de cualquier origen. *(«Pegar la respuesta» en la web, RF-3.9, lo sustituyeron P15 y P17.)*
- P8: Rechazo de la empresa o candidatura descartada → R: **5.º estado final, `cerrada`, con motivo** (`rechazo`, `descartada` o `retirada`), desde cualquier estado; columna plegable «Cerradas».
- P9: ¿Quién elige el CV base de una candidatura? — Sustituida por P14 (elección por código); el CV base lo quitó RF-10.3 (spec 010).
- P9b: ¿Guardar lo editado en una candidatura encima del CV base? — Sustituida en el bloque H: lo editado se queda en esa candidatura; el CV base lo quitó RF-10.3 (spec 010).
- P10: ¿Qué impide aprobar con avisos? → R: **nada: los avisos no bloquean** y pulsar «Aprobar y descargar» cuenta como haberlos revisado (sin casilla desde el bloque H). Lo que escribe ella lleva origen «usuaria». La IA nunca aprueba (RT-10).
- P11: ¿Se guarda el texto del correo de la empresa? → R: **no; solo etiqueta, fecha y transición** (minimización de datos); el texto se borra al acabar de clasificarlo, con éxito o con error.
- P12: Si solo un documento tiene problemas, ¿qué se rehace en la vuelta única? → R: **solo el que falla**: si falla el CV, el CV y después la carta; si solo la carta, la carta. De 3 a 5 llamadas al modelo. *(Cambiado por la spec 013, RF-13.17: tras la vuelta, el lector IA y el juez releen lo rehecho.)*
- P13: Palabras clave de la oferta que faltan en el CV y tienen origen (`medir_ats`) → R: **entran en la vuelta única**, aunque el juez lo apruebe todo; nunca hay más de una vuelta.
- P14: ¿Y si ningún CV base coincide con la oferta? → R: el más parecido, por código (familia y sector, familia, sector, el más reciente). *(Sustituida por RF-10.3 de la spec 010: ya no hay CV base.)*
- P15: ¿Y si la empresa pide más información? → R: **la candidatura sigue en `enviada`**. Solo dos botones: «Me han llamado» (→ `entrevista`) y «Me han rechazado» (→ `cerrada` con `rechazo`).
- P16: ¿Se quitan las columnas sin uso? → R: **sí, con la migración 0007** (reversible); solo se pierden datos de prueba.
- P17: ¿Qué se hace con el clasificador de respuestas? → R: **se mantiene el agente, su flujo y su set de evals, sin conectar a la web** (lo necesitará la lectura del correo, P7). *(Aparcado y fuera de la CI por RF-10.11d.)*

## Decisiones derivadas
- `redactor-carta` recibe CV maestro, CV adaptado, oferta y sector; no hay carta base ni plantillas por sector.
- El estado `enviada` guarda fecha y canal; el canal es un enumerado ampliable.
- `pendiente_de_ti` es un estado terminal del flujo, no de la máquina de la candidatura. La candidatura guarda los dos por separado: `estado` (la máquina) y `preparacion` (el resultado del flujo).
- Tras la vuelta única, el juez no vuelve a juzgar *(cambiado por la spec 013, RF-13.17)*. Los problemas cuya frase sigue literalmente en el texto final se conservan como avisos, también los del documento que ella no ha editado (P12).
- El tope de coste de una tarea se comprueba antes de cada llamada al modelo, no solo cuando algo falla.
- Las fuentes válidas de una frase son el CV maestro y, para la carta, también la oferta (RF-10.3c).
- En la consola, el clasificador de respuestas solo propone; en la web la transición la hace ella con un botón (P15, P17).

## Fuera de alcance (anotado, no se construye aquí)
- Entrevista a la usuaria sobre sus valores y su personalidad para redactar cartas personalizadas: cuando todo Horma esté construido.
- Envío automático de la candidatura (plan posterior a la fase 4).
- Lectura del correo de la usuaria para detectar respuestas de empresas (P7).
- «Reabrir» una candidatura aprobada para volver a editarla: solo se edita en `borrador` (revisable).
- `horma flujo correr --desde <paso>` (reanudar desde una traza): no lo pide RF-3.11.

## Supuestos (revisables)
- El umbral de cobertura ATS se fija con las primeras ejecuciones (RF-4.4).
- Siempre se usa el CV adaptado (sin elegir CV estético).
- **Una sola vuelta** para los dos documentos, que incluye las palabras del ATS (P12, P13). Se aparta del PDF a cambio de menos coste y espera; habrá más candidaturas con avisos.
