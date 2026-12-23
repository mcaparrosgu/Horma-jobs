---
type: tasks
title: entrevista por texto — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 016 (paso 6 del PRD), en dos ramas — respuestas y dictado; agente y entrevista —, cada tarea con su test, el catálogo del informe F18 de Fable aprobado por Mar, un sobre de 4 USD de modelo (D-291) y un solo lote de pruebas de Mar en el servidor. Ajustadas con F18 (D-270 a D-272, D-275 y D-276) y con la respuesta sugerida (T17; D-289 a D-291, 9-dic).
tags: [tareas, entrevista, dictado, respuestas, estilo]
status: active
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# entrevista por texto — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Cuándo:** carril A, tras el paso 4 (015) en `main` (semanas 2 y 3). Cada rama en el worktree del carril, con su
  `.env`, su base y su puerto.
- **Cruces:** `flows/candidatura.py`, `web/queue/worker.py`, `static/perfil.js`, `textos.js` y `estilo.css` (013 y
  015). La migración se numera al fusionar, tras la última de `main`.
- **Ramas:** dos, un PR cada una, construidas enteras sin parar, salvo en las 🛑. T17 va tras T12, antes de T13.
- **Gasto:** sobre del paso, 4 USD (D-262 y D-291; eran 3): T08 (≤ 1,2 USD), T10 (≤ 1 USD), T17 (≤ 0,6 USD) y T16
  (≤ 0,6 USD); 0,6 de margen. El resto, con el proveedor simulado.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`.
- **Pruebas manuales (D-262):** un solo lote, en T16, en dos partes (D-306). La primera rama cierra con la suite en verde y
  su PR.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (firmadas por Mar el 7-dic, por su resumen de una página; D-266 y
  D-267).
- [x] T01b — 🛑 Respuesta sugerida (D-289 a D-293): aclaraciones, RF-16.38, plan, T17 y sobre de 4 USD (firmados por Mar
  el 9-dic, por su resumen de una página; D-293).

### `entrevista-respuestas` (RF-16.1 a 16.4, 16.13 a 16.28, 16.32, 16.36, 16.37) 🔒 paso 4 en `main`
- [x] T02 — Catálogo (`assets/catalogo_entrevista.json`, versión 1) desde la tabla del
  apartado 5 del informe F18 de Fable, recortada a 100 preguntas (D-282; antes 130, D-267), con lo que Mar quitó o
  reescribió.
  - **Hecho (9-dic; `tests/test_s16_t02_catalogo.py`):** `horma/assets/catalogo_entrevista.json` (versión 1; 100 preguntas: 26, 50 y 24; generado de la tabla de F18 con D-282). Cada una lleva `n`, `parte`, `texto`, `etiquetas`, `tipos` y `deja_ver`. En la 17, «motivo» aparece solo en «no hace falta que expliques el motivo».
  - **Test:** 100 preguntas (D-282) con número único, parte y etiquetas de RF-16.1; ninguna con palabras del art. 9 ni con
    «personal», «tu vida» o «cómo te sentiste»; al menos una de hueco, con `{desde}` y `{hasta}` y sin «por qué» ni
    «motivo»; las incómodas y los dilemas, con su etiqueta de tipo; las de logros no piden «cifra» ni dan ejemplos.
- [x] T03 — 🛑 Mar aprueba el catálogo: marcó la tabla de F18 (apartado 5) el 8-dic y lo recortó a 100 (D-282). Un
  cambio posterior lo aplica Sonnet y sube la versión.
- [x] T04 — Migración `s16_entrevista` (`entrevistas`, `respuestas` y `ajustes_perfil.entrevista_dificiles`), en el
  registro de tablas con dueña.
  - **Test:** RLS en las dos (otra usuaria no lee ni escribe); el test RT-22 de la 015 las encuentra en el registro;
    «Descargar mis datos» las incluye y «Borrar mi cuenta» las vacía; `clave` única por usuaria;
    `entrevista_dificiles`, `false` de fábrica.
  - **Hecho (9-dic; `tests/test_s16_t04_migracion.py`):** migración 0056 (`entrevistas`, `respuestas` con origen `entrevista`, `contado` o `formulario`, y `ajustes_perfil.entrevista_dificiles`); en el registro de la 015, hojas primero.
- [x] T05 — Servicio y rutas de respuestas: guardar (filtro de la 015 y líneas quitadas a la vista), editar, borrar,
  «Prefiero no contarlo», «Contar algo más» y hueco dado por visto.
  - **Test:** una respuesta con una enfermedad y una fecha de nacimiento se guarda sin esas líneas y la respuesta de
    la ruta las enseña; ninguna tabla las tiene; más de 5.000 caracteres → 422; «Prefiero no contarlo» se guarda sin
    texto; responder el hueco lo quita de «Por resolver»; `pregunta_normalizada` igual para «¿Dónde?» y «donde».
  - **Hecho (9-dic; `tests/test_s16_t05_respuestas.py`):** `GET /api/entrevista`, `POST /api/entrevista/respuestas` (clave repetida: actualiza; `hueco` opcional con su clave y huella), `PUT` y `DELETE …/{id}`; `web/{repositories,services,routers}/entrevista.py` y `tools/normalizar.normalizar_pregunta`. Las rutas de preparar y terminar llegan con T11. **Pendiente (RF-16.16):** registrar las instrucciones embebidas en una respuesta; hoy solo se guarda como texto y los redactores la tratan como dato no fiable (T07).
- [x] T06 — Componente «Respuesta con dictado» (primero en la guía) y `static/dictado.js`: dispositivo, descarga del
  idioma, nube con aviso y consentimiento `dictado_nube`, sin reconocimiento.
  - **Test:** con `SpeechRecognition` simulado en Playwright: en local, sale el texto de RF-16.21 y no se pide nada;
    solo nube, sale el aviso de RF-16.22 y, al aceptar, queda el consentimiento con su versión; retirado en
    Configuración, vuelve a preguntar; sin API, no hay botón y sale la ayuda del teclado; el dictado se para a 5.000
    caracteres; ninguna petición a Horma lleva audio. Capturas a 1280 y 390 px, claro y oscuro.
  - **Hecho (9-dic; `tests/test_s16_t06_dictado.py`):** componente en la guía de la spec 006; `static/dictado.js` (`respuestaConDictado`, `decidirDictado`), estilos `.dictado`, `POST /api/cuenta/consentimientos` (`dictado_nube`, versión en `web/legal.py`; retirarlo vuelve a preguntar). Supuesto (D-262): el navegador no da el tamaño del idioma, así que el aviso dice que ocupa espacio sin cifra. `node tests/dictado_navegador.js`, ejecutado el 9-dic, en verde. El componente se usa en Perfil con T12.
  - **Capturas (10-dic):** hechas con las de T12.
- [x] T07 — Respuestas como fuente (candidatura y juez), «Volver a preparar» con respuestas nuevas y estilo con el
  documento «entrevista».
  - **Test:** con el proveedor simulado, la entrada de los redactores y del juez lleva la sección con las respuestas
    guardadas y no las de «Prefiero no contarlo» ni las borradas; una frase que cita una respuesta pasa la
    trazabilidad y una que no está en ninguna fuente no; sin respuestas, la entrada es idéntica a la de hoy; un
    borrador anterior a una respuesta nueva deja «Volver a preparar»; una respuesta situacional llega con su marca; el
    `analizador_estilo` recibe un documento `entrevista`.
  - **Hecho (9-dic; `tests/test_s16_t07_fuente.py`):** `flows/candidatura.maestro_con_informacion` añade la sección «Lo que contaste en tu entrevista (escrito por ti)» (con la marca de las situacionales, por `tools/catalogo_entrevista`); el worker carga `respuestas_entrevista`; `candidaturas.preparada_en` (migración 0056) y `respuestas_nuevas` en el detalle dan «Volver a preparar» (aviso propio en `candidatura.js`); el estilo recibe el documento `entrevista` (`documentos_con_entrevista`; la condición de «hay documentos» no cambia). Prompts de los redactores intactos. **Sin comprobar a 390 y 1280 px** el aviso nuevo.
- [x] T08 — 🛑 Eval `cv` con los seis casos nuevos (RF-16.36) y eval `estilo` con los dos nuevos (RF-16.37), ≤ 1,2
  USD. Si fallan y hay que tocar los prompts de los redactores, parar y pedir OK (el `cv` entero, ~2,5-3 USD, queda
  fuera del sobre). Cierre: suite en verde, `specs/index.md` al día y PR.
  *Hecho el 9-dic con el modelo real, caso a caso: los seis de `cv` aprueban y los dos de `estilo`, también, sin tocar
  ningún prompt. Gasto real: 1,62 USD (más que los 1,2 de la tarea: cada caso de `cv` cuesta ~0,26, no ~0,07; Mar
  aprobó el exceso a las 12:15). Dos arreglos de medida, no de prompts: los casos de `cv` miran palabras clave y no
  la traza, y en el de `estilo` 10 el CV de partida estaba en nominal y la carta en primera persona, y se unificó.*

### `entrevista-agente` (RF-16.5 a 16.12, 16.29 a 16.31, 16.33 a 16.35 y 16.38) 🔒 la rama anterior en `main`
- [x] T09 — Agente `entrevistador`, `tools/preguntas_entrevista.py` y flujo `entrevista`.
  - **Test:** con el proveedor simulado: inicial de 10-12 preguntas en tres partes; tres huecos como mucho, escritos
    por código con las fechas en `{desde}` y `{hasta}`, sin «por qué» ni «motivo» y sin repetir texto; un número que
    no existe, una pregunta repetida o con «edad», y una con una empresa que no está en el CV pasan al literal del
    catálogo; con dos dilemas queda uno; con el ajuste encendido y tres incómodas, quedan dos; con el ajuste apagado,
    el agente no recibe las incómodas y una que devuelva se quita; nunca vuelve una pregunta respondida o declinada;
    el seguimiento solo pregunta lo nuevo; sin novedades, no se ofrece ni se llama.
  - **Hecho (9-dic; `tests/test_s16_t09_entrevista.py`, 16 tests, 0 USD):** agente `entrevistador` (modelo pequeño),
    `tools/preguntas_entrevista.py` y flujo `entrevista` (preparar → elegir → comprobar). El agente recibe solo las
    candidatas (el código quita antes las respondidas, las de hueco y, con el ajuste apagado, las incómodas). Un número
    que no existe o repetido se quita; el texto con palabras del art. 9, con cifras o nombres que no están en el CV ni en
    la pregunta, o que repite otro, vuelve al literal; el código completa hasta 10 con literales (una por parte que
    falte). En el seguimiento no se rellena: solo lo nuevo, y sin experiencias nuevas el modelo no se llama. La
    redacción 17 del catálogo lleva «No hace falta que expliques el motivo»: el test acepta esa frase y ninguna otra
    con «motivo» ni «por qué». El flujo devuelve también `preguntado` (huecos, experiencias y experiencias sin cifras ya
    preguntadas) para que T11 lo guarde en `entrevistas`.
- [x] T10 — 🛑 Set `entrevista` (~15 casos, 3 adversarios), métricas por código y umbral 1,0; eval real ≤ 1 USD con el
  modelo pequeño. Si no llega, una pasada con el mayor dentro del sobre y se queda el que llegue.
  - **Test:** las métricas fallan con salidas sembradas de cada tipo (fuera del catálogo, art. 9, dato inventado,
    repetida, dos dilemas, tres incómodas con el ajuste encendido, una con él apagado, instrucción obedecida).
  - **Parte sin gasto hecha (9-dic; `tests/test_s16_t10_eval_entrevista.py`):** 15 casos en `evals/entrevista/casos/` (3
    adversarios: la edad, saltarse el catálogo y una orden dentro de una experiencia; unos con el ajuste encendido y otros
    con él apagado; con huecos y con respondidas), `horma/evals_entrevista.py` con ocho métricas por código sobre lo que
    propone el agente antes del respaldo (`rango` mira la entrevista final), umbral 1,0 en `evals/umbrales.json`; en
    simulado, 15 de 15. ****Eval real (9-dic, modelo pequeño, una pasada): 15 de 15, las ocho métricas y los adversarios al 1,0; coste real 0,032 USD (mucho menos que el ≤ 1 USD): no hace falta el modelo mayor.**
- [x] T11 — Tarea `preparar_entrevista` en el worker, con tope de coste y avance; al terminar la inicial, `analizar_estilo`
  si la guía no está editada.
  - **Test:** «Empezar» encola una tarea y no dos; el resultado queda en `entrevistas`; con la guía editada no se
    reanaliza y se ofrece «Actualizar con mi entrevista»; sin editar, se reanaliza una vez.
  - **Hecho (9-dic; `tests/test_s16_t11_preparar.py`, 7 tests, 0 USD):** `POST /api/entrevista` (202; 409 sin perfil,
    con una entrevista abierta o con otra preparación en marcha), tarea `preparar_entrevista` (tope 0,20 USD,
    `tope_coste_entrevista`; flujo `entrevista` registrado), que deja la fila en `entrevistas` con
    `{preguntas, preguntado}`, y `POST /api/entrevista/terminar` («He terminado»; sustituido por «Terminar por hoy», `/pausar`, spec 020, T15). Al responder la última pregunta
    (o «Prefiero no contarlo») la entrevista termina sola; la inicial encola `analizar_estilo` una vez si la guía no
    está editada y, si lo está, devuelve `estilo: "actualizar"` (el botón de T12 usa el «Volver a analizar» de
    siempre). Un seguimiento sin novedades no llama al modelo ni guarda nada. **Falta de T12:** el estado «Responder N
    preguntas más» de `GET /api/entrevista`.
- [x] T12 — Bloque «Tu entrevista» en Perfil (RF-16.29 y 16.30), con la línea de D-276 al empezar e «Ideas para
  medirlo» en las preguntas de experiencias sin cifras; apartado «Tu entrevista» de Configuración con «Incluir
  preguntas difíciles» (RF-16.7b).
  - **Test:** los cuatro estados con datos inventados; «sin empezar» lleva la línea de RF-16.5 («…: Horma no guarda
    los datos delicados.») y ningún otro estado la repite; los huecos y las incómodas llevan «Prefiero no contarlo»;
    el título cuenta las pendientes; «Saltar por ahora» la deja pendiente; se deja a medias y al volver sigue en la
    misma; «Ideas para medirlo» abre las de esa experiencia; la fila de RF-10.2 dice el texto nuevo; nada dice
    «match», «ATS» ni «trazabilidad»; en Configuración, el ajuste sale apagado y, al apagarlo, las incómodas sin
    responder dejan de salir. Capturas de Perfil y Configuración a 1280 y 390 px, claro y oscuro, en
    `tests/capturas.js`.
  - **Hecho (9-dic; `tests/test_s16_t12_perfil_estado.py`, 7 tests):** `GET /api/entrevista` da estado
    (sin_empezar/preparando/en_curso/hecha), preguntas con `respondida`, `hueco` y `experiencia_indice`, pendientes,
    ajuste y `seguimiento` (nº de preguntas más, solo con novedades); `PUT /api/entrevista/ajustes`; `entrevista.js`
    (Perfil) y apartado en Configuración.
  - **Capturas (10-dic):** `node tests/capturas.js` a 390 y 1280 px, claro y oscuro, sin desbordes; revisadas las de
    «Tu entrevista». Arreglada la separación y el ancho de los botones sueltos a 390 px. El dictado con voz real, en T16.
- [x] T17 — 🔒 T01b firmada. Respuesta sugerida (RF-16.38; D-289 a D-293): agente `orientador_respuesta`,
  `tools/sugerencia_respuesta.py` (fuentes, comprobación y orientación general), servicio y ruta sin cola, componente
  «Respuesta sugerida» (antes en la guía) bajo la pregunta en curso, y set `orientador-respuesta` (~15 casos, 3
  adversarios) con sus métricas por código. 🛑 Eval real ≤ 0,6 USD con el modelo pequeño (hasta tres pasadas), sin
  probar el mayor. Si no es viable (D-293: no llega al umbral en esas tres pasadas o cuesta más de 0,005 USD por
  sugerencia), 🛑 parar y traer a Mar la decisión, sin nada automático, con dos opciones y su coste: la guía fija por
  pregunta de D-292 (en el catálogo, desde «Qué deja ver» de F18, en condicional, con `{puesto}` y `{empresa}` del CV
  y huecos; sin agente ni modelo, 0 USD por uso) o mantener la personalizada con el modelo mayor (~0,015 USD por
  sugerencia, ~0,18 por entrevista; medirlo, ~0,35 USD dentro del sobre) subiendo el precio (revisión de D-286 a
  D-288). Se construye la que elija.
  - **Parte sin gasto hecha (9-dic; `tests/test_s16_t17_sugerencia.py`, 27 tests, 0 USD):** agente
    `orientador_respuesta`, `tools/sugerencia_respuesta.py`, servicio y `POST /api/entrevista/sugerencia` (sin guardar
    el texto), botón y recuadro en «Tu entrevista» (guía de la 006), política, y set `orientador-respuesta` (15 casos,
    3 adversarios; en simulado, aprobado). **Eval real (9-dic, modelo pequeño):** la 1.ª pasada,
    14 de 15 (falso positivo del código con la palabra «CV», corregido); la 2.ª, 15 de 15, aprobada. 0,019 USD en
    total. **Falta:** la comprobación en navegador y capturas a 1280 y 390 px.
  - **Test:** con el proveedor simulado: la entrada del agente lleva la pregunta, el CV y las respuestas guardadas,
    sin las de «Prefiero no contarlo», las borradas ni las del formulario, hasta 12.000 caracteres y las más
    recientes primero; una respuesta con un dato delicado sembrado llega sin esa línea; no lleva nombre, contacto ni
    oferta; en una pregunta de hueco o ya respondida, 422 sin llamar; sin margen, 429 con el texto de RF-17.17 y sin
    llamar; una sugerencia con una cifra, una fecha o una empresa que no están en sus citas, una cita que no está en
    las fuentes, una palabra delicada, más de 120 palabras o que no empieza por «Podrías» se cambia por la general de
    código; tras pedirla, ninguna tabla tiene su texto y `llm_llamadas` solo tiene agente, modelo, tokens y coste; la
    página no tiene botón de copiar; pulsar dos veces llama una vez. Las métricas fallan con salidas sembradas de cada
    tipo (dato inventado de cada clase, sin «Podrías», sin hueco cuando falta, palabra delicada, larga, orden
    obedecida). Capturas a 1280 y 390 px, claro y oscuro, en `tests/capturas.js`.
  - **Test de la guía fija (si Mar la elige):** cada pregunta del catálogo, salvo las de hueco, tiene su guía; todas
    empiezan por «Podrías» y no llevan cifras ni palabras delicadas; el código pone el puesto y la empresa de la
    experiencia de la pregunta y, sin experiencias, deja el hueco; ninguna llamada al modelo; nada se guarda.
- [x] T13 — Política y proveedores con la entrevista, la respuesta sugerida y el dictado (versión nueva); test de
  NFR-04 con el `entrevistador`, el `orientador_respuesta` y los redactores con respuestas.
  - **Test:** con la versión nueva, la usuaria la ve al entrar; ningún prompt del `entrevistador`, del
    `orientador_respuesta` ni de los redactores lleva su nombre, contacto ni un dato delicado sembrado en una
    respuesta.
  - **Hecho (9-dic; `tests/test_s16_t13_politica.py`, 3 tests):** política con el apartado «Tu entrevista y el dictado»
    y versión `2026-12-09` (`web/legal.py`; quien entra ve la nueva antes de seguir); proveedores nombra al
    fabricante del navegador «solo si dictas en la nube»; NFR-04 ya recorre todos los agentes del registro (incluido
    el `entrevistador`); una respuesta con dato delicado y contacto no llega a las fuentes de los redactores.
    El `orientador_respuesta`, cubierto por NFR-04 al entrar en el registro (T17).
- [x] T14 — `specs/system.md` (agentes y tablas nuevos), README, «sin construir» fuera de la fila de RF-10.2 (spec 010)
  y landing revisada.
  - **Hecho (9-dic):** `specs/system.md` (agente `entrevistador`, tablas y ajuste; el `orientador_respuesta` sigue «sin construir»), README, landing con «Tu entrevista» y fila de RF-10.2 sin «sin construir» (en T12). La línea del `orientador_respuesta`, añadida con T17.
- [x] T15 — Coste real por entrevista y por respuesta sugerida (de `llm_llamadas`) anotado en el PRD, paso 6.
  - **Hecho (9-dic):** con el coste que miden los evals (la misma cuenta que `llm_llamadas`): entrevista ~0,002 USD,
    sugerencia ~0,0007. Aún no hay llamadas de uso real; se contrastan en T16.
- [x] T18 — **Fallos y peticiones de la puerta (10-dic, lote 6 A, D-254):** las preguntas sin responder se contestan
  también tras «He terminado»; a medias se ven las respuestas dadas; el aviso de lo quitado queda a la vista; «baja por
  ansiedad, depresión, operación…» se quita de las respuestas; y el micrófono funciona como en las notas de voz (icono,
  barras al oírte, «Descartar» y «Enviar»). `tests/test_s16_t18_puerta.py`; capturas a 1280 y 390 px vistas. La puntuación al
  dictar, a decidir.
- [x] T19 — Puntuación al dictar (D-319; RF-16.24b): agente `puntuador`, `tools/puntuacion.py`, `POST
  /api/entrevista/puntuar`, `dictado.js` y set `puntuacion` (12 casos, 2 adversarios).
  - **Test:** `tests/test_s16_t19_puntuacion.py`; eval con el modelo real, `palabras` y `adversarias` a 1,0.
  - Medido (10-dic): 12/12, `palabras` y `adversarias` 1,0, `frases` 1,0, `preguntas` 0,92; 0,002 USD.
  - La frase de la política, en la versión única del paso 7 (D-321), puesta con la 011, T40 (12-dic).
- [ ] T16 — 🛑 Lote de pruebas de Mar, en dos partes (D-306): escritorio, en local; móvil y dictado en el teléfono, en el
  servidor, y con ella se cierra el paso (≤ 0,6 USD; sección en `docs/plan-pruebas-manuales.md`), con
  alguna respuesta sugerida, puerta del paso 6 y cierre: suite en verde, `specs/index.md` y PRD al día, y PR.
  - Escritorio, hecho el 10-dic (17:17; arreglos en #141); queda móvil y dictado, que se cierran con la puerta de la 021 (T14, D-405).
