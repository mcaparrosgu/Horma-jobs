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
| `011-aplicacion-autonoma/` | Parte 1: medición de destinos y mejoras pequeñas. Parte 2: envío y correo, en modo prueba. Parte 3 (envío real): se especifica por adelantado y su canal se prueba contra una copia grabada del portal (F17) | US-001, US-007 · RF-001 a 005, RF-016 | **Parte 1 cerrada el 25-nov** (paso 1); la lectura por URL se retoma al volver a Ofertas (T08f). **Parte 2 firmada el 1-dic (D-178 a D-181), sin construir:** paso 7, semanas 3 y 4, con Horma ya en el servidor (D-260 y D-261); dos lotes de pruebas (D-262). Incluye las alertas de empleo (InfoJobs, Indeed y LinkedIn; RF-11.36 a 11.36i, firmados el 4-dic, D-214 y D-215), cuyas tareas escribe Opus en la semana 2. **Parte 3** (envío real): su canal se prueba contra una copia grabada del portal (F17); Opus la especifica en la semana 3 |
| `012-matcher-puestos/` | `matcher` y puestos afines | US-002 · RF-006, RF-007 | **Paso 2 cerrado como «medido, B11 sin aprobar»** (28-nov, D-127). Bloques P, N y V construidos. La nota llega a los umbrales (0,907-0,926; orden 6 de 6), pero hay rechazos graves (D-115) y la revisión a ciegas (B11) da 15 de 20, con 17 como mínimo. T15 y T21 sin dar por hechas. **Se vuelve al `matcher` antes de usuarias reales** |
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **En construcción** (paso 3, carril A; firmada el 26-nov). Hechos los bloques H (#79), R (#86) y D (#91) y T18 (seis diseños con color, #96; D-281): citas y contacto en el PDF, rúbricas y eliminatorios, «Cómo lo leerán» con tres lectores (programas, `lector-ia` y persona de selección), «Ideas para medirlo», editor con formato y landing (migraciones 0045 y 0047 a 0050). **Hechas también T14, T15 (eval `cv` aprobado el 8-dic: 39 casos más 31 y 32 repetidos, ~4,58 USD de 5), T22 (el sondeo ya no se corta al cambiar de pestaña) T23 (casilla «Sin carta», migración 0053) y T25 (buscadores en Ofertas y Candidaturas, 9-dic).** **Faltan:** T24 (tiempo de preparación: medida, abierta hasta el lote D) y T21 (prueba de Mar, lote D, preparada; incluye abrir los PDF de T18). Pasadas y gasto, en su `tasks.md` |
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017 | **En construcción** (paso 5, carril B; firmada el 30-nov, D-165). Hechos: lectura con ritmo, ingesta programada, «Buscar por lugar», regla de calificación (T56), navegador propio para SAE y Castilla-La Mancha (activas), caché y entrega en lotes (D-247), conector de Apify con las muestras de LinkedIn, Indeed e InfoJobs (T40 a T42) y vigía de salud (T45); pasadas que no cerraban (SAE, McDonald's, Castilla-La Mancha) y lote C (#94); pasada sin cierre falso, aviso del vigía por fuente e índices (#97). Lever y Ashby, construidas y sin activar (D-268, al 5b). **Corte (D-253):** el paso 5 se cierra con T44 (lote C de Mar) y la puerta T50 (7 días seguidos con pasada completa; corre de fondo hasta el 15-dic); de T42 solo queda el segundo conector de InfoJobs, que va al 5b. **Paso 5b** (carril B, tras desplegar; D-260): T26, T27, T31, T33, T36, T39, T42, T43, T46, T47 y lo que quede de F13 y F15. Detalle, en su `tasks.md` |
| `015-privacidad-cuenta/` | Privacidad y cuenta (RGPD y Configuración): entrada cerrada, nombre y contacto fuera del modelo, datos delicados quitados antes, borrar (30 días de gracia) y descargar, Configuración, textos legales y los nueve hallazgos de F9 | US-003 · RF-012, RF-013 · NFR-04 | **Escrita y firmada el 7-dic. En construcción: `entrada-cerrada` (T02) hecha el 7-dic en el carril B** (D-262, D-265; `HORMA_ENTRADA` cerrada de fábrica, lista de pruebas por correo verificado y datos de la responsable en ajustes); fusionada el 7-dic (#90); `privacidad-modelo` (T03 a T07; migración 0051) hecha el 8-dic, con su eval `perfil` aprobado (0,40 USD); `privacidad-seguridad` (T08 a T12, migración 0054) hecha y probada el 8-dic; T13 hecha, con la tabla de proveedores firmada por Mar el 8-dic («Por leer» antes del paso 9); y `privacidad-cuenta` (carril A; empezó el 8-dic; migración 0055 `s15_cuenta`): T14 a T21 hechas (descargar, baja y recuperar, borrar un CV y una candidatura, inactividad, Configuración y textos legales), falta el lote de pruebas de Mar (T22). Sobre de gasto: 2,5 USD; 0 € al mes. RT-21 y RT-22 nuevos |
| `016-entrevista/` | Entrevista por texto (sustituye a la parte 9b de la 009): catálogo de preguntas de comportamiento, sin evaluación psicológica, que propone Fable (F18, 130) y Mar aprobó recortado a 100 (D-282), `entrevistador`, respuestas escritas o dictadas con el navegador, tabla de respuestas compartida con el envío, respuestas como fuente de CV, carta y estilo, y respuesta sugerida, una orientación que no se guarda | US-008 · RF-014 | **Escrita y firmada el 7-dic (D-262, D-266 y D-267); ajustada con F18 el mismo día (D-270 a D-272, D-275 y D-276); sin construir.** Sin preguntas desde la oferta (D-266). Incómodas solo con «Incluir preguntas difíciles» en Configuración, apagado de fábrica, dos como mucho y con «Prefiero no contarlo» (D-270 y D-275); aviso al empezar (D-271 y D-276); un dilema como mucho (D-272). Catálogo aprobado: Mar marcó la tabla de F18 y lo recortó a 100 preguntas (D-282; T03 hecha, #100). Dos ramas en el carril A, tras el paso 4: `entrevista-respuestas` y `entrevista-agente`. Respuesta sugerida (D-289 a D-293; RF-16.38 y T17), añadida y firmada el 9-dic (T01b); si el modelo pequeño no es viable, decide Mar entre la guía fija y subir el precio. Sobre de gasto: 4 USD (D-291; eran 3); 0 € al mes |
| `017-gasto-usuaria/` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d): planes gratuito y pase de 30 días con topes cambiables en Admin, paquete de 5 candidaturas, códigos de pase, candidatura de ejemplo, un solo cálculo del margen, candidaturas del pase a la vista con aviso antes del límite, tope propio de lo que Horma puntúa sola y uso agregado para la administradora | US-006 · RF-015 · NFR-06 | **Escrita y firmada el 7-dic (D-262, D-273, D-274 y D-277) y ajustada el 9-dic con F8 (D-286 a D-288; supuestos aceptados por Mar, D-296); sin construir.** Gratuito: perfil, ofertas ordenadas por parecido, compatibilidad de sus 10 más parecidas una vez y candidatura de ejemplo; sin candidaturas; 0,30 USD al mes y al día. Pase de 30 días que no se renueva (9,99 €): 20 candidaturas, 8 USD por pase, 2 al día y 0,10 al día para puntuar sola (D-274). Paquete de 5 (3,99 €): no caduca, vale sin pase y sube 1,2 USD el tope. Códigos de pase en Admin: sin cobro, la única forma de tener un pase. Candidatura sin margen (D-277, con F19): sin margen del día, en espera y sola mañana; sin candidaturas o sin margen del periodo, «Guardar oferta» y pregunta al volver a tener candidaturas. El cobro (Stripe, pago único), en la 019 (D-297); hasta que se encienda, los botones de compra, ocultos. Dos ramas en el carril A, tras el paso 7: `gasto-topes` y `gasto-pantallas`. Sobre de gasto: 1 USD; 0 € al mes |
| `018-despliegue/` | Despliegue en un servidor de OVH, en dos partes: preparar y desplegar (paso 11; D-252 y D-264) | — · NFR-07 | **Escrita el 6-dic para Vercel, rehecha el 7-dic para OVH (D-264) y firmada el 7-dic. En construcción: parte 1, rama `despliegue-tareas` (T02 a T09: cola con varios `worker`, latido, parada ordenada, periódicas una sola vez, `/salud/cola` y gasto) fusionada el 7-dic (#82); `despliegue-servidor` (T10 a T12: guiones, imágenes privadas en la CI, publicar y copias) fusionada el 7-dic (#89); puerta T13 cerrada el 8-dic con el lote de Mar («T13 hecho y todo correcto»): **parte 1 cerrada;** queda la parte 2 (T14 en adelante, semana 2).** Horma entera en un servidor de OVH con el Compose de producción: ~10-11 € al mes con IVA en vez de ~40-55 USD. Parte 1, ya, en el carril B (D-260): cinco `worker`, gasto y guiones de servidor, publicar y copias, con un solo lote de pruebas; parte 2, en la semana 2 (14 a 20-dic, D-261), con las comprobaciones en producción con datos inventados; el entorno de pruebas, en el paso 9 |
| `019-cobro/` | Cobro y condiciones de uso (paso 8b): pago único con Stripe para el pase y el paquete, botones de compra, confirmación, desistimiento y condiciones de uso con el aviso de D-284 | — · RF-018, RF-019 | **Sin escribir; la escribe Opus en la semana 2 o 3** (D-297, 9-dic). Se construye tras el paso 8, en el carril A, con Stripe en modo de prueba (0 € mientras esté apagado; ~3-4 días). Las condiciones de uso se publican desde el paso 9; el cobro se enciende con el «sí» del abogado, los trámites previos y la cuenta de Stripe verificada |

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming en su mínimo
(D-294), lector de URL por capas (D-295), condiciones de uso (019, D-297), repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
