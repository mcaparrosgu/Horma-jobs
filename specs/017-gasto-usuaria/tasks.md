---
type: tasks
title: gasto por usuaria — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 017 (paso 8 del PRD), en dos ramas — topes y pantallas —, cada tarea con su test, sin agente nuevo, un sobre de 1 USD y un solo lote de pruebas de Mar en el servidor.
tags: [tareas, gasto, topes, planes, avisos]
status: active
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Cuándo:** carril A, tras el paso 7 (semanas 4 y 5). Cada rama en el worktree del carril, con su `.env`, su base y
  su puerto.
- **Cruces:** `web/queue/worker.py`, `web/services/presupuesto.py`, `web/services/candidaturas.py`, `web/alertas.py`,
  `/costes`, `static/ofertas.js`, `candidaturas.js` y `textos.js` (013, 015, 016, 011 y 018). La migración se numera al
  fusionar, tras la última de `main`.
- **Ramas:** dos, un PR cada una, construidas enteras sin parar, salvo en las 🛑.
- **Gasto:** sobre del paso, 1 USD (D-262), solo en T12. El resto, con el proveedor simulado.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Desde T03 el tope del día sale de la tabla `planes`:
  `PRESUPUESTO_DIARIO_USD` deja de usarse.
- **Pruebas manuales (D-262):** un solo lote, en T12, en el servidor. La primera rama cierra con la suite en verde y
  su PR.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (firmadas por Mar el 7-dic, por su resumen de una página; D-273 y
  D-274). P3, la candidatura sin margen, decidida con el informe F19 (D-277).

### `gasto-topes` (RF-17.1 a 17.13, 17.20 a 17.23, 17.26 a 17.28) 🔒 paso 4 (015) en `main`
- [ ] T02 — Migración `s17_gasto`: `planes` con `base` y sus valores de fábrica, `usuarias.plan`, `consumo`,
  `candidaturas.contada_en`, `en_espera` con `espera` y `espera_desde`, `tareas.sola`, y las funciones
  `gasto_mes_usuaria`, `gasto_sola_hoy` y `uso_por_usuaria`. `consumo`, en el registro de tablas con dueña.
  - **Test:** una usuaria nueva queda en `base`; `consumo` con RLS (otra usuaria no lo lee) y en el registro (el test
    RT-22 de la 015 lo encuentra; «Borrar mi cuenta» lo vacía); `gasto_mes_usuaria` suma del día 1 de Madrid en
    adelante, también el análisis de sus ofertas propias; `uso_por_usuaria` no devuelve identificadores.
- [ ] T03 — `presupuesto.margen()` y `ciclo()`, usados al encolar y al empezar la tarea; fuera `_restante_del_dia`,
  `restante_hoy` y `presupuesto_diario_usd`.
  - **Test (worker con tope bajo, RF-17.28):** con el tope del día, del mes y de puntuar sola a 0,05 USD, ninguna
    tarea pasa ninguno en más de una llamada; con dos `worker`, tampoco; cambiar un valor en `planes` vale en la tarea
    siguiente; la ingesta no gasta del margen de nadie; a las 00:00 de Madrid vuelve el día y el día 1, el mes.
- [ ] T04 — Contador de candidaturas (RF-17.9 y 17.10).
  - **Test:** cuenta una al quedar `lista` y otra al quedar `pendiente_de_ti`; ninguna con error, reintentos ni
    «Volver a preparar»; borrar una contada no devuelve nada; dos peticiones seguidas con una sola libre: la segunda
    no se prepara y no cuenta (queda en espera, T06).
- [ ] T05 — Puntuar sola (RF-17.11 a 17.13): `sola` en lo que se puntúa al abrir Ofertas.
  - **Test:** al abrir, se para al llegar a 0,10 USD y deja el resto sin puntuar, de más a menos parecida; con ese tope
    agotado, guardar «Qué buscas» y «Puntuar ahora» siguen puntuando del día; las descartadas nunca se puntúan; sin
    ofertas pendientes no se llama al modelo.
