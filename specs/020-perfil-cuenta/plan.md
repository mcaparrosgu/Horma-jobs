---
type: plan
title: Perfil por vistas, la entrevista y Cuenta — Plan
description: Piezas, archivos, ramas y costes de la spec 020 (paso 12 del PRD). Solo frontend y dos cambios pequeños de servicio («Terminar por hoy» y las rutas); sin agente, sin migración, 0 € al mes y 0 USD de evals. Tres ramas: rápidas, Perfil con la entrevista, y Cuenta.
tags: [plan, frontend, perfil, entrevista, cuenta]
status: active
sources: [./spec.md, ./clarifications.md, ../006-rediseno-2c/spec.md, ../016-entrevista/plan.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Perfil por vistas, la entrevista y Cuenta — Plan

Rutas relativas a `horma/web/`, del 11-dic (`832da8b`). Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** una página por vista (cinco HTML que repiten la carga del perfil; con una sola
página y su dirección por vista basta); un componente de menú emergente para «Más» (vale el «Plegable»); un borrador
de respuesta en la base para «Terminar por hoy» (S13); una columna nueva para saber si hay respuestas nuevas (vale
`estilo.analizada_en`, S14); un selector de tema de tres opciones (S15); y reescribir las 79 menciones de
«Configuración» en las specs (S17). Lo nuevo: un componente de la guía, cinco direcciones y una pestaña.

## Piezas

| Pieza | Dónde | Qué cambia |
|---|---|---|
| Rutas | `routers/paginas.py` | `/perfil/{vista}` sirve `perfil.html` (vista conocida; si no, a `/perfil`); `/cuenta` sirve `configuracion.html` (o el archivo renombrado); `/configuracion` redirige a `/cuenta`, como las de RF-10.1e |
| Cabecera | `static/comun.js` (`arrancar`, `PESTANAS`) | Cuatro pestañas; fuera persona, tema y «Salir» en la de usuaria; la de admin, igual |
| Perfil | `static/perfil.html`, `perfil.js` | Menú y cinco vistas en la misma página; la vista sale de `location.pathname` y se cambia con `history.pushState` y `popstate`; los contadores, de los datos que ya pide la página |
| Entrevista | `static/entrevista.js` | Pinta en la vista `/perfil/entrevista`; botones de RF-20.18; «Terminar por hoy» llama a la API nueva |
| «Terminar por hoy» | `services/entrevista.py`, su router | Acción nueva (`POST /api/entrevista/pausar`) que no pone `terminada_en` y reutiliza `_estilo_al_terminar` si hay respuestas con fecha posterior a `estilo.analizada_en`. `terminar` sigue para cuando no queda ninguna |
| Cuenta | `static/configuracion.html`, `configuracion.js` | Título «Cuenta» y apartado «Esta sesión» con el botón de `tema.js` y «Salir» |
| Estilos | `static/estilo.css` | Menú de apartados, pregunta de 21 px, cabecera del móvil en dos filas, `scroll-padding-top` y cabecera sin fijar por debajo de 500 px de alto |
| Textos | `static/textos.js`; `tools/evaluar_condiciones.py` | Los de RF-20.4 |
| Reutilizar | `static/configuracion.js`, `envio.js` | Tres radios; se guardan los mismos valores de hoy (S2) |
| Capturas | `tests/capturas.js`, `tests/capturas_datos.py` | Las cinco vistas, la entrevista en sus estados, Cuenta, Perfil sin CV, esperas y errores |

## Datos
Sin migración. `reutilizar text[]` (0058) y `estilo.analizada_en` (0015) ya existen. La entrevista sigue en curso
mientras `terminada_en` sea nulo.

## Ramas y orden
1. `f23-rapidas` (R): ya; un día del carril A entre todas (F23).
2. `perfil-vistas` (M y E): semana 3; unos 9 días (F23: 5 y 4). Las rápidas 1 y 9 se quitan al entrar M.
3. `cuenta` (C): semana 4; unos 3 días.

Cada rama sale de `main` al día y se fusiona antes de empezar la siguiente: tocan los mismos archivos.

## Coste
0 € al mes y 0 USD de evals. En uso, «Terminar por hoy» rehace «Cómo escribes» una vez por sesión con respuestas
nuevas (~0,03 USD estimado, sin medir; D-332), dentro del tope diario de la usuaria (NFR-06).

## Riesgos
- **Cruces con la 011 y la 017,** que tocan `configuracion.js`, `comun.js` y `textos.js` en las mismas semanas: `main`
  al día antes de cada rama y fusión por orden.
- **Enlaces a `/configuracion`** en correos ya enviados o en la PWA instalada: la redirección los cubre.
- **El botón de atrás** con `pushState`: se prueba en T09.
