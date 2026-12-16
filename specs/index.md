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
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Cerrada el 17-nov.** Despliegue local con Compose; en un servidor propio, en el paso 11 (spec 018; D-264).
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Cerrada el 19-nov; quedó sin enviar el
  correo a Greenhouse.** Jobicy y Himalayas activas; Adzuna e InfoJobs inactivas; Greenhouse, activada el 1-dic desde la 014 (D-187). Remotive, fuera de la semilla (D-144).
- `006-rediseno-2c/` — rediseño visual «Editorial» y guía de diseño. **Cerrada el 20-nov.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Cerrada el 20-nov.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Cerrada el 21-nov.** RF-8.5 es
  sustituido por la spec 017 (RF-17.11 a 17.13).
- `009-cv-maestro-entrevista/` — 9a (huecos, avisos, puestos sugeridos) y 9b (entrevista). **9a cerrada el 21-nov.
  9b retirada:** la entrevista es la spec 016.
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, 1 USD al día, orden
  interno y correcciones (bloques S1 a S10). **Cerrada el 23-nov.** **Bloque S11** (lo que sobra, F26: quitar LangGraph y
  el código de reserva, la cola por lo que ella espera y Ofertas sin esperas en fila; D-354 y D-356; T76 a T92):
  **firmado el 12-dic** (D-358), hechas T80, T85, T89, T90, T84 y T77 a T79 (fusionadas) y T86, T87 y T88 (sin fusionar), lo demás sin construir; va antes de la 020, y lo que cruza con la ingesta se fusionó tras T50 (16-dic).

## Pendiente
Qué es cada una, por qué y en qué orden se construye: [PRD](./prd.md), sección 4. La tabla va por número de spec.

