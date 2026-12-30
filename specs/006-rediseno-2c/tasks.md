---
type: tasks
title: rediseno-2c — Desglose de tareas
description: Tareas pequeñas y comprobables del rediseño 2c. Cada una empieza con un test que falla y se comprueba en el navegador a 1280 y 390 px, en claro y en oscuro.
tags: [tareas, frontend, diseno, tokens, accesibilidad]
status: active
sources: [./plan.md]
generated: { at: 2026-11-19 }
verified: { by: human, at: 2026-11-19 }
stale_after: null
---

# rediseno-2c — Tareas

### Bloque A · Spec
- [x] T01 — Spec 006: `clarifications.md`, `spec.md`, `plan.md` y `tasks.md`; entrada en `specs/index.md` (cubre todo).
  - Test: Mar lee la spec y la firma (`verified`).

### Bloque B · Base común (RF-6.1-6.4, RF-6.10)
- [x] T02 — Tokens y fuentes (RF-6.1-6.1c, RF-6.2-6.2c): `tokens.css` con la paleta clara y la oscura (por
  `@media` y por `[data-theme]`), la escala tipográfica y `@font-face`; las fuentes woff2 con `OFL.txt` en
  `static/fuentes/`.
  - Test: `tokens.css` declara las dos familias, y los archivos existen y se sirven. El oscuro define los mismos
    tokens que el claro.
- [x] T03 — `estilo.css` reescrito con los componentes (RF-6.4, RF-6.7c, RF-6.7f): los de RF-6.4 con las clases
  del plan; foco visible, cortes a 900 px y `prefers-reduced-motion`; fuera `.pp`, los radios y las sombras.
  - Test: sin hex, `rgb(` ni familias fuera de `tokens.css`; sin `border-radius` distinto de 0;
    `:focus-visible` con `var(--focus)`.
- [x] T04 — Cabecera común y tema (RF-6.1d, RF-6.3-6.3d): `arrancar()` pinta la marca, las 6 pestañas
  (`aria-label="Principal"`), el nombre con su inicial (de `/api/perfil`), el botón de tema y «Salir»; `tema.js`
  en `<head>`; cabecera mínima en la portada, Ingesta y Costes; en todos los HTML, sin `.pp`, con `tokens.css`
  antes de `estilo.css` y `tema.js`.
  - Test: toda página, salvo offline, enlaza `tokens.css` y `tema.js`; ninguna lleva `class="pp"`; en
    `comun.js`, «Principal», `aria-current` y nada de `img`; `index.html` admite `tema.js`. Se actualizan los
    tests de las fases 2 y 3 que pedían `pp`.
- [x] T05 — PWA (RF-6.10): en el manifiesto, `theme_color` y `background_color` 2c; dos `<meta theme-color>` en
  cada HTML; `sw.js` con la caché nueva, que precarga los tokens, `tema.js` y las fuentes; `offline.html` con el
  estilo 2c.
  - Test: el test de la PWA, con los valores nuevos; «Sin conexión» se mantiene.
- [x] T06 — Guardas de textos (RF-6.8): un test que busca «match», «ATS» y «trazabilidad» en los textos visibles
  de los HTML y JS, y corrige lo que encuentre.
  - Test: el propio test, que tiene que pasar en verde.

### Bloque C · Recomendadas (RF-6.5)
- [x] T07 — Estructura y filtros (RF-6.5, RF-6.5f): h1 y entradilla; panel `role="search"` con los mismos ids, en
  una rejilla de 4 columnas, y «Buscar» como primario; contador con `aria-live` y «Recomendar»; «Cómo leer…» como
  plegable `<details>`.
  - Test: los asserts actuales (`contador`, `filtros`, `details` y valores de `orden`), además de
    `role="search"` y `aria-live`.
- [x] T08 — Tabla de escritorio (RF-6.5b, RF-6.5c): las columnas Oferta · Puesto · Compatibilidad · Salario ·
  Lugar · Publicado, más el chevrón; las celdas de RF-6.5c, con la barra `role="meter"`; «Sin puntuar» y «No
  publicado».
  - Test: las columnas y su `AYUDA`; `meter`, `aria-valuenow`; no aparece «Condiciones» ni `cond-`; no queda
    `<progress>`.
- [x] T09 — Fila desplegable con acciones (RF-6.5d): la fila de detalle con «Por qué te la recomendamos», la
  explicación, las citas y los avisos; «Corregir explicación» (el formulario actual) y «Preparar candidatura» (con
  los casos 409); la primera fila, abierta; los clics internos no pliegan la fila.
  - Test: `aria-expanded`, `aria-controls`, «Corregir explicación», `/correccion`, «Preparar candidatura» y
    «Preparar otra igualmente». Se actualiza el assert de «Modificar».
