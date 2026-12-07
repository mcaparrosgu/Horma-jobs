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
- [Spec de sistema](./system.md) — contrato, arquitectura y RT-01…RT-22.

## Features (una por fase)
Cada carpeta lleva `clarifications.md`, `spec.md`, `plan.md` y `tasks.md`. Un requisito sustituido por una spec
posterior lleva una línea que apunta a la que lo sustituye. En algunas specs cerradas, el plan o las aclaraciones
están archivados (D-168): el archivo lo dice y la versión completa está en el historial de git.

Formato: carpeta — qué es. **Estado.**
- `000-cimientos/` — base, contrato y `extractor-oferta`. **Construida.**
- `001-ofertas/` — fuentes, ingesta y auditoría de ofertas. **Construida y verificada (evals reales, 14-nov).**
- `002-perfil-recomendacion/` — perfil desde el CV y recomendación. **Cerrada el 15-nov.** El `matcher` se rehízo en la 012.
- `003-candidatura/` — CV y carta adaptados y seguimiento. **Cerrada el 16-nov, con el bloque H (T01-T32).**
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Cerrada el 17-nov.** Despliegue local con Compose; en un servidor de OVH, en el paso 11 (spec 018; D-264).
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Cerrada el 19-nov; quedó sin enviar el
  correo a Greenhouse.** Jobicy y Himalayas activas; Adzuna e InfoJobs inactivas; Greenhouse, activada el 1-dic desde la 014 (D-187). Remotive, fuera de la semilla (D-144).
- `006-rediseno-2c/` — rediseño visual «Editorial» y guía de diseño. **Cerrada el 20-nov.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Cerrada el 20-nov.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Cerrada el 21-nov.** RF-8.5 es
  provisional: lo sustituye la spec 017 (RF-17.11 a 17.13), sin construir.
- `009-cv-maestro-entrevista/` — 9a (huecos, avisos, puestos sugeridos) y 9b (entrevista). **9a cerrada el 21-nov.
  9b retirada:** la entrevista es la spec 016.
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, 1 USD al día, orden
  interno y correcciones (bloques S1 a S10). **Cerrada el 23-nov.**

## Pendiente
Qué es cada una, por qué y en qué orden se construye: [PRD](./prd.md), sección 4. La tabla va por número de spec.

