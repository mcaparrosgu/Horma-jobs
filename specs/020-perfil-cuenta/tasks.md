---
type: tasks
title: Perfil por vistas, la entrevista y Cuenta — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 020 (paso 12 del PRD), en tres ramas — las once rápidas de F23 (ya); Perfil por vistas y la entrevista como vista; «Cuenta» y la cabecera —, cada tarea con su test, sin modelo nuevo, sin migración, sin gasto de evals y un solo lote de pruebas de Mar en el servidor (D-262, D-329, D-330, D-332).
tags: [tareas, frontend, perfil, entrevista, cuenta]
status: active
sources: [./plan.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Perfil por vistas, la entrevista y Cuenta — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Cuándo (D-330):** el bloque R, ya, en el carril A; M, E y C, en las semanas 3 y 4 del carril A (21-dic a 3-ene),
  antes del cobro (019). Unos 13 días en total (estimación de F23, sin medir).
- **Ramas:** tres, un PR cada una, construidas enteras sin parar salvo en las 🛑: `f23-rapidas` (R), `perfil-vistas`
  (M y E juntas: M hace el menú y E llena una vista) y `cuenta` (C).
- **Cruces:** `static/perfil.js`, `entrevista.js`, `configuracion.js`, `comun.js`, `estilo.css` y `textos.js`, que
  tocan también la 011 (parte 2) y la 017. Antes de cada rama, `main` al día.
- **Gasto:** 0 USD. Sin agente ni prompt nuevos: tests con el proveedor simulado.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Toda tarea de pantalla se da por hecha con las capturas de
  `node tests/capturas.js` a 1280 y 390 px, en claro y en oscuro, mirando alineación y simetría (`AGENTS.md`).
- **Pruebas manuales (D-262):** un solo lote, en T21.

### Spec
- [x] T00 — 🛑 Aclaraciones, spec, plan y tareas, firmadas por Mar el 11-dic (15:36), por su resumen de una página:
  «firmo» (D-262). Con ellas, el bloque I de la 014 y el N de la 015.

### R · `f23-rapidas` (RF-20.1 a RF-20.5) · ya
Las nueve que corrigen lo especificado, primero y sin esperar; la 2 y la 8 (cambian un RF), al final, con la
spec firmada.

**Hecho el 11-dic:** `tests/test_s20_t02_rapidas.py`; suite de s6, s10 a s17 y s20, 1571 en verde; capturas a 390 y
1280 px, en claro y en oscuro: 194 bien y 2 sin sacar (`candidaturas-parar` a 1280 px: el envío de prueba ya no estaba
pendiente).
- [x] T01 — Capturas que faltan (F23, apartado 4; ½ h): Perfil sin CV, las esperas con barra de avance y los
  errores, en `tests/capturas.js` y `tests/capturas_datos.py`.
  - **Test:** el script genera las nuevas a 1280 y 390 px, en claro y en oscuro; revisadas, lo que falle se anota
    aquí como tarea.
- [x] T02 — Rápida 6: textos (RF-20.4).
  - **Test:** los textos nuevos están y ninguno de los viejos queda en `static/` ni en `tools/evaluar_condiciones.py`;
    el sueldo no comparable dice lo escrito en la oferta y «: no podemos compararlo con tu sueldo mínimo».
- [x] T03 — Rápidas 1, 3, 4, 5, 9, 10 y 11 (RF-20.5).
  - **Test:** el botón de tema dice «Tema claro» con el oscuro puesto y «Tema oscuro» con el claro, con
    `aria-pressed`; «Parar todo» lleva la clase de secundario en los dos sitios; `scroll-padding-top` en `html`;
    capturas: «Tu entrevista» tras «Por resolver» en el móvil, chevrones alineados, botones del móvil sin partir y
    primario primero en la oferta desplegada.
- [x] T04 — Rápida 7: lista vacía de Ofertas con salida (RF-20.5, 7).
  - **Test:** con la vista de «Mostrar» vacía y 4 ofertas con candidatura, sale «No hay ofertas nuevas. Tienes 4 con
    candidatura» y «Verlas» cambia «Mostrar» a esas.
- [x] T05 — 🛑 Tras la firma (T00). Rápida 2: pregunta de la entrevista en el texto del cuerpo (RF-20.1) y el mono solo en etiquetas cortas
  (RF-20.2), con «Incluir preguntas difíciles» en el texto del cuerpo.
  - **Test:** la pregunta en curso es un encabezado con la clase de la pregunta (21 px, peso 600, sin
    `text-transform`) en `estilo.css`; ninguna casilla lleva la clase de etiqueta mono; capturas de la entrevista en
    curso.
- [x] T06 — 🛑 Tras la firma (T00). Rápida 8: «Reutilizar respuestas», de una sola elección (RF-20.3), en Configuración y en la ventana de
  activación.
  - **Test:** tres radios en un `fieldset` con `legend`, «Nunca reutilizar» marcada de fábrica; guardar cada opción
    da `[]`, `["misma"]` y `["misma", "parecida"]`; lo guardado como `["parecida"]` marca la tercera; sin migración;
    `responder_formulario` y `guardadas_visibles` siguen igual (sus tests, en verde).
- [x] T07 — Cierre del bloque: suite en verde, capturas revisadas y PR.

### M y E · `perfil-vistas` (RF-20.6 a RF-20.22) · semanas 3 y 4
- [x] T08 — Direcciones de las vistas (RF-20.7, RF-20.15): `/perfil/<vista>` sirve Perfil; una desconocida, a
  `/perfil`.
  - **Test:** las cinco con sesión dan la página; sin sesión, a `/`; `/perfil/otra`, a `/perfil`; sin perfil, las
    cinco llevan a `/perfil`.
  **Hecho (20-dic):** `test_s20_t08_vistas_direcciones.py`.
- [x] T09 — Menú de apartados y vista al entrar (RF-20.6, RF-20.8 a RF-20.10, RF-20.16), con el componente de la guía.
  - **Test:** a 1280 px, menú a la izquierda con `aria-current="page"` en la activa; a 390 px, «Por hacer» y la lista
    de cuatro con «← Perfil» en cada vista; con tareas se abre «Por hacer» y sin ellas «Tu perfil»; contadores a 0,
    ocultos; el botón de atrás vuelve a la vista anterior.
  **Hecho (20-dic):** `test_s20_t09_menu_de_vistas.py`; componente «Menú de apartados» en la guía (spec 006). Las rápidas 1 y 9 se quitan: su test de orden pasa a comprobar solo el chevrón.
- [x] T10 — «Por hacer» (RF-20.11).
  - **Test:** una fila por pregunta pendiente, aviso agrupado y entrevista, con un solo botón; «Corregir» lleva a la
    vista y al dato con el foco; sin tareas, «Tu perfil está al día».
  **Hecho (20-dic):** `test_s20_t10_por_hacer.py`. «Dar por visto» de una pregunta pasa a botón de texto, para que cada fila lleve un solo botón (supuesto, D-262).
- [x] T11 — «Tu perfil», con cada aviso junto a su dato (RF-20.12).
  - **Test:** «Sin cifras» sale bajo su experiencia con su acción, «Dar por visto» e «Ideas para medirlo»; dar por
    visto lo quita también de «Por hacer».
  **Hecho (20-dic):** `test_s20_t11_tu_perfil.py`. «CV largo» y «CV sin contacto», que no son de un dato del perfil, salen en «Tu CV y documentos».
- [x] T12 — «Tu CV y documentos» (RF-20.13).
  - **Test:** el orden de RF-20.13; «Cambiar diseño» plegado; por documento, «Ver» y «Más» con sus acciones
    («Descargar» y «Borrar el original», solo si hay original; D-336);
    el aviso de CV largo, solo aquí (RF-10.5d).
  **Hecho (20-dic):** `test_s20_t12_cv_y_documentos.py`.
- [x] T13 — «Cómo escribes», en su vista (RF-20.14).
  **Hecho (20-dic):** `test_s20_t13_como_escribes.py`.
- [x] T14 — La entrevista como vista (RF-20.17, RF-20.18, RF-20.20 a RF-20.22).
  - **Test:** en curso, el orden de RF-20.18, un primario y un secundario; «Contar algo más» y la lista, tras la
    última pregunta y en hecha; «Tus respuestas» plegado; el aviso del dispositivo sale al pulsar «Dictar»; al
    cambiar de pregunta, el foco va a la nueva.
  **Hecho (20-dic):** `test_s20_t14_entrevista_vista.py`.
- [x] T15 — «Terminar por hoy» (RF-20.19, D-332).
  - **Test:** con respuestas posteriores a `estilo.analizada_en` y la guía sin editar, encola el análisis una vez;
    sin respuestas nuevas, no; con la guía editada, ofrece «Actualizar con mi entrevista»; lo del cuadro se guarda;
    la entrevista sigue en curso y al volver abre la primera sin responder; al responder la última, pasa a hecha.
  **Hecho (20-dic):** `test_s20_t15_terminar_por_hoy.py` (con base) y `POST /api/entrevista/pausar`; sustituye a `/terminar`, que se borra (ya no lo llama nadie).
- [x] T16 — Cierre del bloque: capturas de RF-20.28 para Perfil y la entrevista, auditoría de accesibilidad de la
  006, suite en verde y PR.
  **Hecho (20-dic):** 1280 y 390 px, en claro y en oscuro: las cinco vistas, la entrevista en sus estados y Perfil sin CV, sin desbordes; revisadas. La auditoría axe de la 006 **no se ha pasado** (el repo no tiene herramienta; la 006 usó una propia): sin comprobar el contraste con herramienta, solo con los tokens de siempre.
### C · `cuenta` (RF-20.23 a RF-20.27) · semanas 3 y 4
- [x] T17 — Pestaña «Cuenta», `/cuenta` y redirección (RF-20.23, RF-20.24).
  - **Test:** cuatro pestañas y «Admin» para administradoras; `/configuracion` redirige a `/cuenta`; ningún texto
    visible dice «Configuración» en `static/`.
  **Hecho (20-dic):** `test_s20_t17_cuenta_pestana.py`. La página sigue en `configuracion.html` y `configuracion.js` (solo cambia lo visible y la dirección); `/configuracion` redirige con 308, como las de RF-10.1e.
- [x] T18 — «Esta sesión» en Cuenta y cabecera de la usuaria sin persona, tema ni «Salir» (RF-20.25, RF-20.26).
  - **Test:** «Salir» cierra la sesión desde Cuenta; el tema se cambia y se recuerda desde Cuenta; la cabecera de
    admin sigue con tema y «Salir».
  **Hecho (20-dic):** `test_s20_t18_esta_sesion.py`. Se borran `pintarPersona`, `.persona` y `.avatar`; el nombre ya no sale en ninguna cabecera de la usuaria.
- [x] T19 — Cabecera del móvil en dos filas (RF-20.27), con `scroll-padding-top` a su alto.
  - **Test:** capturas a 390 px (unos 100 px de cabecera); a 390 × 450 px, la cabecera no va fija.
  **Hecho (20-dic):** `test_s20_t19_cabecera_movil.py`; la cabecera del móvil mide unos 102 px y `scroll-padding-top`, 112 px; a 450 px de alto no se fija.
- [x] T20 — Cierre del bloque: capturas de RF-20.28 para Cuenta y todas las cabeceras, suite en verde y PR.
  **Hecho (20-dic):** capturas de Cuenta, de la cabecera (390 y 1280 px, claro y oscuro; también a 450 px de alto) y de Perfil y la entrevista con la cabecera nueva, revisadas, sin desbordes. Auditoría de accesibilidad propia (`tests/auditoria.js`, con `AUDITORIA=1 node tests/capturas.js`): contraste, nombre de los controles, 44 px y foco con teclado, en las cinco vistas de Perfil, la entrevista en sus estados y Cuenta, a 1280 y 390 px, en claro y en oscuro, 40 pantallas, sin fallos. Cierra la que faltó en T16 (la 006 la hizo a 1280 px y sin guardar el script). La suite entera, en la CI.

### Puerta del paso 12
- [ ] T21 — 🛑 Lote de pruebas de Mar (D-262), en el servidor, con los pasos de la spec («Puerta del paso 12», 3).
  - Se cierra con la puerta de la 021 (T14, D-405).
