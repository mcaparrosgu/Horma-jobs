---
type: tasks
title: gasto por usuaria — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 017 (paso 8 del PRD), en dos ramas — topes y pantallas —, cada tarea con su test, sin agente nuevo, un sobre de 1 USD y un solo lote de pruebas de Mar en el servidor. Ajustadas el 9-dic con F8 (gratuito, pase, paquete, códigos y candidatura de ejemplo).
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
- **Gasto:** sobre del paso, 1 USD (D-262): ~0,2 en T08b (candidatura de ejemplo) y el resto en T12. Lo demás, con el
  proveedor simulado.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Desde T03 el tope del día sale de la tabla `planes`:
  `PRESUPUESTO_DIARIO_USD` deja de usarse.
- **Pruebas manuales (D-262):** un solo lote, en T12, en el servidor. La primera rama cierra con la suite en verde y
  su PR.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (firmadas por Mar el 7-dic, por su resumen de una página; D-273 y
  D-274). P3, la candidatura sin margen, decidida con el informe F19 (D-277). *Ajustadas el 9-dic con F8 (D-286 a
  D-288): planes gratuito y pase, paquete, códigos y candidatura de ejemplo; supuestos aceptados por Mar el 9-dic, 10:25
  (D-296).*

### `gasto-topes` (RF-17.1 a 17.13, 17.20 a 17.24c, 17.26 a 17.28) 🔒 paso 4 (015) en `main`
- [x] T02 — Migración `s17_gasto`: `planes` con `gratuito` y `pase` y sus valores de fábrica, las cuatro claves de
  `ajustes_sistema`, `pases`, `paquetes`, `codigos_pase`, `consumo`, `usuarias.puntuadas_gratis_en`,
  `candidaturas.contada_en` y `contada_de`, `en_espera` con `espera` y `espera_desde`, `tareas.sola`, las funciones
  `gasto_periodo_usuaria`, `gasto_sola_hoy`, `saldo_paquete`, `canjear_codigo` y `uso_por_usuaria`, y un pase de 30
  días para cada cuenta que ya existe. `pases`, `paquetes` y `consumo`, en el registro de tablas con dueña.
  - **Test:** una usuaria nueva queda en el gratuito y una que ya existía, con un pase de 30 días; `pases`, `paquetes`
    y `consumo` con RLS (otra usuaria no los lee) y en el registro (el test RT-22 de la 015 los encuentra; «Borrar mi
    cuenta» los vacía); `gasto_periodo_usuaria` suma desde el inicio del periodo, también el análisis de sus ofertas
    propias; `saldo_paquete` resta lo gastado; `uso_por_usuaria` no devuelve identificadores.
- [x] T03 — `presupuesto.margen()` y `periodo()`, usados al encolar y al empezar la tarea; fuera `_restante_del_dia`,
  `restante_hoy` y `presupuesto_diario_usd`.
  - **Test (worker con tope bajo, RF-17.28):** en los dos planes, con el tope del día, del periodo y de puntuar sola a
    0,05 USD, ninguna tarea pasa ninguno en más de una llamada; con dos `worker`, tampoco; cambiar un valor en `planes`
    o en los ajustes vale en la tarea siguiente; la ingesta no gasta del margen de nadie; a las 00:00 de Madrid vuelve
    el día; al acabar el pase vuelve al gratuito y su periodo es el mes; un pase activado con otro en vigor empieza al
    acabar ese; cada candidatura de paquete que queda o gastada en el periodo sube el tope 0,24 USD; en el gratuito con
    saldo de paquete, el tope del día es 0,50.
- [x] T04 — Contador de candidaturas (RF-17.9 y 17.10), del pase y del paquete.
  - **Test:** cuenta una al quedar `lista` y otra al quedar `pendiente_de_ti`; ninguna con error, reintentos ni
    «Volver a preparar»; borrar una contada no devuelve nada; dos peticiones seguidas con una sola libre: la segunda
    no se prepara y no cuenta (queda en espera, T06); las del paquete se gastan después de las del pase y su saldo pasa
    al periodo siguiente; las del pase, no.
- [x] T05 — Puntuar sola (RF-17.11 a 17.13): `sola` en lo que se puntúa al abrir Ofertas con pase y en las 10 del
  gratuito; «Puntuar ahora» del gratuito, solo con saldo de paquete.
  - **Test:** con pase, al abrir, se para al llegar a 0,10 USD y deja el resto sin puntuar, de más a menos parecida;
    con ese tope agotado, guardar «Qué buscas» y «Puntuar ahora» siguen puntuando del día; en el gratuito, la primera
    vez puntúa sus 10 más parecidas y después nada, ni al guardar «Qué buscas»; «Puntuar ahora» sin saldo de paquete
    da 409 y con saldo puntúa; las descartadas nunca se puntúan; sin ofertas pendientes no se llama al modelo.
