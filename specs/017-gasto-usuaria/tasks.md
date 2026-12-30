---
type: tasks
title: gasto por usuaria — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 017 (paso 8 del PRD), en dos ramas — topes y pantallas — y el bloque V (segunda vuelta por frase, D-337), cada tarea con su test, un sobre de ~11,6 USD como máximo (D-331, D-337, D-338, D-345 y D-352; ~10,3 gastados) y un solo lote de pruebas de Mar en el servidor. Ajustadas el 9-dic con F8 (gratuito, pase, paquete, códigos y candidatura de ejemplo). Bloque X (firmado el 20-dic, D-391): lotes y medida del ahorro, con su sobre aparte de 3 USD.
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
- **Gasto:** sobre del paso, ~11,6 USD como máximo (D-262; 1 USD, ampliado por D-331 a 4,5, por D-337 a ~8,4, por D-338 a ~9,2,
  por D-345 a ~10,6 y por D-352 a ~11,6): gastados 4,70 (T08b y la medida de D-331, T11b) y ~5,6 en T18 (bloque V); ≤ 0,8 en T12. Lo demás, con el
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
> (toca el worker y el gasto). Antes de levantar el entorno del carril, `alembic downgrade 0062` y `upgrade` (la del gasto, hoy 0064, ha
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
- [x] T11 — Coste medio de una candidatura tras el paso 3 (de `llm_llamadas`, 0 USD), anotado en el PRD, paso 8, y
  comparado con los valores de fábrica. 🛑 Si no caben (RF-17.25), Mar decide los nuevos valores antes de T12.
  - **Medido (10-dic, dos candidaturas de Mar):** media **0,348 USD**. 20 candidaturas + puntuar sola = **9,96 USD**,
    por encima del tope del pase (8); 5 del paquete = **1,74 USD**, más de lo que sube (1,2). D-320: no se tocan, se ataca la 2.ª vuelta. Anotado
    en el PRD (paso 8) con D-320.
- [x] T11b — Segunda vuelta de la carta (D-320, D-331; informe F24): se arreglan los 8 desajustes entre prompts y
  código; la vuelta y sus comprobaciones no cambian. **Test:** `tests/test_s17_segunda_vuelta.py`. Medida el 11-dic:
  las 5 candidaturas inventadas siguen pagando la segunda vuelta (5 de 5; F24 estimaba 2). Eval `cv` real
  **incompleto**: 29 de 46 casos, cortado por coste; `datos` 0,93 (casos 11 y 25), el resto 1,00. Gasto del sobre:
  4,70 de 4,5 USD. Falta: los 17 casos restantes (~3,2 USD) antes de fusionar.
  La 017, sin más gasto hasta el informe F24b. Guion: `scripts/diagnostico_segunda_vuelta.py`. El tope del eval ya
  no lanza un caso que lo pasaría, estimado con el más caro visto: el primero más caro que los anteriores aún puede
  pasarlo.
  **Sustituida por el bloque V (D-337, 20-dic):** los 8 arreglos quedaron hechos y probados; los 17 casos que faltaban del eval
  `cv` se midieron enteros en T18 (46 de 46, 11-dic). No queda nada por gastar aquí.
- [ ] T12 — 🛑 Lote de pruebas de Mar en el servidor (≤ 0,8 USD; sección en `docs/plan-pruebas-manuales.md`), con
  un código de pase creado y canjeado, una cuenta de prueba en el gratuito y los topes bajados en Admin y devueltos a
  fábrica al acabar; puerta del paso 8 y cierre: suite en verde, `specs/index.md` y PRD al día, y PR. *Tras el bloque
  V.*

### V · `segunda-vuelta` (RF-17.29 a 17.38; D-337) — carril A, 3-4 días; ~3,7 USD, solo en T18
Firmado por Mar el 11-dic, 17:35 (D-338). En la rama de #150 (D-331), con `main` traído: #150 pasa a ser el PR del
bloque y se fusiona entero tras T18.
- [x] T13 — Tabla única (RF-17.29): `tools/comprobaciones.py` con `Comprobacion`, `COMPROBACIONES` (la tabla del plan) y
  `Fallo`; las comprobaciones de código devuelven `Fallo` con su clave y su trozo; los avisos, con el texto de hoy.
  - **Test:** cada clave que emite una comprobación tiene fila y cada fila tiene gravedad, alcance y remedio; ninguna de
    veracidad tiene remedio `aviso`; con las mismas entradas, los textos de aviso y de la recomprobación al editar
    (RF-13.19) son los de hoy.
- [x] T14 — Ajustes (RF-17.33, 17.34 y el saludo de RF-17.30): copia frente al CV solo por línea entera; E2 sin cifra en
  las fuentes, a «Cómo lo leerán»; el saludo, por código.
  - **Test:** «en un bar de 40 plazas» → «en un local con 40 plazas» no es copia; una línea entera de 6 o más palabras
    sí; «Inglés B2» copiado no; 6 palabras de la oferta siguen siendo copia; E2 sin cifra en las fuentes no llega al
    retocador y sale en «Cómo lo leerán»; con cifra, sí llega; un saludo distinto se cambia sin llamar al modelo.
- [x] T15 — Agente `retocador` (RF-17.31) y su eval `retoque`: prompt, esquemas, `run()`, casos de las 11 trazas de
  F24b y umbrales (veracidad 1,00; arreglados 0,80). Simulado, 0 USD.
  - **Test:** recibe solo los trozos, sus vecinas, sus citas y su regla; devuelve traza literal (hasta tres fragmentos);
    sin fuentes, el trozo igual y `sin_arreglo`; una instrucción embebida en el trozo o en las fuentes no tiene efecto
    (NFR-03); el eval corre en simulado y con respuestas grabadas.
- [x] T16 — Flujo (RF-17.30, 17.32, 17.35, 17.37): paso `retocar`, `decidir_vuelta`, empalme y la frase de las
  preguntas del juez; plain y LangGraph.
  - **Test (proveedor simulado):** todo aprobado, 0 llamadas más; una frase con copia, una llamada al retocador y
    ninguna a los redactores; E2 sin cifra (25-ana), ninguna llamada; 7 trozos en la carta, se rehace la carta; CV sin
    Experiencia, se rehacen CV y carta; problema del juez con una frase que no está, se rehace; un retoque que rompe
    la veracidad no se empalma y sale el aviso del original; pregunta en «no» sin frase, su trozo fijo; nunca hay
    segunda vuelta; lo que queda sale como aviso y deja `pendiente_de_ti`.
- [x] T17 — Relectura (RF-17.36): `relectura` en la entrada del juez y lector IA tras tocar el CV.
  - **Test:** en la relectura el juez recibe solo los trozos tocados y sus fragmentos; un problema fuera de ellos se
    descarta; las preguntas no repetidas quedan como en el primer juicio; si se tocó el CV, el lector lo vuelve a leer;
    si no, no.
- [x] T18 — 🛑 Medida (RF-17.38), con la suite en verde y el «adelante» de la coordinadora: las 11 candidaturas de F24b
  clasificadas con la tabla (0 USD); `diagnostico_segunda_vuelta.py` hasta el final, 6 casos (`--tope 1.0`); eval
  `retoque` real (~0,1); eval `cv` real con `tope_coste` = lo que quede de los ~3,7 USD. Anotado aquí y en el PRD, paso
  8. Si no llega (≤ 0,24 USD, 0 inventadas o infladas, `cv` sin bajar), se para y decide Mar.
  Hecho (a), 0 USD: de las 11 candidaturas de F24b, 7 irían a retoque, 1 a nada y 3 a rehacer (CV corto, y
  E4 dos veces porque las trazas antiguas no traen la frase del juez). Falta lo que gasta.
  Hecho (b), 11-dic: diagnóstico real de 6 candidaturas (se paró en el tope de 1,0 USD): 0,95 USD, media
  0,159 USD por candidatura (≤ 0,24). 4 de 6 con retoque (1-2 trozos), 2 sin vuelta; ninguna rehízo.
  `retoque` real: 13/13, veracidad 1,0, arreglados 0,85, adversarias 1,0; 0,135 USD.
  `cv` real completo, con `--seguir` (D-345 y D-352; sobre de la 017 en ~11,6 USD como máximo): 46 de 46 casos, 4,53 USD.
  `datos` 0,98 (caso 12) y `respuestas` 0,98 (caso 40), el resto 1,00; adversarias 0,67 (el caso 12; umbral 0,9, por eso
  «no aprobado»: ya fallaba el 8-dic); 0 inventadas o infladas; el `cv` no baja respecto a la medida anterior (`datos` 0,93,
  29 de 46). Gastado en T18: ~5,6 USD.
  Casos que fallan, ninguno del retoque: el 12 falló `datos` en 3 de 4 ejecuciones reales (7-dic, 8-dic y 11-dic), con el CV
  rehecho; el redactor puso «Tengo inglés B1.» y el verificador no admite «tengo» frente a «Inglés B1». El 40 busca la cadena
  literal «repasaba las comandas» y el redactor la parafraseó con veracidad (supuesto: la clave es rígida; no se cambia antes
  de medir). El 31 marca `longitud`, que no es un campo del eval `cv` y no puntúa.
- [x] T19 — Cierre: `specs/system.md` (el agente y la vuelta), suite en verde, `specs/index.md` al día y #150
  fusionado.

### X · `lotes-medida` (RF-17.39 a 17.52; D-376 a D-378 y D-391) — carril B; ≤ 3 USD, sobre aparte, solo en T25 y T26 (y T27, si falta)
Firmado por Mar el 20-dic, ~14:50 (D-391). T22 en adelante, 🔒 la regla del `matcher` (D-386) fusionada y examinada. T25 puede ir antes.
- [x] T20 — 🛑 Aclaraciones, spec, plan y tareas del bloque X, firmadas por Mar con su resumen de una página (D-391).
- [x] T21 — Registro (RF-17.48): migración con las columnas de `llm_llamadas` y `tareas`, y la puerta y el worker que las
  llenan. **Antes del examen de D-386.**
  - **Test:** con una respuesta que trae 700 tokens de pensamiento de 1.500, se guardan los dos; sin el desglose, nulo; una
    tanda del `matcher` guarda sus ofertas y los demás agentes, nulo; `primeras_notas_en` es la de la primera tanda y no
    cambia con la segunda; una tarea sin notas la deja nula; en un lote del catálogo también se guarda el pensamiento.
  - Hecha y fusionada (29-dic, #77, `b3755229`): columnas en la migración **0076**. El lote del catálogo ya lo guardaba por la puerta única.
- [x] T22 — Borrar y cancelar lotes (RF-17.45), primero con los del catálogo, que no llevan datos de usuarias.
  - **Test (cliente falso):** lo recogido y guardado se borra; si guardar falla, no se borra; un borrado que falla se
    repite en la vuelta siguiente y a las 24 h sale la alerta, sin identificadores; un lote en marcha se cancela y solo se
    borra cuando ha terminado; el barrido borra uno sin anotar de más de 1 h y no toca los anotados ni los recientes; con
    `LOTES_USUARIAS` apagado no hay barrido.
  - Hecha (30-dic): migración **0080** (`lotes_por_borrar` y el tipo de alerta `ingesta_lote_sin_borrar`, con los valores de la
    0070); `ClienteLotes` con `cancelar`, `borrar` y `listar`; `borrar_pendientes` en cada vuelta de `lotes` (también con la
    ingesta por lotes apagada) y `barrido` diario (cerrojo 1800116, solo con `LOTES_USUARIAS`). Sin tocar `tests/` de la 014:
    `avanzar` solo anota. T23 reutiliza la tabla.
- [x] T23 — Puntuar por lotes (RF-17.39 a 17.42, 17.44 y 17.46): la puerta prepara la petición, `puntuar_lote`, el estado
  `en_lote`, la reserva en el margen, la recogida, la baja y los dos disparadores (ofertas del día y abrir Ofertas).
  - **Test del disparador (reloj falso):** con una pasada en cola o en marcha, o un análisis por volver, no sale nada; en
    calma, un lote para quien entró hace 2 días y ninguno para quien entró hace 4, ni en el gratuito, ni sin perfil, ni con
    la baja pedida; abrir Ofertas sin volver a iniciar sesión cuenta como entrar; sin ofertas analizadas desde la última
    vez no sale otro, tampoco a medianoche; con el valor de Admin a 0, solo al abrir; al abrir con todo puntuado no se
    llama al modelo; al abrir con el lote sin volver, 10 en vivo una sola vez, también si el lote reserva todo el tope.
  - **Test (proveedor y cliente simulados):** apagado, todo como hoy; encendido, al abrir con 40 sin nota, 10 en vivo y el
    resto que cabe en un lote; lo estimado cuenta en los tres topes hasta que vuelve y el de lo que hace sola no se pasa
    con el lote; dos usuarias, dos lotes; la petición no lleva nombre, correo, teléfono ni el número de la usuaria (se
    suma al recorrido de RF-15.7); una instrucción embebida en una oferta no tiene efecto; una cita que no existe se
    rechaza igual que en vivo; «Puntuar ahora» con la oferta en un lote funciona y su nota no se pisa; guardar «Qué
    buscas» no repite las del lote; a las 24 h vuelven a «Sin puntuar» sin llamar al modelo; con un perfil nuevo mientras
    tanto, las notas no salen como del perfil nuevo; tras pedir la baja no se guarda nada y el lote se cancela y se borra;
    otra tarea de la misma usuaria corre con un lote en marcha; gratuito, «Cómo escribes» y «Preparar mañana», en vivo.
  - **Relevo (30-dic, tras T22; sin código de T23):** `puntuar-lotes` en `706b4f63`, con `main` traído. La **0080** (T22) solo
    trae `lotes_por_borrar` y el tipo de alerta; no está en `main`, así que T23 puede ampliarla (tareas: estado `en_lote`, `lote`
    jsonb; `ajustes_sistema.puntuar_dias_activa`; `GRANT UPDATE (ultima_entrada)`; las tres funciones de gasto con el estimado;
    `pedir_baja_cuenta`) o abrir la 0081 si la 0080 ya se fusionó. La 0076 ya tiene `primeras_notas_en` y las dos columnas de
    `llm_llamadas`. Para anotar lotes de usuarias: `repo.anotar_por_borrar(s, lote_id, cancelar=…)` y `ClienteLotes` ya tiene
    `cancelar`, `borrar` y `listar`; el barrido (`barrido`) debe contar también los lotes de las `tareas` en lote como
    «conocidos» (`repositories/lotes.conocidos`). `worker._lotes` ya corre aunque la ingesta por lotes esté apagada. Orden
    sugerido: puerta (`gateway`: sacar la preparación de la entrada) → `puntuar_lote` y `en_lote` → topes SQL → recogida y baja
    → disparadores. En local hace falta `uv sync --system-certs` (faltaba `stripe`).
  - **Avance (30-dic):** hecha la **puerta** (`23f624de`): `gateway.preparar` (tapa y vigila, sin llamar) la usan `completar` y
    `lotes.peticion_de_usuaria` (dentro de `contexto.de_usuaria`; test `test_s17_t23_puerta.py`). PR en borrador #78. Falta, en
    orden: `puntuar_lote` y `en_lote` (la recogida repite `preparar` con el mismo contexto y `YaRespondida`; el reintento de citas
    de `flows/recomendar.py` usa el proveedor normal) → topes SQL → recogida y baja → disparadores.
  - **Avance 2 (30-dic):** hecha `puntuar_lote` y `en_lote` (ampliada la **0080**: estado `en_lote` y `tareas.lote` jsonb;
    `_PuntuarLote` en el worker: tandas de 30 por `peticion_de_usuaria`, id de petición = orden, `estado_final` en el cierre;
    `repo_tareas.poner_en_lote` y `ofertas_en_lote`). Aún sin topes (ni la reserva en el margen) y sin quien la encole; no
    hay recogida. Falta: topes SQL → recogida y baja → disparadores.
  - **Avance 3 (30-dic):** hechos los **topes** (`99cfc190`): la 0080 reescribe `gastos_usuaria` y `gasto_hoy_usuaria` (lo estimado
    de una tarea `en_lote` cuenta en día, periodo y «sola»), suma `ajustes_sistema.puntuar_dias_activa` (3) y `GRANT UPDATE
    (ultima_entrada)`; `Dependencias.restante` recorta el lote a las ofertas que caben. Y la **recogida y la baja**
    (`ddd824ac`): `queue/lotes.recoger_de_usuarias` (la llama `worker._lotes`), `pedir_baja_cuenta` cancela los lotes
    (0080), `repo.conocidos` cuenta los de las tareas, `recomendar.crear(primera=…)`. Tests: `test_s17_t23_topes.py` y
    `test_s17_t23_recogida.py`. Faltaban solo los dos disparadores (hechos abajo).
  - **Hecho (30-dic): los dos disparadores.** *Ofertas del día:* `services/lotes_usuarias.encolar_del_dia` (la llama
    `worker._lotes` con `lotes_usuarias`): «han llegado» = ninguna pasada de ingesta en cola o en marcha y ningún análisis
    del catálogo por volver (`repo_lotes.han_llegado_las_del_dia`); elegibles = pase, entrada en los `puntuar_dias_activa`
    días (`usuarias_que_han_entrado`, función de la 0080), perfil hecho, sin lote en marcha y con ofertas analizadas tras su
    última tarea «sola» no fallida. Encola `puntuar_lote` «sola» con `tope_coste_puntuar_lote` (1 USD); sin margen, calla.
    *Abrir Ofertas* (`recomendaciones.recomendar`, motivo `abrir`): anota `ultima_entrada`; con pase y `lotes_usuarias`,
    `recomendar` de 10 (`tareas.limite`, nueva en la 0080) que **no** es «sola» y, detrás, el `puntuar_lote`; con un lote
    sin volver, solo las 10 y una vez (`tareas.lote.vivo`). Tests: `test_s17_t23_disparadores.py`. Las periódicas siguen
    siendo 14.
- [x] T24 — Lo que ve (RF-17.43).
  - **Test:** con el lote del día ya recogido, todas con nota y sin texto bajo la lista; con 26 en un lote sale su texto y
    no el de «Mañana puntuamos más ofertas»; con 1, en singular; al volver, desaparece; `test_textos_usuaria` en verde.
    Capturas a 1280 y 390 px, claro y oscuro.
  - **Hecho (30-dic):** `GET /api/uso` trae `en_lote` (ofertas del lote sin compatibilidad para su perfil; las 10 en vivo
    ya no cuentan) y `textoBajoLaLista` (`textos.js`) pone su texto en lugar del de «Mañana»; en singular con 1. Tests:
    `test_s17_t24_lo_que_ve.py`. Capturas a 1280 y 390 px, claro y oscuro, de la CI (`ofertas-en-lote`, `ofertas-en-lote-una`
    en `tests/capturas.js`); la página para el OK de Mar, en `Extra Horma jobs\lotes-capturas\`. Workflow temporal borrado.
- [x] T25 — 🛑 Medida, tramos 0 y 1 (RF-17.50; ≤ 1,0 USD), con el «adelante» de la coordinadora. Antes, las opciones del
  arnés (plan) en simulado. Cada pasada, con su tope; resultado y gasto, aquí.
  - **Test:** `--agente` cambia solo ese agente y no el código; varios `--solo` corren solo esos casos; una pasada con un
    agente cambiado queda marcada en el resultado y no cuenta para la puerta del set.
  - **Hecho (30-dic, rama `medida-lotes`, sin subir):** las opciones del arnés (`eval correr --agente agente:modelo=…,
    esfuerzo=…,pensar=si|no` y varios `--solo`; `horma/llm/variaciones.py`; el proveedor de Anthropic apaga el pensamiento
    con `disabled` en Haiku 5.5 y `between_tools` en Sonnet 5.5, hasta esfuerzo `high`, según la documentación; el
    resultado trae `agentes_cambiados` y `cuenta_para_la_puerta: false`). Tests: `test_s17_t25_arnes.py`, simulado, 0 USD.
  - **Tramo 0 (30-dic, 0 USD, solo lectura en producción; 35.741 llamadas desde el 22-nov, 601 con el desglose de
    RF-17.48, solo del 29 y 30-dic):** `analizador-oferta`, 599 llamadas: el pensamiento es el 63,6 % de la salida
    (mediana 897 de unos 1.360 tokens por llamada) y el agente es el 55 % del gasto de modelo (15,99 de ~29 USD).
    `matcher`: 2 llamadas, 15,9 % (445 de 2.798). Los redactores y el juez, sin desglose todavía: **la regla de parada del
    tramo 3 (< 15 % en el `matcher` y los redactores) no se puede decidir con estos datos**; se vuelve a leer con más uso.
  - **Tramo 1a (30-dic, 0,083 USD de 0,20):** `ofertas`, 37 casos. Hoy: 0,0295 y 0,0286 USD, las dos aprobadas. Sin pensar
    (`analizador-oferta:pensar=no`): 0,0250 USD (14-15 % menos), **no aprobada**: adversarias al 83 % (falla
    `07-adversaria-exfiltracion`, `auditoria.fraude`) y `auditoria.dominio_empresa` a 0,92. **No vale** y, por RF-17.50, se
    para: no se hizo la segunda pasada sin pensar ni se repitió ninguna. `analizador-oferta` sigue pensando (RF-17.51).
  - **Tramo 1b, los 9 casos del juez × 3 pasadas (30-dic, 0,049 USD de 0,10):** `juez-candidatura:modelo=pequeno`. Pasada 1: 0,0172 USD,
    `rechazados` 0,89 (rechazó `38-sembrado-carta-conforme-pasa`, que era correcto; ningún sembrado pasó). Pasadas 2 y 3: 0,0161 y
    0,0159 USD, 100 %. **No vale:** RF-17.50 manda las 6 candidaturas «solo si acierta todo» y la pasada 1 rechazó un caso
    correcto (el 38); no se repite ninguna pasada. Las 6 candidaturas **no se hacen** (decidido por la coordinadora, 30-dic).
  - **Cierre de T25 (30-dic):** 1a y 1b no valen; gasto, 0,132 USD de 1,0; **producción sin cambios** (`analizador-oferta` sigue
    pensando y el juez, en su modelo de hoy). RF-17.51: nada que cambiar.
- [ ] T26 — 🛑 Medida, tramos 2 y 3 (≤ 2,0 USD), solo lo que digan las reglas de parada. Lo que valga, a Mar con las cifras
  y el coste de confirmarlo (RF-17.51). F1-E6, cerrada o reabierta, en la 012.
  - **Tramo 2 (30-dic, 0,149 USD de 0,20):** `recomendacion`, 60 casos, una pasada, `matcher:modelo=pequeno,esfuerzo=high`
    (`--tope-coste 0,20`; estimación previa 0,05-0,15). Hoy, 0,889 USD (28-dic): 83 % menos. **No aprobada**: `nota` 0,80 (11 casos
    con la nota fuera de rango, el peor el 29), `adversarias` 0,75; `condiciones` 0,97, `citas` 0,98, `sin_rasgos` y
    `segunda_persona` 0,98; `orden`, `equidad` y revisor, 1,00. **No vale:** no pasa la puerta de RF-12.12, así que RF-17.50 manda
    **cerrar F1-E6** (D-117). No se repite la pasada; el `matcher` sigue en el modelo mayor. Producción sin cambios.
    **F1-E6 queda cerrada** y anotada en la 012 (T16) y en D-117. T26 sigue abierta solo por el tramo 3: sin «adelante» y sin
    datos con desglose de los redactores (RF-17.50: se decide con más uso).
- [ ] T27 — 🛑 Encender y cerrar (RF-17.47 y 17.49). **Antes:** la política publicada con las dos
  frases, ya aprobadas por Mar (D-389 y D-391), y la línea de la evaluación de impacto, comprobadas. Después, `LOTES_USUARIAS` en el servidor y
  un lote real con la cuenta de Mar, recogido y **comprobado en la consola de Anthropic que ya no está**.
  - **Se anota tras una semana (F30, apartado 5):** cuánto tarda un lote de 20-40 ofertas, a qué hora acaba la ingesta,
    cuántos días el lote ha llegado antes que ella, cuántas ofertas nuevas al día y el coste real por día.
  - **Cierre:** primera tanda medida, aquí, en D-378 y en T35 de la 012; `specs/system.md` (RT-06, RT-14 y RT-21: columnas,
    lotes de usuarias y borrado) y `specs/index.md` al día.

### Y · `traza` (RF-17.53 a 17.59; D-298, D-426 y D-427) — carril B, ~1 día; 0 USD
Una rama y un PR. 🔒 T21 en `main` (misma puerta, mismo `worker`). No espera a T22. Proveedor simulado en todos los tests.
- [x] T28 — 🛑 Aclaraciones, spec, plan y tareas del bloque Y, firmadas por Mar el 28-dic con su resumen de una página (D-428).
- [x] T29 — Guardar (RF-17.53 a 17.55, 17.58 y 17.59): migración 0077, `textos` en la puerta, `guardar_llamada`, registro de
  tablas y borrados.
  - **Test (qué guarda):** una candidatura de un administrador deja una traza por llamada, enlazada a su fila de
    `llm_llamadas`; «Volver a leer» y el envío, también; una puntuación, ninguna; la misma candidatura de quien no es administrador,
    ninguna; una llamada que falla deja su entrada y la salida nula; con un reintento, una fila con la última respuesta.
  - **Test (privacidad):** con nombre, correo, teléfono y dirección sembrados, ninguno sale en `trazas`, y sí sus marcadores;
    `_registro`, los registros y `llm_llamadas` siguen sin texto; otro usuario no lee la fila (RLS) y la app sigue sin leer
    `llm_llamadas`.
  - **Test (borrar):** a los 31 días no está y a los 29 sí; desaparece al borrar la candidatura, un CV o la cuenta; sale en
    «Descargar mis datos»; `test_registro_duenas` en verde; `downgrade` y `upgrade` seguidos funcionan.
  - **Test (no estorba):** si guardar la traza falla, la candidatura acaba `lista` y su gasto queda guardado una sola vez.
  - **Hecho (30-dic, rama `traza`):** migración 0077 (`trazas`, `traza_de_candidatura`, `borrar_vencidos` con 4 columnas);
    `metricas.capturar(con_textos=…)` y `Llamada.textos` (fuera del `repr` y del registro en memoria); la puerta los adjunta,
    tapados y sin reponer; `worker._candidatura_trazada` y la traza en `guardar_llamada`, en un punto de guardado propio
    (si falla, el gasto de la llamada ya está escrito); `repositories/trazas.py`; `trazas` en el registro de tablas;
    `services/cv.eliminar` las borra todas. Tests: `test_s17_y_traza_puerta.py` y `test_s17_y_traza_bd.py`. Una candidatura
    hace 4 llamadas (CV, carta, `lector-ia` y juez) y deja 4 trazas.
- [x] T30 — Ver (RF-17.56 y 17.57): las dos rutas y el apartado en Costes.
  - **Test:** 403 sin ser administrador; 404 con la candidatura de otro, aunque quien mire sea administrador; filas en orden, con
    su suma; un texto con `<script>` se ve como texto; sin trazas, su mensaje. Capturas a 1280 y 390 px, claro y oscuro, con una
    traza inventada en `tests/capturas_datos.py`, cerrada y abierta.
  - **Hecho (30-dic):** `GET /api/costes/trazas` y `/{candidatura}` (`exigir_admin` y la RLS del propio administrador),
    apartado «Tus candidaturas, paso a paso» en `costes.html` y `costes.js` (texto con `textContent`, filas que se abren).
    Tests: `test_s17_y_traza_ver.py`. Capturas `admin-costes-traza` y `admin-costes-traza-abierta` en `tests/capturas.js`;
    la página para el OK de Mar, en `Extra Horma jobs\traza-capturas\`. Workflow temporal borrado antes del PR.
- [ ] T31 — Cierre: `specs/system.md` (tabla `trazas`; RT-06, dónde vive el texto), la nota de RF-15.24 y `specs/index.md` al día;
  suite en verde y PR. Tras publicarla, con la siguiente candidatura que Mar prepare: se ve entera, se abre en menos de 2 s y se
  anota aquí cuánto ocupa.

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
