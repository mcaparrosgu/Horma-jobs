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
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **En construcción** (paso 3, carril A; firmada el 26-nov). Hechos: bloques H (#79), R (#86) y D (#91), T18 (seis diseños con color, #96; D-281), T14, T15 (eval `cv` aprobado el 8-dic, ~4,58 USD de 5), T22, T23 (casilla «Sin carta», migración 0053) y T25 (buscadores en Ofertas y Candidaturas, 9-dic). Lote D hecho por Mar el 9-dic: arreglos D.1 a D.8 fusionados (#122; D-301 y D-302). **Faltan:** T24 (tiempo de preparación: medida, abierta hasta firmar la puerta) y T21 (firmar la puerta del lote D, que incluye abrir los PDF de T18). Detalle y gasto, en su `tasks.md` |
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017 | **En construcción** (paso 5, carril B; firmada el 30-nov, D-165). Hecho: ingesta programada con ritmo, «Buscar por lugar», calificación (T56), navegador propio para SAE y Castilla-La Mancha, caché y lotes (D-247), conector de Apify con las muestras de LinkedIn, Indeed e InfoJobs (T40 a T42), vigía de salud (T45), lote C (#94) y pasadas que cierran de verdad (#97). Lever y Ashby, construidas y sin activar (D-268). **Corte (D-253):** T44 (lote C de Mar) hecha el 9-dic: **el paso 5 solo espera a la puerta T50** (7 días seguidos con pasada completa por fuente, D-279; hasta el 15-dic). Un clic sin éxito de Castilla-La Mancha corta la pasada en vez de dar error (9-dic). **Paso 5b** (carril B; D-260): T26, T27, T31, T33, T36, T39, T42 (segundo conector de InfoJobs), T43, T46, T47 y lo que quede de F13 y F15. Detalle, en su `tasks.md` |
| `015-privacidad-cuenta/` | Privacidad y cuenta (RGPD y Configuración): entrada cerrada, nombre y contacto fuera del modelo, datos delicados quitados antes, borrar (30 días de gracia) y descargar, Configuración, textos legales y los nueve hallazgos de F9 | US-003 · RF-012, RF-013 · NFR-04 | **Escrita y firmada el 7-dic; construida (T02 a T21) y fusionada el 9-dic:** `entrada-cerrada` (#90), `privacidad-modelo` (#98; migración 0051; eval `perfil` aprobado, 0,40 USD), `privacidad-seguridad` (#110; migración 0054), T13 (tabla de proveedores firmada por Mar el 8-dic; «Por leer» antes del paso 9) y `privacidad-cuenta` (#112; migración 0055). **Falta el lote de pruebas de Mar (T22).** Sobre de gasto: 2,5 USD; 0 € al mes. RT-21 y RT-22 nuevos |
| `016-entrevista/` | Entrevista por texto (sustituye a la parte 9b de la 009): catálogo de preguntas de comportamiento, sin evaluación psicológica, que propone Fable (F18, 130) y Mar aprobó recortado a 100 (D-282), `entrevistador`, respuestas escritas o dictadas con el navegador, tabla de respuestas compartida con el envío, respuestas como fuente de CV, carta y estilo, y respuesta sugerida, una orientación que no se guarda | US-008 · RF-014 | **Escrita y firmada el 7-dic (D-262, D-266 y D-267); ajustada con F18 el mismo día (D-270 a D-272, D-275 y D-276); en construcción.** Sin preguntas desde la oferta (D-266). Incómodas solo con «Incluir preguntas difíciles» en Configuración, apagado de fábrica, dos como mucho y con «Prefiero no contarlo» (D-270 y D-275); aviso al empezar (D-271 y D-276); un dilema como mucho (D-272). Catálogo aprobado: Mar marcó la tabla de F18 y lo recortó a 100 preguntas (D-282; T03 hecha, #100). Dos ramas en el carril A, tras el paso 4: `entrevista-respuestas` y `entrevista-agente`. **`entrevista-respuestas` construida y fusionada (T02 a T08, #120, 9-dic):** evals con modelo real aprobados, 1,62 USD. **`entrevista-agente` (en curso, subida a origin): T09 a T14 hechas** (agente `entrevistador`, eval 15/15 con 0,03 USD, tarea `preparar_entrevista`, «Tu entrevista» en Perfil y ajuste en Configuración, política `2026-12-09`, docs). **T17, construida sin gasto** (`orientador_respuesta`, set de 15 casos en simulado); faltan su eval real, las capturas y la comprobación en navegador, T15 y T16. Respuesta sugerida (D-289 a D-293; RF-16.38 y T17), añadida y firmada el 9-dic (T01b); si el modelo pequeño no es viable, decide Mar entre la guía fija y subir el precio. Sobre de gasto: 4 USD (D-291; eran 3); 0 € al mes |
| `017-gasto-usuaria/` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d): planes gratuito y pase de 30 días con topes cambiables en Admin, paquete de 5 candidaturas, códigos de pase, candidatura de ejemplo, un solo cálculo del margen, candidaturas del pase a la vista con aviso antes del límite, tope propio de lo que Horma puntúa sola y uso agregado para la administradora | US-006 · RF-015 · NFR-06 | **Escrita y firmada el 7-dic (D-262, D-273, D-274 y D-277) y ajustada el 9-dic con F8 (D-286 a D-288; supuestos aceptados por Mar, D-296); sin construir.** Gratuito: perfil, ofertas ordenadas por parecido, compatibilidad de sus 10 más parecidas una vez y candidatura de ejemplo; sin candidaturas; 0,30 USD al mes y al día. Pase de 30 días que no se renueva (9,99 €): 20 candidaturas, 8 USD por pase, 2 al día y 0,10 al día para puntuar sola (D-274). Paquete de 5 (3,99 €): no caduca, vale sin pase y sube 1,2 USD el tope. Códigos de pase en Admin: sin cobro, la única forma de tener un pase. Candidatura sin margen (D-277, con F19): sin margen del día, en espera y sola mañana; sin candidaturas o sin margen del periodo, «Guardar oferta» y pregunta al volver a tener candidaturas. El cobro (Stripe, pago único), en la 019 (D-297); hasta que se encienda, los botones de compra, ocultos. Dos ramas en el carril A, tras el paso 7: `gasto-topes` y `gasto-pantallas`. Sobre de gasto: 1 USD; 0 € al mes |
| `018-despliegue/` | Despliegue en un servidor de OVH, en dos partes: preparar y desplegar (paso 11; D-252 y D-264) | — · NFR-07 | **Firmada el 7-dic (rehecha para OVH, D-264). Parte 1 cerrada** (cola con varios `worker`, guiones, imágenes privadas en la CI, publicar y copias; #82 y #89; puerta T13 con el lote de Mar el 8-dic; construir tras un antivirus que intercepta el TLS, T21, D-216, #113). **Queda la parte 2** (T14 en adelante, semana 2, 14 a 20-dic, D-261, tras T50): primera publicación y comprobaciones en producción con datos inventados, con SSH y `/admin` solo por Tailscale y el 22 cerrado al público (9-dic, D-299). Horma entera en un servidor de OVH con el Compose de producción: ~10-11 € al mes con IVA en vez de ~40-55 USD; el entorno de pruebas, en el paso 9 |
| `019-cobro/` | Cobro y condiciones de uso (paso 8b): pago único con Stripe para el pase y el paquete, botones de compra, confirmación, desistimiento y condiciones de uso con el aviso de D-284 | — · RF-018, RF-019 | **Sin escribir; la escribe Opus en la semana 2 o 3** (D-297, 9-dic). Se construye tras el paso 8, en el carril A, con Stripe en modo de prueba (0 € mientras esté apagado; ~3-4 días). Las condiciones de uso se publican desde el paso 9; el cobro se enciende con el «sí» del abogado, los trámites previos y la cuenta de Stripe verificada |

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming en su mínimo
(D-294), lector de URL por capas (D-295), condiciones de uso (019, D-297), repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