- [x] T06 — Sin margen (RF-17.20 a 17.23, D-277): la candidatura «mañana» o «guardada», `preparar_en_espera` en
  `comprobar_aplazadas` y las rutas de preparar, preparar las guardadas y quitar; ofertas propias y perfil con la
  fecha; estilo, URL, «Puntuar ahora» y entrevista, sin encolar.
  - **Test:** sin margen del día, pedirla sin pulsar nada da 409 con fecha y no crea nada; con «Preparar mañana» queda
    `en_espera` «mañana», no llama al modelo y se prepara sola al volver el margen (al día siguiente o al subir el
    tope), por orden de llegada; una «mañana» que llega a su turno en otro periodo pasa a «guardada»; sin cupo,
    «Guardar oferta» la deja «guardada» y no se prepara sola al empezar otro pase; «Preparar las N» prepara hasta donde
    llega el margen; una con la oferta cerrada no se prepara y se cierra con el texto de RF-17.21b; «Quitar» la borra
    sin contar; otra usuaria no ve ni toca las suyas; ofertas propias y perfil quedan para mañana, el fin del pase o el
    día 1 con su fecha; estilo, URL y entrevista sin margen no se encolan.
- [x] T06b — Pases y códigos (RF-17.1b, 17.24b y 17.24c): `activar_pase`, `canjear` y sus rutas, de la usuaria y de
  Admin.
  - **Test:** un código válido activa un pase de 30 días; con otro en vigor, empieza al acabar ese; uno inexistente,
    caducado, desactivado o sin usos no activa nada y da el mismo mensaje; la misma usuaria no canjea dos veces el
    mismo código; uno de 3 usos vale para tres usuarias y no para la cuarta; el canje tiene límite de ritmo; solo una
    administradora crea o desactiva códigos y con CSRF; la lista de Admin lleva usos y nunca identificadores de
    usuarias.
- [x] T07 — Alerta `tope_usuarias` (RF-17.26). Cierre: suite en verde, `specs/index.md` al día y PR.
  - **Test:** con una usuaria en su tope del día sale una alerta al día, sin identificadores; sin ninguna, no sale; la
    de más de 5 USD al día sigue igual.

> **Relevo (10-dic, `gasto-topes` construida: T02 a T07).** PR #138 en verde, **sin fusionar** hasta el 16-dic
> (toca el worker y el gasto). Antes de levantar el entorno del carril, `alembic downgrade 0062` y `upgrade` (la 0063 ha
> cambiado). La pantalla de «en espera», «guardada» y «Tengo un código» es de `gasto-pantallas` (T08), que sigue en una
> sesión nueva, en su rama creada desde `gasto-topes`; se fusiona después de ella.

### `gasto-pantallas` (RF-17.14 a 17.19, 17.22, 17.24, 17.24b, 17.25, 17.27) 🔒 fusionar, después de la rama anterior
- [x] T08 — `GET /api/uso` y lo que ve la usuaria: contador y avisos en Candidaturas, el texto del gratuito con «Ver un
  ejemplo» y «Tengo un código», el canje, «Preparar mañana», «Guardar oferta» y «Guardar para enero» con sus textos
  (F19, apartado 2; F8, apartados 4 y 8), la pregunta al volver a tener candidaturas, el hueco de los botones de compra
  (oculto), «Con un paquete o un pase…» en las ofertas sin puntuar del gratuito, línea de RF-17.13 en Ofertas, L2 y
  L3, y textos sin dinero.
  - **Test:** con 16 de 20, sale «Te quedan 4 candidaturas. Tu pase acaba el…»; con 20 y sin paquete, «Has usado las
    20…» y «Guardar oferta»; con saldo de paquete, «Y 3 de tu paquete…»; en el gratuito sin nada, «Preparamos tu CV y
    tu carta…» con «Ver un ejemplo» y «Tengo un código»; con `compra` nula no sale ningún botón de compra ni su precio;
    con guardadas y un pase nuevo, sale «Guardaste 4 ofertas; 3 siguen abiertas…» con «Preparar las 3»; con el pase
    acabado, «Tu pase acabó el…»; sin margen del día, el aviso sale al cargar Ofertas aunque no haya nada por puntuar
    (L2) y «Puntuar ahora» viene desactivado (L3); `/api/uso` no lleva importes; `test_textos_usuaria` falla con
    «presupuesto», «gasto» o «USD». Capturas a 1280 y 390 px, claro y oscuro, en `tests/capturas.js`, con datos
    inventados en los avisos de los dos planes, el paquete, el pase acabado, en espera, guardada, la pregunta al volver
    a tener candidaturas y el canje.
  *Capturas pendientes (1280 y 390 px, claro y oscuro): con el «adelante» de la coordinadora, junto con las de T08b
  y T09.*