- [x] T10 — Móvil y ayudas «?» (RF-6.5e, RF-6.7b): de 900 px para abajo, las tarjetas `<article>` visuales con el
  orden de RF-6.5e; «Más filtros» / «Menos filtros»; la ayuda «?» como globo propio (foco, clic, Esc).
  - Test: `@media (max-width: 900px)` con `.tabla-ofertas` y `attr(data-`; `#mas-filtros` con `aria-expanded`;
    el botón «?» con `aria-label` «Qué significa …» y sin depender de `title`.

### Bloque D · Resto de pantallas (RF-6.6)
- [x] T11 — Portada (RF-6.3e, RF-6.6): sin sesión, marca, h1 y «Entrar con Google» como primario; con sesión, h1
  «Ofertas», el catálogo como lista editorial y las etiquetas de auditoría con texto.
  - Test: los asserts actuales de la portada (sin `textarea`, solo scripts externos y «Añadida por ti»).
- [x] T12 — Perfil (RF-6.6): CV subidos como lista editorial, la subida en un panel, guía y preguntas plegables,
  secciones con etiquetas mono y visor en un diálogo con borde.
  - Test: los asserts actuales de perfil (`visor`, `estilo`, `escrito-por-ella`, las frases de RF-5.1d).
- [x] T13 — Preferencias y Añadir oferta (RF-6.6): en Preferencias, los grupos en paneles y «Guardar» como
  primario; en Añadir oferta, URL o texto en un panel y la lista de las últimas añadidas.
  - Test: los asserts actuales (`sueldo-minimo`, `type="number"`, `url`, `formulario`, `textarea` y «Apify»).
- [x] T14 — CV base (RF-6.6, RF-6.7e): el documento con la hoja 2c; historial y diferencias, con lo añadido en
  tinta y lo quitado tachado; la visibilidad por experiencia; las acciones como secundarios.
  - Test: los asserts actuales de `cv-base.js` y `.linea-anadida`, `.linea-quitada` y `line-through`.
- [x] T15 — Candidaturas y Candidatura (RF-6.6): el tablero con cabeceras mono, que se apila en móvil, y
  «Cerradas» plegada; en el detalle, «Revisa esto» en un panel, los documentos, «Detalles» plegado y «Aprobar y
  descargar» como único primario.
  - Test: los asserts actuales de la fase 3 (`.tablero` dentro de `@media (max-width: 760px)` y los textos
    literales).

### Bloque E · Admin (RF-6.3d, RF-6.6)
- [x] T16 — Ingesta y Costes (RF-6.3d, RF-6.6): la cabecera mínima, tablas de datos, el editor JSON en mono y
  estados con texto.
  - Test: los asserts actuales (`ingesta.js`, 3 `tabla-costes` con `overflow-x: auto` y `viewport`).

### Bloque F · Cierre
- [x] T17 — Accesibilidad (RF-6.7-6.7g): axe o Lighthouse en Recomendadas, Perfil y Candidatura, con los dos
  temas, a 390 y 1280 px; se corrige lo que salga, como el contraste de los tonos de puesto o los 44 px. También
  se recorren las 11 pantallas sin desplazamiento horizontal. *(Hecha a 1280 px con auditoría propia, porque axe no
  cargó; 390 px, hecho el 30-dic en `repaso-390`, con las capturas de la CI.)*
  - Test: el informe, sin fallos de contraste, nombre ni tamaño de objetivo.
- [x] T17b — Revisión de usabilidad (apoyo a los criterios de aceptación y a T19): las 11 pantallas, en móvil y en
  escritorio, con los criterios estándar de usabilidad (claridad de lo que se puede hacer, pasos de más, mensajes
  de error y de estado, coherencia entre pantallas, recorrido completo de una candidatura en móvil). Lo que encaja
  en esta spec se corrige; lo que cambia funciones o flujos va, con el OK de Mar, a otra spec (así salió la
  enmienda de RF-5.3e, P19).
  - Test: cada hallazgo está corregido o tiene la decisión de Mar, y los tests siguen en verde.
- [x] T18 — Documentación (RF-6.9): la regla RF-6.9 en `AGENTS.md`; en las specs 002 (RF-2.15, RF-2.15b) y 003
  (P5), la nota «aspecto sustituido por 006»; `README` e `index.md` al día.
  - Test: `AGENTS.md` cita `tokens.css` y la spec 006; el índice lista la 006.
- [x] T19 — Prueba manual de Mar (criterios de aceptación): recorre las pantallas en local y firma.
  - Test: la firma de Mar.
