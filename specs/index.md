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
- `001-ofertas/` — fuentes, ingesta y auditoría de ofertas. **Construida y verificada (evals reales, 14-nov).**
- `002-perfil-recomendacion/` — perfil desde el CV y recomendación. **Cerrada el 15-nov.**
- `003-candidatura/` — CV y carta adaptados y seguimiento. **Cerrada el 16-nov, con el bloque H (T01-T32).**
- `004-langgraph-salida/` — LangGraph, calidad, PWA y salida. **Cerrada el 17-nov.**
- `005-correcciones-profesor/` — CV maestro, ofertas propias, estilo y fuentes nuevas. **Cerrada el 19-nov.**
- `006-rediseno-2c/` — rediseño visual «Editorial» y guía de diseño. **Cerrada el 20-nov.**
- `007-ajustes-pantalla/` — ajustes de pantalla. **Cerrada el 20-nov.**
- `008-portada-ofertas/` — landing, catálogo, puntuación sin botón y avance con %. **Cerrada el 21-nov.**
- `009-cv-maestro-entrevista/` — huecos, avisos y puestos sugeridos (9a); la entrevista (9b) es la 016. **9a, cerrada el 21-nov; 9b, retirada.**
- `010-simplificacion/` — 4 pantallas y 4 clics, candidatura sin CV base, un agente por oferta, gasto, orden interno y correcciones (S1 a S10); lo que sobra (S11, F26). **S1 a S10, cerrados el 23-nov; S11, firmado (D-358), fusionado y probado por Mar el 20-dic (T92); mejoras de esa prueba, fusionadas (#26): edición con las mismas fuentes que preparar, «Dato dudoso» en una tarjeta, «Cómo lo leerán» con ayuda «?», vista previa tras aprobar y `.zip` con el último diseño.**
- `011-aplicacion-autonoma/` — medición de destinos (parte 1), envío y correo en modo prueba (parte 2) y envío real (parte 3). **Parte 1, cerrada; parte 2, construida en local salvo lo que D-355 deja para después de las cinco personas, y faltan los dos lotes de Mar (T30 y T47), en el servidor; parte 3, sin especificar.**
- `012-matcher-puestos/` — `matcher` y puestos afines. **Cerrada como «medido, B11 sin aprobar» (D-127); bloque R, la vuelta antes de usuarias reales, firmado (D-363 y D-364), construido; T21 medido el 20-dic, sin aprobar (14 de 20 con D-116 pidiendo 17; bloque R, T21); T15 medida (pasada 3 sin llegar en `citas`, D-363).**
- `013-calidad-cv-carta/` — calidad de CV y carta, con PDF comprobado. **Cerrada: puerta del paso 3 firmada el 10-dic (D-318).**
- `014-ingesta-vigilancia/` — ingesta programada, conectores, vigilancia y búsqueda por lugar (pasos 5 y 5b). **Puerta del paso 5 (T50), firmada el 16-dic (D-279, D-370 y D-374); paso 5b, en construcción, con el bloque I (datos de la oferta) firmado el 11-dic.**
- `015-privacidad-cuenta/` — privacidad y cuenta (RGPD y Configuración), con el CV original (bloque O) y el correo de ofertas nuevas (bloque N). **Construida y fusionada, con el bloque O, T37 a T41, T51 y T52; faltan el lote de Mar (T22) y, antes del paso 9, la tabla de proveedores «Por leer»; bloque N, firmado y sin construir; bloque P (filtro de datos delicados ampliado, nombre de pila y voluntariados; F27, D-387 y D-388), firmado el 20-dic, fusionado y desplegado el 23-dic, con el recuento de lo guardado hecho (T47).**
- `016-entrevista/` — entrevista por texto, con respuesta sugerida y dictado. **Construida y fusionada; del lote de Mar (T16), quedan móvil y dictado, en el servidor.**
- `017-gasto-usuaria/` — gasto por usuaria: planes, pase, paquete y topes, y la segunda vuelta por frase (bloque V). **Fusionadas `gasto-topes` (#1), `gasto-pantallas` (#2) y el bloque V (#150); falta la puerta (T12, lote de Mar en el servidor). Bloque X (lotes y medida del ahorro, F29 y F30), firmado el 20-dic (D-391); sin construir.**
- `018-despliegue/` — Horma en un servidor propio, en Netcup: preparar (parte 1) y desplegar (parte 2). **Partes 1 y 2, cerradas (T19, 22-dic: Horma en producción en hormajobs.com con los datos de Mar); T20, en el paso 9.**
- `019-cobro/` — cobro y condiciones de uso (paso 8b). **Firmada el 11-dic (D-342); condiciones de uso (T02, T03 y T05), construidas y sin publicar; faltan T04 (D-311) y el cobro.**
- `020-perfil-cuenta/` — Perfil por vistas, la entrevista como vista y «Cuenta» (paso 12). **Firmada el 11-dic; bloques R, M, E y C (`cuenta`, T17 a T20), construidos y fusionados (#25 y #30); falta el lote de Mar (T21).**
- `021-rediseno-calma/` — rediseño «Calma» de todas las pantallas, «Avísame» y la demo pública (paso 13). **Firmada el 23-dic; en construcción:** T01 (base visual) hecha; los colores de D-404, por aplicar; T10 («Avísame», servidor) hecha y apagada.

**Antes de usuarias reales:** lo que pide el [PRD](./prd.md), paso 9 (qué incluye y de qué depende), y además
`evals-reales` con el set `ofertas` estable, el repaso a 390 px de todas las pantallas (006 T17 y 010 T36, con
`tests/capturas.js`) y `/costes` revisado en el móvil.
