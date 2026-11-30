---
type: clarifications
title: perfil-recomendacion — Aclaraciones
description: Preguntas abiertas de la fase 2 resueltas con la persona antes de escribir la spec, más los supuestos.
tags: [clarify, perfil, recomendacion]
status: active
sources: [../system.md, ../001-ofertas/plan.md, ../../docs/Horma v2_ requerimientos por fases.pdf]
generated: { at: 2026-11-14 }
verified: { by: human, at: 2026-11-14 }
stale_after: null
---

# perfil-recomendacion — Aclaraciones

## Preguntas y respuestas
- P1: Contrato, remoto, sueldo mínimo y nivel, que el CV no suele traer (RF-2.8b) → R: **los rellena la usuaria**; un campo vacío no filtra.
- P2: Una oferta a la que le falta un dato del filtro (p. ej. sin país) → R: **pasa el filtro**.
- P3: Formato de los CV base → R: Markdown en pantalla; PDF en la fase 3. *(El CV base lo quitó la spec 010, RF-10.3.)*
- P4: Corrección de una explicación (RF-2.13) → R: **se guarda en la base de datos**; un comando la convierte en caso del eval solo cuando Mar la revisa (no entran datos reales en el repo).
- P5: Datos de prueba → R: **12 CV inventados** en `evals/perfil/` (2 con instrucciones escondidas) y **20 pares perfil-oferta** en `evals/recomendacion/`.
- P6: Tope de gasto al medir con el modelo real → R: **1 USD por ejecución de eval**.
- P7: Si la usuaria cambia el perfil → R: **versión nueva del perfil y aviso**; lo calculado con la anterior queda desfasado. *(CV base: sustituido por RF-10.3; puntuación: RF-5.3d y RF-8.5.)*
- P8: Varios CV → R: **un único perfil con los datos fusionados**, cada dato con su CV; si dos CV se contradicen, el dato va a `preguntas_pendientes` y no se elige por ella.
- P9: Rango de compatibilidad por defecto → R: **40-100**, editable; puntúa más tandas que 60-100 y cuesta más.
- P10: Sectores de los perfiles de prueba → R: **los 5 de la fase 0**: hostelería, sanidad, tecnología, administración y comercio.
- P11: Dónde se guardan los CV subidos → R: **volumen de Docker** de la API, con nombre aleatorio y descarga solo por la API.
- P12: Cómo localiza la usuaria cada CV → R: **con el nombre que quiera**, cambiable y sin repetir en su cuenta (RF-2.1b).
- P13: Filtros de preferencias → R: **como The Hub**: casillas con su contador, solo remoto, solo con salario y sueldo mínimo (RF-2.8, RF-2.8b). *(Hoy, «Qué buscas» dentro de Ofertas: specs 008 y 010.)*
- P14: Pantalla de recomendadas → R: **parecida a la maqueta** `dashboard.png` de Mar (RF-2.15b). *(Aspecto sustituido por la spec 006.)*
- P15: Lo que queda fuera de alcance → R: **que no se pierda**: se apunta en las mejoras futuras (documento de trabajo).
- P16: País, contrato e idiomas de las ofertas son texto libre → R: **los normaliza código sin IA al guardar la oferta**, en columnas nuevas.
- P17: Comparar el sueldo mínimo → R: **euros brutos al año, en el servidor** (mensual × 12); la pantalla muestra siempre el sueldo como lo dice la oferta; sin sueldo o en otra moneda, pasa como «no comparable».

## Decisiones derivadas
- `Preferencias` tiene dos grupos de campos: los que se rellenan desde el CV (puestos, países, idiomas, sector) y los que escribe la usuaria (contrato, remoto, sueldo mínimo, nivel), con `origen` distinto.
- `Perfil` lleva un número de versión. La caché del matcher es por (usuaria, oferta, versión del perfil) y los CV base se generan una vez por versión (RF-2.5, RF-2.8). *(Reutilizar la compatibilidad: RF-10.10c; CV base: RF-10.3.)*
- `buscar_ofertas` trata el dato ausente de una oferta como «pasa»; el pre-orden por taxonomía y fecha sigue aplicándose.
- Los agentes no tocan disco (RT-01): guardar y servir archivos es cosa de la API y de `convertir_cv` fuera del agente.

## Supuestos (revisables)
- El tope de 1 USD por ejecución se aplica al set completo de evals de recomendación, no por caso.
- Con rango 40-100 y un catálogo pequeño, el matcher puede cubrir todo el rango en una o dos tandas de 30.
- Se reutiliza la taxonomía de `horma/schemas/taxonomia.py` sin cambios; si un perfil de prueba no encaja, se propone ampliarla en la spec, no se toca aquí.
- Límite de tamaño de CV subido y tipos permitidos (PDF, DOCX, Markdown): se fijan en la spec.