- [ ] T06 — Sin margen (RF-17.20 a 17.23, D-277): la candidatura «mañana» o «guardada», `preparar_en_espera` en
  `comprobar_aplazadas` y las rutas de preparar, preparar las guardadas y quitar; ofertas propias y perfil con la
  fecha; estilo, URL, «Puntuar ahora» y entrevista, sin encolar.
  - **Test:** sin margen del día, pedirla sin pulsar nada da 409 con fecha y no crea nada; con «Preparar mañana» queda
    `en_espera` «mañana», no llama al modelo y se prepara sola al volver el margen (al día siguiente o al subir el
    tope), por orden de llegada; una «mañana» que
    llega a su turno en otro mes pasa a «guardada»; sin cupo, «Guardar para enero» la deja «guardada» y el día 1 no se
    prepara sola; «Preparar las N» prepara hasta donde llega el margen; una con la oferta cerrada no se prepara y se
    cierra con el texto de RF-17.21b; «Quitar» la borra sin contar; otra usuaria no ve ni toca las suyas; ofertas
    propias y perfil quedan para mañana o el día 1 con su fecha; estilo, URL y entrevista sin margen no se encolan.
- [ ] T07 — Alerta `tope_usuarias` (RF-17.26). Cierre: suite en verde, `specs/index.md` al día y PR.
  - **Test:** con una usuaria en su tope del día sale una alerta al día, sin identificadores; sin ninguna, no sale; la
    de más de 5 USD al día sigue igual.

### `gasto-pantallas` (RF-17.14 a 17.19, 17.22, 17.24, 17.25, 17.27) 🔒 la rama anterior en `main`
- [ ] T08 — `GET /api/uso` y lo que ve la usuaria: contador y avisos en Candidaturas, «Preparar mañana» y «Guardar
  para enero» con sus textos (F19, apartado 2), la pregunta del día 1, el hueco de «Añadir 5 candidaturas» (oculto),
  línea de RF-17.13 en Ofertas, L2 y L3, y textos sin dinero.
  - **Test:** con 24 de 30, sale «Te quedan 6…»; con 30, «Has usado tus 30…» y «Guardar para enero»; con `paquete`
    nulo no sale «Añadir 5 candidaturas» ni su texto; con guardadas de diciembre, el 1 de enero sale «Guardaste 4
    ofertas en diciembre; 3 siguen abiertas…» con «Preparar las 3»; sin margen del
    día, el aviso sale al cargar Ofertas aunque no haya nada por puntuar (L2) y «Puntuar ahora» viene desactivado
    (L3); `/api/uso` no lleva importes; `test_textos_usuaria` falla con «presupuesto», «gasto» o «USD». Capturas a 1280
    y 390 px, claro y oscuro, en `tests/capturas.js`, con datos inventados en los cinco avisos, en espera,
    guardada y la pregunta del día 1.
- [ ] T09 — Admin › Costes: «Topes por usuaria» (editar, volver al de fábrica, aviso de RF-17.25) y «Uso por usuaria».
  - **Test:** solo una administradora cambia un valor y con CSRF; un valor negativo da 422; «Volver al de fábrica»
    deja el de la columna `fabrica`; el aviso sale con un coste medio sembrado que no cabe; la respuesta de `/api/costes`
    no lleva identificadores de usuarias ni de tareas. Capturas a 1280 y 390 px.
- [ ] T10 — `specs/system.md` (tablas nuevas y presupuesto por plan), README, RF-8.5 y RF-10.9d como sustituidos y
  landing revisada.
- [ ] T11 — Coste medio de una candidatura tras el paso 3 (de `llm_llamadas`, 0 USD), anotado en el PRD, paso 8, y
  comparado con los valores de fábrica. 🛑 Si no caben (RF-17.25), Mar decide los nuevos valores antes de T12.
- [ ] T12 — 🛑 Lote de pruebas de Mar en el servidor (≤ 1 USD; sección en `docs/plan-pruebas-manuales.md`), con los
  topes bajados en Admin y devueltos a fábrica al acabar; puerta del paso 8 y cierre: suite en verde, `specs/index.md`
  y PRD al día, y PR.