- [x] T08b — Candidatura de ejemplo (RF-17.16c): `scripts/ejemplo_candidatura.py` la genera una vez con el flujo real
  sobre una persona y una oferta inventadas (~0,2 USD, dentro del sobre), se revisa a mano y se guarda en
  `static/ejemplo/candidatura.json`; `candidatura.js` la enseña con `?ejemplo`.
  - **Test:** `?ejemplo` se ve sin llamar al modelo y sin crear tareas ni filas; lleva el aviso de RF-17.16c; no tiene
    botones de editar, aprobar ni enviar; no contiene datos de una persona real. Capturas a 1280 y 390 px, claro y
    oscuro.
  *Gasto real: 0,2313 USD (10-dic), una pasada; revisada a mano (fuera un «no consta» falso: pedía «carné» de
  manipulador y el CV decía «certificado»). Gasto del paso: 0,23 de 1 USD. Con ella, el apartado «De dónde sale cada
  línea» en el ejemplo y en las reales (D-317). Capturas pendientes.*
- [x] T09 — Admin › Costes: «Topes por usuaria» (los dos planes y los ajustes del pase, el paquete y el gratuito;
  editar, volver al de fábrica, avisos de RF-17.25), «Códigos de pase» y «Uso por usuaria».
  - **Test:** solo una administradora cambia un valor y con CSRF; un valor negativo da 422; «Volver al de fábrica»
    deja el de la columna `fabrica`; los avisos salen con un coste medio sembrado que no cabe en el pase o en el
    paquete; la respuesta de `/api/costes` no lleva identificadores de usuarias ni de tareas. Capturas a 1280 y 390 px.
  *Capturas pendientes, y la línea de la alerta de T07 en `/costes` sin ver en el navegador.*
- [x] T10 — `specs/system.md` (tablas nuevas y presupuesto por plan), README, RF-8.5 y RF-10.9d como sustituidos y
  landing revisada.
  *Revisada la landing (`index.html`): no habla de límites; sin cambios.*
- [ ] T11 — Coste medio de una candidatura tras el paso 3 (de `llm_llamadas`, 0 USD), anotado en el PRD, paso 8, y
  comparado con los valores de fábrica. 🛑 Si no caben (RF-17.25), Mar decide los nuevos valores antes de T12.
  - **Medido (10-dic, dos candidaturas de Mar):** media **0,348 USD**. 20 candidaturas + puntuar sola = **9,96 USD**,
    por encima del tope del pase (8); 5 del paquete = **1,74 USD**, más de lo que sube (1,2). D-320: no se tocan, se ataca la 2.ª vuelta. Falta
    anotarlo en el PRD con su decisión.
- [ ] T12 — 🛑 Lote de pruebas de Mar en el servidor (≤ 0,8 USD; sección en `docs/plan-pruebas-manuales.md`), con
  un código de pase creado y canjeado, una cuenta de prueba en el gratuito y los topes bajados en Admin y devueltos a
  fábrica al acabar; puerta del paso 8 y cierre: suite en verde, `specs/index.md` y PRD al día, y PR.

> **Relevo (10-dic, 18:20; carril A).** Fusionados en `main`: #140, #141 (016, T18) y #142 (cierre de la 013). Sin fusionar
> hasta el 16-dic: #138 y #139. T11, medido (falta anotarlo en el PRD, paso 8). Siguiente, por este orden:
> 1. Puntuación al dictar (D-319; 016; rama desde `main`; eval ~0,05 USD).
> 2. Segunda vuelta del juez (D-320; candidaturas inventadas, ≤ 0,7 USD; el modelo de la carta no se toca).
> 3. Propuesta para la 015 (T23) con el coste del eval `perfil` (~0,40 USD). «Baja por enfermedad» se conserva por
>    RF-9.1d de la 009, no por una D-NNN. Idea, sin decidir: que el código saque las fechas de la línea quitada y las
>    guarde como periodo cubierto, sin el motivo.
> La base del carril está en la migración 0062: `alembic upgrade head` en esta rama.

> **Relevo (10-dic, 16:35, `gasto-pantallas`).** T08 a T10 construidas y comprobadas en el navegador (1280 y 390 px, claro
> y oscuro; incluida la alerta de T07 en `/costes`); PR contra `gasto-topes`, sin fusionar. Las capturas dichas antes como
> pendientes, hechas. Faltan T11 (con T24 de la 013, cuando haya candidaturas de Mar) y T12.