| Spec | Qué | PRD | Estado |
|---|---|---|---|
| `011-aplicacion-autonoma/` | Parte 1: medición de destinos y mejoras pequeñas. Parte 2: envío y correo, en modo prueba. Parte 3 (envío real): se especifica por adelantado y su canal se prueba contra una copia grabada del portal (F17) | US-001, US-007 · RF-001 a 005, RF-016 | **Parte 1 cerrada el 25-nov** (paso 1). La lectura por URL se retoma al volver a Ofertas (T08f). **Parte 2 escrita por adelantado y firmada el 1-dic (D-178 a D-181), sin construir** (paso 7, carril A; tras los pasos 3, 4 y 6, con Horma ya en el servidor, D-260 y D-261; T46 retirada; dos lotes de pruebas, D-262); sus cambios de constitución y `system.md`, ya aplicados (PR #57). **D-214 (4-dic):** entran las alertas de empleo (InfoJobs, Indeed y LinkedIn, este tras su prueba); constitución y PRD actualizados; **requisito redactado (RF-11.36 a 11.36i), firmado el 4-dic (con RF-11.18, D-215)**. **D-256 (6-dic):** el navegador del envío pide el trabajo a la API (RF-11.35d) |
| `012-matcher-puestos/` | `matcher` y puestos afines | US-002 · RF-006, RF-007 | **Paso 2 cerrado como «medido, B11 sin aprobar»** (28-nov, D-127). Bloques P, N y V construidos. La nota llega a los umbrales (0,907-0,926; orden 6 de 6), pero hay rechazos graves (D-115) y la revisión a ciegas (B11) da 15 de 20, con 17 como mínimo. T15 y T21 sin dar por hechas. **Se vuelve al `matcher` antes de usuarias reales** |
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **En construcción** (paso 3, carril A; firmada el 26-nov). **Bloque H hecho el 7-dic** (T02 a T06, rama `calidad-h`, 0 USD): varias citas y niveles de idioma, contacto en Perfil y en el PDF (migración 0045), lector de programas y «Aprobar y descargar» que lee el PDF antes. **Bloque R, en la rama `calidad-r`:** T07 a T13 hechas (rúbricas, eliminatorios, persona de selección, `lector-ia`, `ideas-logros`, panel en la vuelta única, extractor sin recortes; migraciones 0047 y 0048; evals reales de T13 aprobados, 0,44 USD). T16 hecha (suite verde, PR de R). **Faltan** T14 (caso 38: pasa en la última tanda) y T15 (sin aprobar: `datos` 0,90 en la última tanda, falla el caso 32; sobre de 10,7 USD casi agotado (~10,4); antes de la puerta hace falta una pasada única de los 39 con el mismo código, ~4,5-5 USD; la primera pasada del eval `cv` del 7-dic, 30 de 39 casos y 3,60 USD, no se aprobó: `datos` 0,73 por el titular del CV tomado por una cabecera, arreglado en `_cabeceras`; sobre ampliado a 7,7 USD con el OK de Mar, 7-dic 18:10), y el bloque D (T17 a T21). Su «Antes de empezar» (paso 5 cerrado) ya no vale por D-260 |
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017 | **En construcción** (firmada el 30-nov, D-165). En `main`, hasta el #73: Lever y Ashby (#70, D-200), sin activar; imagen con navegador (#71; T37 y T38, 5-dic: SAE 632 ofertas y Castilla-La Mancha 277, sin bloqueos); conectores de las dos, calificadas aptas (D-244), con tope a cada gesto (#73), sin activar. Con el #72 (6-dic): huella blanda, cola por fecha, caché, entrega en lotes (D-247) y los dos fallos de lotes; el razonamiento del analizador no se apaga (D-255). Con el #75 y el #76 (6-dic): conector de Apify (T40; las fuentes `via = apify` valen 30 días y cierran a los 30 sin verse, D-249), muestra de LinkedIn e Indeed (T41: 722 y 749 ofertas nuevas de 1.000 leídas, 0,5 USD) y de InfoJobs con un conector (T42; el segundo conector, en 5b, bloqueado por el límite de la cuenta de Apify). Fusionados el 7-dic (#78 y #80): la pausa del navegador desde la última petición (D-246) y el vigía de salud (T45; el informe, sin pantalla hasta T46; avisa si pasan más de 26 horas sin una pasada completa). **Falta:** T31, T26, T27, T33 (solo Gi Group, D-188), T36, T39, T42 (segundo conector de InfoJobs, 5b), T43, T44, T46, T47, lo que quede de los cambios pequeños de F13 y de F15 (casillas en su `tasks.md`) y la puerta (T50). **Corte (D-253):** el paso 5 se cierra con T42, T45, T44, T56 y T50; lo demás pasa al paso 5b, en el carril B tras desplegar (D-260); la puerta (T50) corre de fondo. T56 cerrada (E.1 a E.4, bien el 6-dic). Historial y detalle, en su `tasks.md` |
| `015-privacidad-cuenta/` | Privacidad y cuenta (RGPD y Configuración): entrada cerrada, nombre y contacto fuera del modelo, datos delicados quitados antes, borrar (30 días de gracia) y descargar, Configuración, textos legales y los nueve hallazgos de F9 | US-003 · RF-012, RF-013 · NFR-04 | **Escrita y firmada el 7-dic; sin construir** (D-262, D-265). Cuatro ramas: `entrada-cerrada` (T02), en el carril B antes de desplegar en OVH (018, parte 2); las otras tres, en el carril A en la semana 2. Sobre de gasto: 2,5 USD; 0 € al mes. RT-21 y RT-22 nuevos |
<<<<<<< HEAD
| `016-entrevista/` | Entrevista por texto (sustituye a la parte 9b de la 009): catálogo de preguntas de comportamiento, sin evaluación psicológica, que propone Fable (F18, 130) y aprueba Mar, `entrevistador`, respuestas escritas o dictadas con el navegador, tabla de respuestas compartida con el envío y respuestas como fuente de CV, carta y estilo | US-008 · RF-014 | **Escrita y firmada el 7-dic (D-262, D-266 y D-267); ajustada con F18 el mismo día (D-270 a D-272); sin construir.** Sin preguntas desde la oferta (D-266). Incómodas solo con «Incluir preguntas difíciles» en Configuración, apagado de fábrica (D-270); aviso al empezar (D-271); un dilema como mucho (D-272). El catálogo espera a que Mar marque la tabla de F18 (T03); el tope de incómodas con el ajuste encendido, a su respuesta (antes de T09). Dos ramas en el carril A, tras el paso 4: `entrevista-respuestas` y `entrevista-agente`. Sobre de gasto: 3 USD; 0 € al mes |
| `017` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d) | US-006 · RF-015 | **Sin spec;** se escribe ya (D-262) y se construye sin esperar al precio: valores provisionales, cambiables en la configuración (F17) |
| `018-despliegue/` | Despliegue en un servidor de OVH, en dos partes: preparar y desplegar (paso 11; D-252 y D-264) | — · NFR-07 | **Escrita el 6-dic para Vercel, rehecha el 7-dic para OVH (D-264) y firmada el 7-dic. En construcción: parte 1, rama `despliegue-tareas` (T02 a T09: cola con varios `worker`, latido, parada ordenada, periódicas una sola vez, `/salud/cola` y gasto) fusionada el 7-dic (#82); `despliegue-servidor` (T10 a T12: guiones, imágenes privadas en la CI, publicar y copias; 7-dic) en su PR; falta la puerta T13, el lote de Mar.** Horma entera en un servidor de OVH con el Compose de producción: ~10-11 € al mes con IVA en vez de ~40-55 USD. Parte 1, ya, en el carril B (D-260): cinco `worker`, gasto y guiones de servidor, publicar y copias, con un solo lote de pruebas; parte 2, en la semana 2 (14 a 20-dic, D-261), con las comprobaciones en producción con datos inventados; el entorno de pruebas, en el paso 9 |
=======
| `016-entrevista/` | Entrevista por texto (sustituye a la parte 9b de la 009): catálogo de preguntas de comportamiento, sin evaluación psicológica, que propone Fable (F18, 130) y aprueba Mar, `entrevistador`, respuestas escritas o dictadas con el navegador, tabla de respuestas compartida con el envío y respuestas como fuente de CV, carta y estilo | US-008 · RF-014 | **Escrita y firmada el 7-dic (D-262, D-266 y D-267); ajustada con F18 el mismo día (D-270 a D-272, D-275 y D-276); sin construir.** Sin preguntas desde la oferta (D-266). Incómodas solo con «Incluir preguntas difíciles» en Configuración, apagado de fábrica, dos como mucho y con «Prefiero no contarlo» (D-270 y D-275); aviso al empezar (D-271 y D-276); un dilema como mucho (D-272). El catálogo espera a que Mar marque la tabla de F18 (T03). Dos ramas en el carril A, tras el paso 4: `entrevista-respuestas` y `entrevista-agente`. Sobre de gasto: 3 USD; 0 € al mes |
| `017-gasto-usuaria/` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d): topes por plan cambiables en Admin, un solo cálculo del margen, candidaturas del mes a la vista con aviso antes del límite, tope propio de lo que Horma puntúa sola y uso agregado para la administradora | US-006 · RF-015 · NFR-06 | **Escrita y firmada el 7-dic (D-262, D-273, D-274 y D-277); sin construir.** Valores de fábrica provisionales hasta F8, cambiables en Admin: 30 candidaturas al mes, 2 USD al día, 10 al mes y 0,10 al día para puntuar sola (D-273); puntúa sola al abrir Ofertas, con ese tope (D-274). Candidatura sin margen (D-277, con F19): sin margen del día, en espera y sola mañana; sin candidaturas o sin margen del mes, «Guardar para enero» y pregunta el día 1; el hueco de «Añadir 5 candidaturas», oculto hasta que F8 fije el precio. Dos ramas en el carril A, tras el paso 7: `gasto-topes` y `gasto-pantallas`. Sobre de gasto: 1 USD; 0 € al mes |
| `018-despliegue/` | Despliegue en un servidor de OVH, en dos partes: preparar y desplegar (paso 11; D-252 y D-264) | — · NFR-07 | **Escrita el 6-dic para Vercel, rehecha el 7-dic para OVH (D-264) y firmada el 7-dic. En construcción: parte 1, rama `despliegue-tareas` (T02 a T09: cola con varios `worker`, latido, parada ordenada, periódicas una sola vez, `/salud/cola` y gasto) fusionada el 7-dic (#82); faltan `despliegue-servidor` (T10 a T12) y la puerta T13.** Horma entera en un servidor de OVH con el Compose de producción: ~10-11 € al mes con IVA en vez de ~40-55 USD. Parte 1, ya, en el carril B (D-260): cinco `worker`, gasto y guiones de servidor, publicar y copias, con un solo lote de pruebas; parte 2, en la semana 2 (14 a 20-dic, D-261), con las comprobaciones en producción con datos inventados; el entorno de pruebas, en el paso 9 |
>>>>>>> origin/main

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming, repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