| Spec | Qué | PRD | Estado |
|---|---|---|---|
| `011-aplicacion-autonoma/` | Parte 1: medición de destinos y mejoras pequeñas. Parte 2: envío y correo, en modo prueba. Parte 3 (envío real): se especifica por adelantado y su canal se prueba contra una copia grabada del portal (F17) | US-001, US-007 · RF-001 a 005, RF-016 | **Parte 1 cerrada.** **Parte 2, en construcción** (paso 7, modo prueba): construidos los bloques B, C, D, F y H y, del I, los lectores de alertas. G: el buzón, la copia y su limpieza, construidos en local (T34 a T36 y T39; SES, sin probar contra AWS). Cerrado con la versión única de la política (T40, #164). **Faltan** los dos lotes de Mar (T30 y la puerta, T47), en el servidor. **Tras la prueba con las cinco personas** (D-355): las alertas (bloque I, T50 a T56) y seguir las respuestas (bloque G2: T37, T38 y T39b, con el paso 10). **Parte 3** (envío real): sin especificar |
| `012-matcher-puestos/` | `matcher` y puestos afines | US-002 · RF-006, RF-007 | **Paso 2 cerrado como «medido, B11 sin aprobar»** (28-nov, D-127). Bloques P, N y V construidos. La nota llega a los umbrales (0,907-0,926; orden 6 de 6), pero hay rechazos graves (D-115) y la revisión a ciegas (B11) da 15 de 20, con 17 como mínimo. T15 y T21 sin dar por hechas. **Bloque R** (la vuelta, antes de usuarias reales; T32 a T36, con T15 y T21): firmado (D-363 y D-364), sin construir (carril B, D-362) |
| `013-calidad-cv-carta/` | Calidad de CV y carta, con PDF comprobado | US-004 · RF-008, RF-009 | **Construida y puerta del paso 3 firmada el 10-dic (D-318).** Lote D con sus arreglos (D-301, D-302, D-313 a D-315; T26) y tiempos medidos (T24). La segunda vuelta del juez, que dobla coste y tiempo, se ataca en la 017 (D-320; bloque V, retoque por frase, D-337) |
| `014-ingesta-vigilancia/` | Ingesta programada, conectores, ritmo (RT-15 a RT-19), vigilancia y búsqueda por lugar | US-005 · RF-010, RF-011, RF-017, RF-020 | **En construcción** (paso 5, carril B; firmada el 30-nov, D-165). Falta la puerta T50 (7 días seguidos con pasada completa por fuente, D-279; hasta el 15-dic, Himalayas el 16) y el paso 5b (D-260): T26, T27, T31, T33, T36, T39, T42 (segundo conector de InfoJobs), T43, T46, T47, el bloque I (datos de la oferta: contrato, jornada y modalidad desde las fuentes y «Solo las que lo dicen», D-324; T57 a T63, firmado el 11-dic) y lo que quede de F13 y F15. Detalle, en su `tasks.md` |
| `015-privacidad-cuenta/` | Privacidad y cuenta (RGPD y Configuración): entrada cerrada, nombre y contacto fuera del modelo, datos delicados quitados antes, borrar (30 días de gracia) y descargar, Configuración, textos legales y los nueve hallazgos de F9 | US-003, US-009 · RF-012, RF-013, RF-021 · NFR-04 | **Construida y fusionada.** Falta el lote de pruebas de Mar (T22) y la tabla de proveedores «Por leer», antes del paso 9. **Bloque N** (correo con tus ofertas nuevas, D-324; T24 a T29): firmado, sin construir (carril B, D-362). **Bloque O** (archivo original del CV, D-336 y D-353; T31 a T36): firmado (D-340; versión del 12-dic, D-353); **construido** (12-dic, T31 a T35; migración 0063) y **cerrado** (13-dic, T36: prueba de Mar en local y purga de los 3 originales de antes, con su OK). T37 (el motivo de una baja, en un CV de varias líneas), arreglado y fusionado (#159). T38 a T40 (F27: H2, H3 y H9; H7; H10 sin lo que depende de H1), hechas en `f27-arreglos` (#6), sin fusionar |
| `016-entrevista/` | Entrevista por texto (sustituye a la parte 9b de la 009): catálogo de preguntas de comportamiento, sin evaluación psicológica, que propone Fable (F18, 130) y Mar aprobó recortado a 100 (D-282), `entrevistador`, respuestas escritas o dictadas con el navegador, tabla de respuestas compartida con el envío, respuestas como fuente de CV, carta y estilo, y respuesta sugerida, una orientación que no se guarda | US-008 · RF-014 | **Construida y fusionada** (#120 y #125), con las capturas hechas (10-dic). Lote 6 de Mar (T16, D-306): escritorio, hecho el 10-dic (17:17; arreglos en #141); queda móvil y dictado, en el servidor. Puntuación al dictar (T19, D-319), construida y medida (10-dic) |
| `017-gasto-usuaria/` | Gasto por usuaria (sustituye a RF-8.5 y RF-10.9d): planes gratuito y pase de 30 días con topes cambiables en Admin, paquete de 5 candidaturas, códigos de pase, candidatura de ejemplo, un solo cálculo del margen, candidaturas del pase a la vista con aviso antes del límite, tope propio de lo que Horma puntúa sola y uso agregado para la administradora; segunda vuelta de la candidatura por frase (bloque V) | US-006, US-004 · RF-015, RF-008 · NFR-06, NFR-01, NFR-03 | **Firmada** (D-286 a D-288, D-296). En construcción: `gasto-topes` (#1) y `gasto-pantallas` (#2) construidas, sin fusionar hasta el 16-dic. **Bloque V** (retoque por frase, D-337 y D-338; T13 a T19): construido, medido (0,159 USD por candidatura; `cv` 46 de 46, 0 inventadas) y fusionado (#150). Sobre de gasto: ~11,6 USD como máximo (D-352) |
| `018-despliegue/` | Despliegue en un servidor propio, en Netcup, en dos partes: preparar y desplegar (paso 11; D-252, D-264 y D-365) | — · NFR-07 | **Firmada** (proveedor cambiado el 13-dic, D-365). **Parte 1 cerrada.** **Queda la parte 2** (T14 en adelante, con el servidor ya entregado (contratado y pagado el 14-dic, entregado el 15-dic a las 11:54; D-365); sin tocar T50; la mudanza, tras T50): primera publicación y comprobaciones en producción con datos inventados, con SSH y `/admin` solo por WireGuard propio y el 22 cerrado al público (D-299, D-328). Precio, en su plan, «Costes»; el entorno de pruebas, en el paso 9 |
| `019-cobro/` | Cobro y condiciones de uso (paso 8b): pago único con Stripe Checkout para el pase y el paquete (apagado, prueba solo para administradoras, y real), botones de compra en los huecos de la 017, dos casillas antes de pagar (D-341), confirmación y factura, «Tus compras» con «Desistir del contrato aquí» y devolución proporcional, y condiciones de uso con el aviso de D-284 | US-006 · RF-018, RF-019 · NFR-04, NFR-09, NFR-10 | **Firmada el 11-dic** (T00, D-342). Se construye del 7 al 14-ene, antes de usuarias (D-330), con la 017 y el bloque C de la 020 en `main`, en el carril A: `condiciones` y luego `cobro` (~4 días), con Stripe en modo de prueba. Antes, Mar abre la cuenta de Stripe de prueba (T01). Sin agente; una migración; 0 € y 0 USD. Las condiciones se publican desde el paso 9; el cobro se enciende con el «sí» del abogado, los trámites previos, la cuenta de Stripe verificada y la factura confirmada (T21) |
| `020-perfil-cuenta/` | Perfil por vistas, la entrevista y «Cuenta» (paso 12; auditoría F23): las once rápidas, Perfil con un menú de cinco vistas, la entrevista como vista con «Terminar por hoy» y la pestaña «Cuenta», que sustituye a Configuración (D-329, D-330, D-332) | — · RF-022 · RF-012, RF-014 · NFR-09 | **Firmada el 11-dic** (T00, D-262). Bloque R (T01 a T07), hecho el 11-dic; el resto, sin construir. M, E y C, en las semanas 3 y 4 del carril A (21-dic a 3-ene), antes del cobro. Sin agente, sin migración y 0 USD |

**Antes de usuarias reales, además:** `evals-reales` en la CI (con el set `ofertas` estable), red-teaming en su mínimo
(D-294), lector de URL por capas (D-295), cobro y condiciones de uso, construidos (019, D-297, D-330), Perfil con menú de vistas, la entrevista como vista y la pestaña «Cuenta» (spec 020; semanas 3 y 4 del carril A, D-330), repaso a
390 px de todas las pantallas (006 T17 y 010 T36, con `tests/capturas.js`), `/costes` revisado en el móvil y prueba
con cinco personas.
