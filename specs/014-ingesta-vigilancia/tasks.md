---
type: tasks
title: ingesta-vigilancia — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 014 (paso 5 del PRD), en cuatro ramas. Cada una empieza con un test que falla; cada fuente es un cambio pequeño con su calificación; cada gasto, con estimación y OK de Mar.
tags: [tareas, ingesta, fuentes, ritmo, vigia, lugar]
status: active
sources: [./plan.md]
generated: { at: 2026-11-30 }
verified: { by: human, at: 2026-11-30 }
stale_after: null
---

# ingesta-vigilancia — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

PR en `main`: `ingesta-a` #55, `ingesta-b` #56, arreglos de T30 #58, «Buscar por lugar» #59, `ingesta-c` #61, arreglos de
pruebas y carga inicial #62 y #64, programador #67, permisos y feeds #68, regla de calificación #69, Lever y Ashby #70, imagen con navegador #71.

## Forma de trabajo
- **Ramas:** `ingesta-a`, `ingesta-b`, `ingesta-c` e `ingesta-d`, un PR cada una y en ese orden. Cada rama se construye
  entera, sin parar entre tareas, salvo en las 🛑.
- **Gasto:** solo en las tareas con 🛑 de gasto; estimación antes y OK de Mar ([plan](./plan.md), Costes).
- **Fuente nueva:** calificación apta (o la regla de D-104), fixture inventada con la estructura de la web, test que
  falla y su línea aquí. Si la calificación no pasa, se anota el motivo y la fuente no entra.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Sin red: transporte simulado, reloj falso y fixtures.
- **Pruebas manuales:** un lote al cerrar cada paso (D-262): el del paso 5 (T44) está hecho (9-dic); el 5b tendrá el suyo.
- **Corte del paso 5 (D-253):** lo cierran T31, T40 y T41 y T42 con el primer conector (muestras de los grandes; el segundo, en 5b), T45, la pausa del navegador
  (D-246), T44, T56 y T50. **Pasan al paso 5b,** en el carril B tras desplegar (D-260): T26 (Personio), T27 (texto de Lanbide), T33 (Gi Group),
  T36, T39, T43, T46, T47, `web_empleo`, la búsqueda del vigía y Cornerstone; y el bloque I, datos de la oferta (T57 a T63, D-324).
- **Lever y Ashby: no aptas hoy (Lever, a permiso; Ashby, sin condiciones halladas); 0,041 USD** (7-dic, `fuente calificar --local`).
  Siguen inactivas; aparcadas al paso 5b (D-268).

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas, firmados por Mar (30-nov, D-165; con D-160 a D-164).

### A · Ritmo y buenas prácticas (rama `ingesta-a`; RF-14.1 a 14.7)
La migración 0034 adelanta de T12 las columnas de `fuentes` que RT-15 a RT-19 necesitan (D-172).

- [x] T02 — Paquete `horma/ingesta/` con `api.py` (sale de `horma/ingesta.py`) y `scrapy`, en `pyproject.toml`. Una
  línea aquí: Scrapy en vez de `httpx` porque trae `robots.txt`, ranura por dominio y `AutoThrottle` (D-136).
  - **Test:** los tests de ingesta de siempre pasan importando desde el paquete; `import-linter` sigue en verde.
- [x] T03 — `scrapy_base.py` y `pasada.py`: una ejecución en un subproceso, con el `User-Agent` de D-105.
  - **Test:** una fuente inactiva o sin calificación apta no se pide; cada petición lleva el `User-Agent` exacto.
- [x] T04 — RT-15 y D-104 en `middlewares.py`: `robots.txt` antes de nada; veto a agentes de IA, a todos, o
  `ai-input=no` → no apta; `robots.txt` con 5xx → veto total; excepción solo con `licencia_abierta`.
  - **Test:** un `robots.txt` por caso (veta `ClaudeBot`, `Disallow: /`, `ai-input=no`, `ai-train=no`, 503) da lo
    esperado; con `licencia_abierta`, el `Disallow: /` no frena.
- [x] T05 — RT-16: una petición a la vez por dominio, pausa de la fuente o `Crawl-delay` si es mayor, `AutoThrottle`.
  - **Test:** con reloj falso, dos peticiones al mismo dominio nunca están a menos de la pausa; dos dominios sí van a la vez.
- [x] T06 — RT-17: `Retry-After` y espera exponencial con azar, tres intentos; 403, captcha o sesión → para la fuente
  y la deja «no apta» con motivo.
  - **Test:** 429 con `Retry-After: 30` espera 30 s; sin él, tres esperas crecientes y `error`; 403 y una página 200
    con captcha dejan la fuente «no apta» sin más peticiones.
- [x] T07 — RT-18: `cada_horas`, `id_externo` y huella conocidos (ruta nueva de la API), `ETag` e `If-Modified-Since`,
  y carga inicial que retoma donde quedó.
  - **Test:** la segunda ejecución no repite ninguna petición de detalle; un 304 no vuelve a leer; una carga cortada a
    mitad sigue en la página siguiente.
- [x] T08 — RT-19 en `limpiar.py`: correos, teléfonos y nombres por patrón y por campo conocido.
  - **Test:** fixtures con datos personales sembrados (texto de ECyL, «Nombre del consultor» de Michael Page) quedan
    limpias al 100 %; importes, fechas e identificadores no se tocan.
- [x] T09 — Himalayas, Jobicy y arbeitnow, portadas a Scrapy con su mapeo de siempre. Remotive sale de
  `config/endpoints.json` y su test se adapta (D-144).
  - **Test:** los tests de las tareas T29 a T31 de la spec 005 (`tests/test_f5_t29_adaptadores.py`,
    `test_f5_t30_fuentes_nuevas.py` y `test_f5_t31_infojobs.py`) pasan con el conector nuevo; Remotive ya no está en la semilla.
- [x] T10 — RT-15 a RT-19 en la CI (job `calidad`), sin red.
- [x] T11 — 🛑 Lote A de pruebas manuales (Mar): una ingesta de Himalayas desde el panel; ver el `User-Agent` y el ritmo
  en el registro. 0 USD. *(Pasado el 30-nov: la ejecución la lancé sin el botón y Mar comprobó el panel; salieron tres
  arreglos, en `test_s14_t11_arreglos.py`. Analizar las 38 ofertas nuevas costó 0,05 USD.)*

### B · Programador, embudo, vigencia, lotes y tanda 1 (rama `ingesta-b`; RF-14.8 a 14.22 y 14.35)
- [x] T12 — Migración del plan (el resto de columnas de `fuentes`, además de las de la 0034; `ejecuciones_ingesta` y `ofertas`; tablas
  `exclusiones_ingesta`, `ajustes_sistema` e `informes_vigia`).
  - **Test:** la migración sube y baja; RLS de `ofertas` sin cambios para las usuarias.
- [x] T13 — Programador en el worker (RF-14.8): crea las ejecuciones vencidas, una sola al despertar, sin dos fuentes
  con hosts compartidos a la vez. El ingestor pasa de una ejecución a la vez (rama A) a hasta 4. Las cargas largas
  retoman por cursor: dar a cada pasada un límite que llegue a lo nuevo.
  - **Test:** con reloj falso, tras 3 días dormido crea una sola ejecución por fuente; no crea otra si hay una pendiente.
- [x] T14 — (registrada por Mar el 4-dic; desde el 5-dic, cada día a las 10:00: a las 04:00, con batería, el portátil no despertaba) Script de la tarea programada de Windows (`scripts/ingesta-diaria.ps1`): despierta el PC, levanta Docker,
  espera al fin de la pasada y lo deja dormir. 🛑 Mar lo registra en su PC (permisos de administradora).
- [x] T15 — Pasada completa y embudo (RF-14.9 a 14.11): `completa` con evidencia, embudo por fuente, aviso por cero o
  caída de más del 50 %, pausa tras 3 fallos.
  - **Test:** un listado truncado no es completo; un cero completo es válido; una caída del 60 % avisa y no retira nada.
- [x] T16 — Filtro por código (RF-14.12): España, título y URL, texto, fecha de cierre y antigüedad de 60 días.
  - **Test:** las 94 de McDonald's de 2025 o antes (fixture) quedan fuera; una con cierre futuro y publicada hace 90
    días entra; una sin texto solo entra si la fuente es de extracto.
- [x] T17 — Duplicados (RF-14.13): misma URL de candidatura o mismo id de ATS → «repetida», agrupada, sin borrar.
  - **Test:** dos «Dependiente/a — Madrid» con distinta URL siguen siendo dos; la misma oferta en la ETT y en Workday,
    con la misma URL de candidatura, queda agrupada.
- [x] T18 — Lugar (RF-14.14): `horma/assets/ine/` generado desde el fichero del INE y `horma/tools/lugar.py`.
  - **Test:** «Alcobendas» da Madrid y Comunidad de Madrid; «Bizkaia» y «Vizcaya», lo mismo; un texto sin lugar deja
    los códigos vacíos y suma en el embudo.
- [x] T19 — Empleo público y extracto (RF-14.15 y 14.16): marcas `empleo_publico` y «sin texto completo», y la
  pantalla de la oferta enseña el texto según la fuente.
  - **Test:** una oferta de extracto nunca guarda más del extracto; el filtro de empleo público la separa.
- [x] T20 — Vigencia (RF-14.19): vistas al cerrar una ejecución completa, cierre tras 2 ausencias, fecha de cierre, 410
  o dos 404; reapertura; borrado a los 30 días sin candidatura (sustituye al de `caduca_en`).
  - **Test:** una oferta ausente en una pasada incompleta no suma ausencia; con dos completas, se cierra; si vuelve,
    se reabre con su historia.
- [x] T21 — «¿Sigue abierta?» (RF-14.20 y 14.21): condición en `buscar_ofertas`; petición antes de redactar o enviar,
  salvo LinkedIn, Indeed e InfoJobs. Corrige `descargar_http`: valida cada salto con `validar_url`.
  - **Test:** una oferta cerrada no se puntúa ni se redacta y no llama al modelo; una redirección a `127.0.0.1` se
    corta; una oferta de LinkedIn no hace ninguna petición propia.
- [x] T22 — Exclusiones (RF-14.22): la administradora excluye un dominio; no se pide más y sus ofertas se borran.
  - **Test:** tras excluir, la siguiente ejecución no hace ninguna petición a ese dominio.
- [x] T23 — Lotes (RF-14.17 y 14.18): `horma/llm/lotes.py`, tarea del worker, tope diario de `ajustes_sistema`.
  - **Test:** con el proveedor simulado, solo se manda lo que cabe en el tope; lo demás espera al día siguiente; una
    salida inválida va por una llamada normal; un lote sin volver en 24 h devuelve sus ofertas a la cola.
- [x] T24 — Panel de ingesta (RF-14.35): estado, vía, embudo, última pasada completa, gasto del día y bloque «Ajustes»
  con su valor de fábrica. Corrección: «Intervalo: sin límite» en las fuentes sin `cada_horas` (RF-14.35). Comprobado a 1280 y 390 px, en claro y en oscuro.
- [x] T25 — Línea base del catálogo al empezar (consulta de solo lectura), para medir el antes y el después.
  - **Línea base (30-nov-2026, Horma local):** 217 ofertas de catálogo, 203 vigentes; 32 de España y 37 en remoto.
    Por fuente: himalayas 80, arbeitnow 62, jobicy 40, sin fuente 35. Fuentes activas: 3.
- [ ] T26 — Tanda 1, ATS: Teamtailor y Personio con todos sus tablones (sin el tope de 300 de la prueba), Workable por su
  fichero global y Greenhouse con su lista. Una tarea y un test por conector.
  - **Hecho salvo Personio:** los cuatro conectores con sus tests; Teamtailor con 1.078 tablones. Personio solo con 16
    (los de la prueba): no hay una lista completa con licencia clara. En ambos, un «no» salta solo ese tablón (D-175).
  - 28-dic: el directorio de LastRound (CC BY 4.0) tampoco trae Personio. Corregido, con su test: las ofertas
    escritas en otro idioma se perdían, porque solo se pedía `?language=es` y llegaban sin descripción.
- [ ] T27 — Tanda 1, datos abiertos: Feina Activa y Lanbide (con más texto: la ficha de detalle, si la fuente la da;
  D-103) y ECyL (D-104, limpiando contactos). 🛑 Si el permiso automático frena la lectura de ECyL, Mar lo autoriza; no
  se fuerza.
  - **Hecho salvo el texto de Lanbide:** los tres conectores con sus tests. Lanbide entra con el texto cortado de su
    feed; leer su ficha web queda por decidir.
  - 5-dic: Feina Activa, calificada apta (licencia abierta de la Generalitat) y activada; su fichero está al día.
    Lanbide, con su licencia marcada (D-104) y sin activar: su servidor de datos no respondía ese día.
  - 28-dic: sigue sin responder (desconecta sin contestar); la ficha web no se ha podido mirar.
- [x] T28 — Tanda 1, HTML y sitemap: Imán y Grupo Crit (Bizneo), Eurofirms (1 cada 3 s), SuccessFactors (Meliá,
  Mapfre, Vithas), Workday (sitemap y `JobPosting`, D-020), Lidl y McDonald's (1 cada 10 s). Un test por conector.
- [x] T29 — Tanda 1, Ananda solo con extracto y enlace (D-164).
  - **Test:** la oferta de Ananda guarda el extracto y el enlace, nunca el texto entero.
  - *(5-dic, D-228: Ananda pasa a permiso; el conector de extracto queda construido, sin activar.)*
- **Calificación de las 25 fuentes de la tanda 1 (RF-14.23; 30-nov, con D-177): 13 aptas; ninguna activada ni
  registrada en Horma** (se calificó en una copia de la base y con el flujo suelto). Resultados:
  `Extra Horma jobs\copias\calificacion-30nov-d177.json` y `calificacion-30nov-condiciones.json` (con la URL de
  condiciones puesta a mano; en Workday, el aviso legal de la web corporativa).
  - Aptas (13): ECyL, Teamtailor, Vithas, Ananda, Workable, Imán, Eurofirms, McDonald's, y Santander, BBVA, Sanofi,
    Roche y Novartis (Workday).
  - No aptas (2): Repsol (prohíbe el «data mining») y HP (según el buscador, sus términos en inglés prohíben robots; no
    se pasó por el modelo).
  - Pendientes de revisar (9): Mapfre (la URL era un índice), Lidl, Feina Activa, Lanbide, Grupo Crit, Meliá, Acciona,
    Airbus y AstraZeneca. En Feina Activa y Airbus lo impide el `robots.txt`; en Meliá y AstraZeneca, un 403 en la web
    corporativa. *(Corrección del 5-dic: el `robots.txt` de Feina Activa no veta nada; faltaban sus condiciones.)*
  - Sin veredicto (1): Personio (su `robots.txt` responde 429).
  - Por revisar con el abogado: Imán, Eurofirms, Novartis y Ananda limitan el uso a no comercial o privado; BBVA prohíbe
    «extracción y/o reutilización»; Teamtailor, Workable y McDonald's se juzgaron con condiciones de la plataforma.
  - El `robots.txt` de los datos de Lanbide y ECyL veta la lectura (excepción de dato abierto, D-104, que la
    calificación no aplica).
- [x] Regla de calificación abierta y buscador de condiciones arreglado (D-177; `tos` casaba dentro de «datos»,
  «contratos» o «eventos»; `tests/test_s14_regla_abierta.py`). Evals reales de `fuentes`: 8 de 8, aprobado (0,056 USD),
  tras aclarar en el prompt que prohibir revender no es prohibir copiar (la primera pasada falló ese caso, 0,056 USD).
- **En Horma (1-dic, noche; D-182): 9 calificadas, 0,19 USD.** Aptas y activadas: ECyL, Teamtailor, Workable, Vithas,
  McDonald's, Santander, Sanofi y Roche. Greenhouse, pendiente de revisar esa noche (su página legal es un índice); recalificada apta después (D-187). Roche,
  desactivada: su pasada fallaba (413, arreglado después; sigue desactivada hasta el OK de Mar). Cada una se activó con una ejecución limitada, para no lanzar T31.
- **Punto 2 de la hoja (5-dic, D-218): 10 calificadas en Horma, 0,198 USD** (resultado en
  `Extra Horma jobs\copias\calificacion-5dic-punto2.json`).
  - Apta: Feina Activa. Ya aptas: Lanbide (D-104) y Roche (por reactivar). Amavir y la CUN ya entran por Teamtailor.
  - Dudosas (Horma las da aptas con extracto): Adecco y Grupo Crit prohíben extraer; Michael Page, Lidl, Grifols,
    Hospiten y Cofares, el uso comercial o fuera del personal. Adecco quedó «pendiente de revisar» (sus condiciones se
    pintan con JavaScript) y se leyó a mano.
  - No aptas: Telefónica (prohíbe la minería de datos) y Manfred (sus condiciones responden 403).
  - Sin calificar: Meliá (aviso legal con 403) y Mapfre (no publica condiciones).
  - **Activadas el 5-dic (PR #67 fusionado e imagen reconstruida):** Feina Activa (primera pasada completa: 3.531
    nuevas y 1.387 descartadas por antiguas), Roche (8 nuevas; paró en un 429 de Workday) y Santander, reactivada (su
    próxima pasada, al día siguiente). Lanbide, sin activar: su servidor de datos seguía sin responder.
  - **Decidido el 5-dic (D-221 a D-223):** las dudosas **no se activan sin un «sí» escrito o su feed** (D-222):
    «no comercial» deja de valer cuando Horma cobre. Correo de permiso a Adecco, Imán, Michael Page, Eurofirms y Grupo
    Crit (enviado por Mar el 5-dic; Adecco, por su formulario); BBVA, Lidl, Grifols, Hospiten, Cofares, Novartis, Ananda y Meliá, en una segunda tanda.
    Santander sigue activa. **Mapfre, apta por silencio** (D-177): calificación anotada a mano (D-225) y activada el
    5-dic; su primera pasada, en la siguiente tarea diaria.
    Meliá: su aviso legal limita el uso a personal y no comercial y prohíbe copiar sin autorización escrita (D-223).
    **Regla llevada a las specs el 5-dic (D-228):** cuatro resultados (no apta, a permiso, sin copiar y apta); se
    construye en T51 a T56 (T51 a T54, hechas el 5-dic). Hasta desplegarla y recalificar (T55), las dudosas no se activan a mano.
- [x] T30 — 🛑 OK al gasto (~0,06 USD): primer lote real de 100 ofertas; coste por oferta medido. *(1-dic, D-182: 100
  ofertas por lotes, 0,058 USD, 0,00058 por oferta; el lote tardó 5 min. Las fuentes nuevas aportaron 63
  de España: ECyL 30, Vithas 20, McDonald's 10, Santander 2 y Roche 1.)*
- [ ] T31 — 🛑 OK al gasto (8-11 USD en varios días, a 1 USD al día: D-220 y D-231): carga inicial de la tanda 1. Empieza la
  cuenta de 7 días al fusionar la rama. *(Propuesta con lo medido en T30, 1-dic: unos 2,9 USD por cada 5.000 ofertas
  analizadas, de España o no. Arreglar antes los fallos de T30 y lanzarla con tope de 0,50 USD al día: unas 850 al
  día, 5.000 en 6 días.)* **Lanzada el 4-dic (D-213):** lectura previa gratis, 7.116 ofertas sin analizar (unos
  4,9 USD), tope de 0,50 USD al día y primer lote de 1.000 enviado. Himalayas, a medias por su 429. **5-dic (D-220):** el tope
  sube a 1 USD al día hasta vaciar la cola (9.435 ofertas, unos 7 días); cambiado por Mar en «Ajustes» ese día. **D-231:** se
  queda en 1 USD al día (30 USD al mes); ya no baja a 0,50.
- [x] T32 — 🛑 Lote B de pruebas manuales (Mar): panel con embudo, una oferta cerrada que no se puntúa y los ajustes.
  *(3-dic: pasado B.1 a B.6. 4-dic: B.7, tarea diaria registrada. 5-dic: B.8, dos pasadas terminadas en su registro.)*

### C · Fuentes nuevas, navegador y muestras (rama `ingesta-c`; RF-14.23 a 14.27)
- [ ] T33 — Michael Page (sin «Nombre del consultor»), Adecco (fuera si la ficha pide captcha) y Gi Group (respetando
  sus `Disallow`; si `AIBOT` cuenta como agente de IA lo dice la calificación). 🛑 Si alguna no se deja leer, Mar la
  abre en su navegador (D-148, D-154).
  - **Hecho (1-dic):** Michael Page y Adecco, inactivas y sin calificar. **Gi Group, pendiente (D-188):** su `robots.txt`
    (`es.gigroup.com`) veta todo a `Scrapy` y a `AIBOT`, y Horma lee con Scrapy. No se descarta: falta una vía
    permitida (permiso por escrito u otra que ofrezcan), sin cambiar de nombre ni de herramienta para saltar el veto.
    Mar les escribió por su formulario el 4-dic pidiendo la URL de su feed o permiso escrito (D-198).
- [x] T34 — Sanidad por plataformas ya leídas (Amavir, Grifols, Hospiten, Cofares, CUN), Telefónica y CaixaBank
  (SuccessFactors), Lever, Ashby, Manfred y la lista de tablones LastRound.
  - **Hecho (1-dic):** Telefónica y CaixaBank, inactivas y sin calificar. El CSS que nombra `.g-recaptcha` ya no
    cuenta como captcha (habría dejado CaixaBank «no apta»). Faltaban sanidad, Lever, Ashby, Manfred y LastRound.
  - **Resto (1-dic; `tests/test_s14_t34_t35_resto.py`):** Grifols, Hospiten y Cofares (SuccessFactors; si el listado no
    dice el lugar, lo dice la ficha); Amavir y la Clínica Universidad de Navarra, en la lista de Teamtailor; Lever
    (2.113 tablones) y Ashby (2.856), con la lista de LastRound (CC BY 4.0); Manfred, desde los datos de su página y sin
    la sección del equipo (RT-19). Nuevas, inactivas y sin calificar.
  - **Antes de activar Lever o Ashby:** la lista no dice el país y una pasada (20 min) no la recorre; la vuelta entera
    son varias pasadas y sus ofertas caducarían entre medias (RF-14.20). Falta reducirla a los tablones con España.
    Hecho el 5-dic («Cambios pequeños», D-200).
- [x] T35 — Empleo público, etiquetado aparte: BOE (API), Andalucía (API, CC BY 4.0), sede de Madrid y BOA (D-141).
  - **Hecho (1-dic):** BOE (convocatorias de plazas de la sección II.B, 30 días) y Andalucía («En curso»),
    migración 0038, `tests/test_s14_t33_t35_fuentes.py`. La sede de Madrid responde 403 a su `robots.txt`: fuera.
    Faltaba el BOA.
  - **BOA (1-dic):** dato abierto; solo el título de cada convocatoria de los últimos 30 días y su enlace, sin el campo
    `Texto`. Inactiva.
  - **5-dic (D-226 y D-227):** Andalucía (CC BY 4.0, en el catálogo de la Junta) y BOE (licencia tipo de su aviso
    legal; atribución con su cita literal) pasan a dato abierto con licencia (D-104), como BOA. **BOA y BOE, activadas;**
    el BOE lee el texto completo por la URL que da su API abierta, aunque su `robots.txt` la vete a los buscadores.
    **Andalucía, sin activar** hasta que se vacíe la cola de análisis. Tope total de 5 USD para analizar las tres.
- [ ] T36 — Muestras de extracto, por código y sin modelo (RF-14.26): SpainJobs.io y Jobgether (condiciones, origen,
  España, nuevas; D-145), Adzuna (mientras dure su prueba de 14 días) y Jooble. 🛑 Mar decide
  con el informe cuáles se activan. *(D-228)* El informe cuenta, por empresa, las ofertas de las fuentes a permiso
  (Adecco, Imán, Michael Page, Eurofirms, Grupo Crit, Santander y la segunda tanda).
  - 8-dic, 0 USD (informe en `Extra Horma jobs/muestras-extracto`): **Jobgether**, su API para agentes topa en 250 ofertas por consulta, sin
    descripción, remotas y de mundo (85 con España; 3 ya estaban): no se activa como fuente grande. **SpainJobs.io**, 403 con desafío de
    Cloudflare: no se lee (sin eludir captchas). Adzuna y Jooble, sin muestra: faltan sus claves (cuentas de Mar). Decide Mar.
- [x] T37 — Imagen `ingestor-navegador` y `navegador.py` (RF-14.24). Una línea aquí: por qué Scrapy no basta en esas webs.
  - **Test:** con una página guardada, se usa el JSON de la página y no se abre el navegador; un captcha para la fuente.
  - **Hecha (código y test, 1-dic; imagen, 5-dic; `tests/test_s14_t37_navegador.py`):** la imagen pesa 2,54 GB y
    Chromium pinta una página local, sin red. Faltan el conector de cada web y pasar de página, tras probarlas (T38). Las fuentes `navegador` las atiende solo `ingestor-navegador`, de una en una. Supuesto: «sin modo
    oculto» es sin disfraces (Chromium va sin ventana).
- [x] T38 — 🛑 OK a la prueba (0 USD; mide minutos y memoria): SAE y Castilla-La Mancha por Playwright, nunca por su
  API interna (D-157).
  - **Hecha (5-dic, 0 USD; OK de Mar al recorrido del listado, D-243),** con 10 s entre páginas, sin guardar nada en
    la base y sin 403 ni captcha. Se leyó la página pintada; la propia web llama a su API interna, Horma no.

    | | SAE | Castilla-La Mancha |
    |---|---|---|
    | Ofertas (páginas de 10) | 632 (64), 181 con «Empleo público» | 277 (28) |
    | Filas repetidas al recorrerlas | 13 | 1 |
    | Listado entero | 11,6 min | 5 min |
    | Memoria máxima del contenedor | 407 MB | 479 MB |
    | `robots.txt` | 404 | no tiene (devuelve la aplicación) |
    | Ficha (5 de 5, sin correos ni teléfonos) | `detalle-oferta?ofertaId=…` | `oferta-publica/detalle;id=…` |

    Carga inicial de las fichas, a ~15 s cada una [E]: SAE ~2,7 h y Castilla-La Mancha ~1,2 h. Las filas del listado
    no enlazan: la URL de cada ficha sale al pulsarla. `renderizar` aún no pulsa ni pasa de página.
- [x] Conectores de SAE y Castilla-La Mancha (D-157 y D-244; 5-dic; `tests/test_s14_pintadas_sae_clm.py`, migración
  0043; la tarea diaria levanta también `ingestor-navegador`): `sae` y `clm` pasan de página, abren solo las filas nuevas (recordadas por su texto, porque no enlazan) y
  leen la página pintada; 10 s antes de cada clic; ante un 403 o un captcha, paran. SAE carga cada página por su URL
  (su pestaña se colgaba tras diez idas y vueltas) y retoma donde se cortó. Las pasadas de navegador duran hasta 120 min (el subproceso, 125; la API las da por muertas a los 130; las demás, 20, 25 y 30; D-245). Calificadas aptas (0,101 USD). Probados
  en real sin guardar: ~30 s por ficha, así que la carga inicial es ~5 h (SAE) y ~2,3 h (Castilla-La Mancha), no 2,7
  y 1,2 h. Fuentes `sae` y `castilla-la-mancha`, inactivas.
- [ ] T39 — 🛑 OK al gasto (0-1 USD): ScrapingBee y Apify con la misma muestra en SAE y Castilla-La Mancha; se queda la
  más estable (D-139). Firecrawl entra como tercer candidato (D-197): créditos gratis, siempre con `proxy: "basic"`
  escrito y solo tras pasar `Robots` de Horma; la cuenta la crea Mar.
  - **29-dic (D-439):** ScrapingBee, aplazado. Mar: «Aplazarlo».
- [x] T40 — `apify.py` (RF-14.25): conector fijado por nombre, tope de resultados y de coste, solo lo nuevo; un bloqueo
  para la fuente. *(F15, 7.2; D-249)* Búsqueda por provincia y «últimas 24 h» (los conectores dan 1.000 por ejecución
  como máximo); aviso si una ejecución devuelve el máximo justo; cierre a los 30 días sin verse.
  - **Test:** con Apify simulado, el tope corta la ejecución; un aviso de bloqueo deja la fuente parada.
  - **Hecha (6-dic; `tests/test_s14_t40_apify.py`, 0 USD):** `conector = apify`, una ejecución por lugar (lista en
    `config/apify/<fuente>.json`), `maxItems` y `maxTotalChargeUsd` en cada una, tope estimado de la pasada, aviso
    `llenas` en el embudo y token por `variable_clave`. Un error con captcha o bloqueo, o un 403, para la fuente; un
    402 (sin saldo) falla la pasada sin marcarla no apta. Solo `api.apify.com/v2/acts/<usuario>~<conector>/run-sync-
    get-dataset-items`. En el servidor, las fuentes `via = apify` valen 30 días y cierran a los 30 sin verse
    (`test_s14_t20_servidor.py`). Aún sin fuente sembrada ni activa (T41 a T42).
- [x] T41 — 🛑 OK al gasto (~0,5 USD): muestra de LinkedIn e Indeed, 1.000 ofertas cada una (D-140). Informe: nuevas
  frente a lo que ya hay, repetidas y, por empresa, las de las fuentes a permiso (D-228). 🛑 Mar decide si se activan:
  son el primer tramo de los grandes (D-230); se analiza todo lo nuevo de España, sin repetidas (D-229).
  - **Hecha (6-dic; `scripts/muestra_apify.py`; 0,59 USD de Apify, 0 USD de modelo; informes en `Extra Horma jobs/
    muestras-apify`):** 10 provincias × 100, sin palabra clave, leídas en seco (nada entra en el catálogo).
    LinkedIn: 1.000 leídas, 950 de España, 722 nuevas, 5 ya estaban, 101 repetidas entre sí y 122 sin poder comparar;
    0,40 USD y 24 min. Indeed: 1.000 de España, 749 nuevas, 20 ya estaban, 6 repetidas entre sí y 225 sin poder
    comparar; 0,08 USD y 1 min. Las diez ejecuciones de cada una llegaron al máximo (hay más). De fuentes a permiso:
    LinkedIn, Michael Page 7, Grupo Crit 2 y Lidl 1; Indeed, Imán 11 y Lidl 9. Sin activar ninguna.
  - **11-dic (D-348):** Jooble ya: Mar pide la clave y sus condiciones comerciales por escrito (su web no da el límite de peticiones). Adzuna, después,
    cuando haya muestra lista (14 días de prueba; licencia escrita para uso comercial). Jobgether y SpainJobs.io, descartadas.
- [ ] T42 — 🛑 OK al gasto (~3 USD; Mar fijó un tope de 5 USD entre T41 y T42): muestra de InfoJobs con dos conectores y las mismas búsquedas (D-147); se queda el
  más estable y el otro, de reserva. El informe cuenta, por empresa, las ofertas de las fuentes a permiso (D-228).
  InfoJobs se activa con ingresos o si la muestra dice que aporta muchas ofertas nuevas (D-230).
  - **Decisión de Mar (6-dic): `infojobs-b` se mide en el paso 5b**, con el límite mensual de Apify renovado; T42 sigue abierta hasta entonces.
  - **11-dic (D-346 y D-347):** se mide ya en el ciclo del 15-dic, con ~3 USD de los 5 del plan Free (D.5 de la 013 y su reserva de ~0,5 USD, primero).
    Free para medir; Starter, solo si la medida lo pide. Indeed y LinkedIn, con D-255.
  - **A medias (6-dic; tope de 5 USD para T41 y T42; llevo ~1,2 USD):** `infojobs-a` (`shahidirfan~infojobs-scraper`),
    6 provincias × 100 pedidas: **162 ofertas** (unas 27 por búsqueda; ninguna ejecución llegó al máximo), 160 nuevas,
    2 repetidas entre sí, todas con texto, empresa, fecha y municipio; 0,11 USD y 1 min. Una de Imán. **Falta
    `infojobs-b` (`easyapi~infojobs-job-scraper`):** tres intentos sueltos (con `maxTotalChargeUsd` de 0,15 abortó; sin
    proxy devolvió `[]`; con `useApifyProxy` falló con `ERR_NETWORK_CHANGED`) costaron 0,36 USD y 0 ofertas (cobra
    ~0,18 por arrancar, no 0,09; usa un navegador con `rebrowser-puppeteer`). Después, la cuenta de Apify (plan gratuito)
    se quedó sin uso mensual (5,13 USD gastados; le quedaban 0,03 USD) y responde 402: **no se puede medir hasta subir el
    límite de la cuenta o usar otra.** `scripts/muestra_apify.py` ya lo lleva (`leer infojobs-b 100 6 2.5`).
  - **29-dic (salida de la coordinadora, D-347; tope 2,5 USD): `infojobs-b`, medido en una sola provincia (Madrid):
    0 ofertas.** La ejecución termina «bien», pero su registro dice que InfoJobs le puso un captcha («¿Eres humano o
    un robot?»). Se para: ni reintento, ni las otras cinco, ni saltarlo (RF-14.26, D-137). Costó 0,0104 USD (ciclo del
    15-dic al 14-ene: de 0,0043 a 0,0146 de 5). El conector no se entera del bloqueo: devuelve una lista vacía, sin
    motivo. No se ha activado nada ni entrado en el catálogo.
  - **29-dic (D-444): Mar quiere conector de reserva; `easyapi`, descartado.** Tienda de Apify mirada sin ejecutar nada
    (ninguno pide cuenta ni cookies; el «éxito» de la tienda no dice si InfoJobs puso un captcha). Recomendado:
    `memo23~infojobs-scraper` (195 usuarios, 86 en 30 días; 4.521 ejecuciones; 30 días, 2.551 de 2.554; cambiado el
    7-dic; texto, empresa, ciudad, provincia y fecha; 0,001 USD de arranque y 0,0008 por oferta, con un extra de 0,001
    en algunos datos). Segundo: `solidcode~infojobs-net-scraper` (20 usuarios; 230 de 272; cambiado el 24-dic; 0,00108
    por oferta y 0,0006 con detalle). `igolaizola` es el más usado (401; 0,001), pero sus ejemplos no traen el texto.
    Prueba de una provincia con 100 ofertas: 0,08 a 0,18 USD con memo23. Antes del OK de Mar no se corrió.
  - **29-dic (D-446, tope 0,20 USD): `memo23`, medido en Madrid, una sola ejecución, sin activar ni entrar en el
    catálogo.** 100 ofertas en 12 s, las 100 con texto, empresa, fecha, ciudad y provincia; texto de 166 a 4.000
    caracteres (mediana, 1.648; 5 con menos de 400 y 4 justo en 4.000, quizá cortadas). 75 publicadas en diciembre, 52
    el 28 o el 29; la más antigua, de junio. 0 repetidas con `infojobs-a` (del 6-dic), ni por código ni por puesto y
    empresa. Sin captcha. Coste 0,0811 USD (ciclo: de 0,0157 a 0,0968 de 5). **Aviso antes de usarlo:** su ficha se
    contradice sobre el proxy (el campo `proxy` dice que ya pasa todo por un proxy residencial propio; el README, que
    va directo). Horma no pidió ninguno (`useApifyProxy: false`) y el registro no dice cuál usó. Si es residencial,
    choca con «sin eludir protecciones» en la ingesta: lo decide Mar antes de activarlo. Los datos, fuera del repo.
  - **29-dic, proxy, mirado sin ejecutar:** sigue sin aclarar. La definición de entrada (build 0.0.88) dice que usa un
    proxy residencial propio; el README, que va directo. El registro y el consumo de la ejecución no lo muestran (cobra
    por resultado). El registro dice además que lee con `impit`, una librería que imita a un navegador. Solo lo puede
    confirmar su autor. No se le escribe: se decide al abrir InfoJobs (D-447; borrador, en las aclaraciones).
- [x] T71 — **Prioritaria: va antes de abrir Indeed o LinkedIn** (RF-14.25; hallazgo de la medida de `infojobs-b`,
  29-dic; el OK de Mar a anotarla, por la coordinadora). El conector de Apify repetía hasta tres veces una ejecución de
  pago ante un 429, un 503 o un corte por tiempo, y daba por buena una lista vacía. Ahora no repite
  (`reintentos_max = 0`). Lista vacía (regla de la coordinadora, 29-dic: la ventana es incremental): si todos los
  lugares leídos salen vacíos, error «posible bloqueo», sin marcar la fuente como no apta; si solo algunos, la pasada
  vale y se anotan (`vacias` en el embudo); con los tres primeros vacíos, no se piden más. Se ve en el panel; el correo
  llega si se pausa por tres errores seguidos.
  `tests/test_s14_t40_apify.py`.
- [ ] T43 — 🛑 Mar crea las cuentas de prueba de Fantastic.jobs (antes, sus condiciones por escrito) y Hirebase; muestra
  gratis de cada una (D-151). Comprar es decisión de Mar, con ingresos o si la muestra lo justifica (D-230).
  - **11-dic (D-349):** las dos, a prueba, cuando haya muestra: a Fantastic.jobs, sus condiciones por escrito antes; Hirebase, la gratuita.
    Al comprar, mirar que Hirebase no deja revender.
- [x] T44 — 🛑 Lote C de pruebas manuales (Mar). **Hecha el 9-dic.** C.3 y C.4 eran filas mal escritas del plan; CLM, fallo, en su línea nueva (cambios pequeños).
  *(8-dic: lote escrito, C.1 a C.7; solo lectura, sin gasto.)*

### D · Vigía, canales que no son webs y «Buscar por lugar» (rama `ingesta-d`; RF-14.28 a 14.34)
- [x] T45 — Vigía, salud por código (RF-14.28): ceros, caídas, campos por debajo del 90 %, 403, cambios de
  `robots.txt` y de condiciones, estado y precio de los conectores de Apify. Murcia, cada día (captcha).
  - **Test:** un `robots.txt` que pasa a vetar a `ClaudeBot` sale en el informe y para la fuente.
  - Hecho el 7-dic (`tests/test_s14_t45_vigia.py`, 0 USD, sin migración): `horma/ingesta/vigia.py` (red) y
    `horma/web/services/vigia.py` (informe en `informes_vigia`, uno al día; las huellas se comparan con las del día
    anterior). Con licencia abierta, un veto de `robots.txt` se anota y no para la fuente (RF-14.16c); sin servidor,
    no hay cambio ni parada. Campos: los que traen menos del 90 % de las ofertas vistas en 7 días (con 20 o más);
    «nuevo» si ayer estaba bien. Sin alertas nuevas (el tipo exigiría migración): el informe y el estado de la fuente.
    El worker lo dispara cada hora y solo actúa una vez al día; en el servidor (018, D-264), igual.
    **El informe aún no sale en el panel** (RF-14.30): entra con T46.
  - 8-dic (5b; `tests/test_s14_t45_vigia.py`, sin gasto): el informe lleva también `sin_pasada_fuentes`: cada fuente activa con más de 26 h
    (o su cadencia + 2 h) sin pasada completa. Un corte de la propia fuente (429 con `Retry-After`, 5xx, `robots.txt`) no cuenta;
    un cuelgue o un fallo nuestro, sí (D-280). `sin_pasada` global se mantiene.
  - 7-dic (fallo; `tests/test_s14_t45_vigia.py`): el informe lleva `sin_pasada`, las horas desde la última pasada
    completa, con aviso a partir de 26. El 7-dic el PC dormido tumbó la pasada de las 10:00 sin dejar rastro
    (Windows no lanzó la tarea al despertar). Supuesto: sin ninguna pasada todavía, no se avisa.
- [ ] T46 — Vigía, candidatas (RF-14.29 y 14.30): semillas (Excel de SIGETT que baja Mar, D-158; fichero de Workable;
  listas de SpainJobs.io y Jobgether; `canaldeempleo.es` y epreselec, D-155; SERMAS y Sacyl, D-159; los
  boletines, D-150, en cuanto esté T47); hasta 10
  calificaciones al día con tope de 0,30 USD; informe en el panel; no activa nada.
  - **11-dic (D-350):** se enciende con las semillas de SIGETT y T47; hasta entonces, apagado.
  - **Test:** con 25 candidatas, califica 10; al llegar al tope, para; ninguna fuente se activa sola.
  - 8-dic, código y tests sin gasto (`tests/test_s14_t46_candidatas.py`, sin migración): `config/candidatas.json` (solo URLs ya citadas en las
    decisiones: canaldeempleo y epreselec, D-155; oficina virtual de Madrid, D-159), `vigia_candidatas.calificar_hoy`: quita los dominios con
    calificación, pide hasta 10 al día y para cuando las tareas `calificar_fuente` del día suman el tope (`tope_vigia_usd`, 0,30 USD); el informe
    lleva `candidatas` (nuevas, calificadas, pendientes, tope). **Apagado de fábrica** (`VIGIA_CANDIDATAS=false`): no pide nada con modelo hasta el OK de Mar. **Pantalla:** el informe sale en `/ingesta` («Informe del vigía»; `resumen` lleva `vigia`; escrita el 8-dic; comprobada el 8-dic a 1280 y 390 px, en claro y en oscuro, con datos inventados: `admin-ingesta-vigia` en `tests/capturas.js`). **Pendiente:** las semillas con lista propia: SIGETT (hace falta un lector de .xls,
    dependencia nueva), SERMAS y Sacyl (falta una página concreta), Workable y Jobgether/SpainJobs (T36: no valen), boletines (T47).
    *Supuesto (D-262):* sin tabla de candidatas: lo ya calificado sale solo de la lista, así que la pendiente de hoy es la de mañana.
  - 28-dic: el Excel de SIGETT (239 ETT) trae autorización, NIF, razón social y comunidad, **sin webs**: no da
    candidatas sin buscar la web de cada una (búsqueda web, D-196, con gasto). No se añade el lector de `.xls`.
    *Recomiendo* usar esta lista en la prueba de búsqueda (~0,40 USD) y dejar el vigía apagado hasta entonces.
    *29-dic (D-438):* gasto de la prueba de búsqueda, aprobado. **Medida y descartada** (3 aptas nuevas en 20 búsquedas, 0,272 USD; ver la prueba más abajo): la lista de SIGETT no
    pasa a candidatas y el vigía sigue sin búsqueda web.
- [ ] T47 — Boletines del buzón del robot (D-150), solo con ofertas de
  fuentes aptas y sin quién publica. El buzón es `robot@hormajobs.com`, por la recepción de SES de la 011 (D-381; sin
  IMAP): va detrás de su bloque G. El `User-Agent` ya lleva esa dirección (28-dic;
  `horma/ingesta/scrapy_base.py` y `horma/tools/sigue_abierta.py`).
  - **Test:** una oferta de un boletín cuya fuente original no es apta no entra; el nombre de quien publica no se guarda.
  - **Telegram, fuera (D-437, 29-dic; Mar: «Quitar Telegram»):** prohíbe extraer y agregar datos de su plataforma y
    usarlos con IA (`telegram.org/tos` y `/tos/content-licensing`; su `robots.txt` responde 404). La tarea queda en
    los boletines, que van tras el bloque G de la 011. Sin construir.
  - **29-dic, aplazada, sin construir:** de los cinco boletines públicos leídos (solo sus webs; sin suscribirse), ninguno
    sirve. El del Punto de Acceso General pide solo el correo, pero trae un enlace a un PDF de convocatorias, sin
    licencia de reutilización, y está suspendido por una incidencia técnica. Amigos de Galicia pide nombre y prohíbe
    robots y copiar; EmpleoCerca prohíbe scripts y copiar; el de Castilla y León ya se lee como dato abierto (T27); y el
    dominio de Aquitrabajos no resuelve. Ofertas nuevas esperadas, casi ninguna. Los boletines quedan solo como pista del
    vigía y D-150 sigue en pie si aparece uno bueno.
- [x] T48 — «Buscar por lugar» (RF-14.31 a 14.34): campo «Lugares» en «Qué buscas», reconocimiento con la tabla del INE
  y comarcas donde haya lista oficial abierta, opciones ante lo ambiguo y filtro en recomendación y Ofertas. Comprobado
  a 1280 y 390 px, en claro y en oscuro.
  - **Test:** «Madrid, Toledo, remoto» casa con cualquiera de los tres; «Santiago» propone opciones; una comarca sin
    lista sale «no reconocida».
  - Construida el 1-dic y fusionada el 2-dic (PR #59). Comarcas (D-186, 1-dic): solo **Cataluña** tiene lista
    oficial abierta con municipios y licencia de reutilización (Generalitat, «Llicència oberta d'ús d'informació»:
    cita de la fuente y de la fecha de actualización): 43 comarcas y 947 municipios en `horma/assets/ine/comarcas.csv`,
    generado con `scripts/generar_comarcas.py`; las demás salen «no reconocidas». Descartadas: Euskadi (comarcas
    turísticas que se solapan, sin código INE), Aragón (CC BY 4.0, pero el CSV no se pudo leer; pendiente) y el resto
    (sin lista abierta con municipios). Comprobado a 1280 y 390 px, en claro y oscuro (puerto 8012, base de tests).
    El 2-dic, sobre `main` con el PR #58 dentro: `horma/tools/lugar.py` se fusionó sin conflicto; ruff, import-linter y
    2280 tests, en verde. El bloque «Lugares», comprobado otra vez a 1280 y 390 px, en claro y en oscuro, con las opciones
    de igual tamaño y los «Quitar» separados (este espaciado afecta también a «Términos excluidos», sin capturar). Falta
    la prueba manual (T49).
- [x] T49 — 🛑 Lote D de pruebas manuales (Mar).
  *(3-dic: pasado; los cambios que salieron de las pruebas, D-190 a D-193, comprobados también.)*

### E · Regla de calificación de D-228 (fusionada, PR #69; RF-1.7 de la spec 001, RF-14.16b, 14.16c y 14.35)
Cuatro resultados, iguales para fuentes activas y nuevas: no apta, a permiso, sin copiar y apta. Sonnet construye.
- [x] T51 — `auditor_fuentes`, prompt y esquema (RF-1.7): campo nuevo `limita_uso` (limita el uso a personal, privado
  o no comercial, o prohíbe extraer o reutilizar los contenidos); `permite_uso_automatizado` es falso también ante la
  «minería de datos»; `prohibe_copiar` queda solo para copiar o reproducir. El flujo `calificar_fuente` decide los
  cuatro resultados por código; columna nueva en `calificaciones_fuente`.
  - **Test:** cada combinación da su resultado: minería de datos → no apta; «no comercial» → a permiso; solo «prohibido
    reproducir» → sin copiar; nada → apta.
  *(5-dic: `tests/test_s14_t51_cuatro_resultados.py`; columna `limita_uso`, migración 0040.)*
- [x] T52 — 🛑 OK al gasto (~0,08 USD): set `fuentes` de 8 a 12 portales inventados: «solo para uso no comercial»,
  «solo para uso personal y privado» y «prohibido extraer o reutilizar los contenidos» (a permiso), y «prohibida la
  minería de datos» (no apta); el caso 07 (prohíbe copiar) pasa a «sin copiar». Umbral de siempre (0,9).
  *(5-dic: 12 de 12 casos, todos los campos a 1,00; 0,092 USD.)*
- [x] T53 — «Sin copiar» (RF-14.16b): análisis con el texto entero; al terminar, se borran el texto y el extracto y queda
  la huella; las ofertas ya guardadas de esas fuentes, igual (las que esperan análisis, al analizarse). Sale el ajuste
  `texto_si_prohiben_copiar` y su línea de «Ajustes».
  - **Test:** tras el análisis, la oferta no guarda texto ni extracto; el `matcher` la puntúa con su análisis; un
    cambio en la web se detecta por la huella; la ficha enseña «Léela en la web de <empresa>».
  *(5-dic: `tests/test_s14_t53_sin_copiar.py`; migración 0041. Las ya guardadas se limpian al calificar y al cerrar
  cada pasada.)*
- [x] T54 — «A permiso» y «Anotar permiso» (RF-14.16c y 14.35): estado nuevo en el panel, «Activar» bloqueado con
  «Necesita un «sí» escrito o su feed», y el «sí» anotado (fecha, quién y qué cubre) en la tarjeta. «Anotar permiso»
  es el formulario del panel para la calificación manual que ya existe (`POST /api/fuentes/calificaciones/manual`,
  D-225), con «qué cubre» añadido; no una ruta nueva. Comprobado a 1280 y 390 px, en claro y en oscuro.
  - **Test:** una fuente a permiso no se activa (409) y se ve como «a permiso»; con el «sí» anotado se activa y guarda
    el texto entero; una fuente activa que pasa a «a permiso» se desactiva y sus ofertas salen del catálogo.
  *(5-dic: `tests/test_s14_t54_a_permiso.py`; migración 0042, con los tres «sí» anteriores como «no cubre» (D-236).
  Panel comprobado a 1280 y 390 px, en claro y en oscuro, sirviendo los ficheros del repo con datos inventados; con
  `capturas.js`, al reconstruir en T55.)*
- [x] T55 — 🛑 OK al gasto (~0,45 USD de recalificar y hasta ~1,6 de reanalizar las «sin copiar»; dado el 5-dic): recalificar con la regla nueva las activas (Santander, Vithas, Sanofi, Roche,
  Teamtailor, Workable, McDonald's y Greenhouse; Himalayas, Arbeitnow y Jobicy, si no tienen calificación) y las dudosas
  (Michael Page, Grupo Crit, Lidl, Grifols, Hospiten, Cofares, Imán, Eurofirms, BBVA, Novartis y Ananda). Esperado:
  Santander y las dudosas, a permiso; Vithas, Sanofi, Roche y Teamtailor, sin copiar. Adecco (condiciones pintadas con
  JavaScript) y Meliá (403) no cambian: siguen sin poder activarse.
  *(5-dic: hecha, 0,379 USD; no todo salió como se esperaba. A permiso: Santander, Michael Page, Grupo Crit, Grifols,
  Hospiten, Cofares, Ananda y también Vithas, Sanofi, Roche y Teamtailor (se esperaba «sin copiar»): desactivadas y
  2.369 ofertas borradas; Vithas, Sanofi y Roche se quedan así (D-238). Lidl, sin copiar, sin activar (D-239). Imán y Eurofirms, pendientes de revisar
  (sin condiciones); BBVA y Novartis, error al descargar. Workable, McDonald's y Greenhouse, aptas. Nada que
  reanalizar. Después, D-237: Teamtailor, «sin copiar» a mano y reactivada. `capturas.js` pasado, con `admin-ingesta-permiso` a 1280 y 390 px, claro y oscuro.)*
- [x] T56 — 🛑 Lote E de pruebas manuales (Mar): una fuente a permiso, «Anotar permiso» y una oferta «sin copiar».
  *(5-dic: E.1 a E.3, bien. 6-dic: E.4, bien con una oferta de Teamtailor (CONVOTIS Iberia): marca «Sin texto completo», «Léela en la web de <empresa>» con enlace y ningún texto ni extracto. Hecha con los puestos de la usuaria vaciados un rato, ya restaurados.)*

### I · Datos de la oferta (rama `ingesta-datos`; RF-14.36 a 14.43; D-324, paso 5b)
- [x] T57 — Migración: `ofertas.jornada`; la jornada sale de `tipo_contrato` (ofertas y preferencias guardadas).
  - **Test:** una oferta con `media_jornada` como contrato queda con jornada `parcial` y sin contrato; el CHECK no admite
    `jornada_completa` como contrato; unas preferencias con `jornada_completa` pasan a `jornadas`.
- [x] T58 — Mapa de datos por fuente (`ingesta/datos_oferta.py`) y cada conector activo le pasa sus campos (RF-14.37).
  - **Test:** por fuente activa, su fixture da los tres datos del plan; un valor fuera del mapa da vacío; «Contract» da
    freelance en Himalayas y vacío en Jobicy. Las fuentes «por probar», cada una con una respuesta real como fixture al
    activarse; si el campo no llega, se quita del mapa.
  *(23-dic: SAE, Castilla-La Mancha y las fuentes con `JobPosting` siguen sin mapa: falta una respuesta real de cada
  una. Workable lee `jobtype` y `remote`, los campos que trae su fichero.)*
- [x] T59 — Guardar: la fuente gana y el analizador rellena lo vacío; actualizar datos sin reanalizar; `con_origen`
  (RF-14.38, RF-14.39).
  - **Test:** con contrato de la fuente y otro en el texto, queda el de la fuente; sin dato de la fuente, el del
    analizador; una reentrega con la jornada cambiada no encola análisis; `con_origen` no descarta el dato de la fuente.
  *(23-dic, para T60 a T63: `jornada` está en `ofertas`, `preferencias.jornadas` y `NormalizacionOferta`; hoy el
  analizador no la da y sale solo del texto de `contrato`. T60: campo `jornada` en `OfertaExtraida` y el prompt;
  `con_origen` ya admite `de_fuente` y `para_procesar` tendrá que pasarle la jornada. T61: faltan las dos casillas
  «solo las que lo dicen» (sin columna aún; se pueden sumar a la 0068 mientras no esté fusionada), el filtro por
  `jornadas` en `buscar_ofertas`, la línea en `evaluar_condiciones` y «Jornada» en el catálogo de
  `routers/preferencias.py`.)*
- [x] T60 — 🛑 `analizador-oferta` con la jornada aparte y el set `ofertas` con los casos nuevos (RF-14.40). Gasto: ~0,1-0,2
  USD (sobre del bloque, 0,3 USD).
  - **Test:** el set, con el modelo real, en su umbral (campos ≥ 0,90) y los casos nuevos en verde; con el simulado, el
    esquema nuevo.
  *(23-dic: set `ofertas`, 37 de 37, `jornada` 1,00 y el resto ≥ 0,95; 0,06 USD en dos pasadas.)*
- [x] T61 — «Qué buscas»: «Jornada» y «Solo las que lo dicen», y la línea de condiciones (RF-14.41, RF-14.42).
  - **Test:** con la casilla apagada, una oferta sin jornada pasa; encendida, no; «Media jornada» no esconde una
    «indefinido, parcial»; la línea dice «No dice la jornada»; la regla del envío copia los filtros nuevos; capturas a
    1280 y 390 px, en claro y en oscuro.
- [x] T62 — Panel: los tres datos por fuente, con su origen (RF-14.43).
  - **Test:** con datos inventados, el panel da por fuente el porcentaje con dato y cuánto viene de la fuente.
- [x] T64 — Himalayas lee solo las ofertas que admiten España, con su buscador público y sin clave (~366 peticiones
  en vez de ~1.000; Mar, 23-dic). El lector genérico pagina por número de página; va en la 0068.
  - **Test:** pide `country=ES` y `page` hasta una vacía; la 0068 cambia la fuente y borra su cursor anterior.
- [x] T63 — Primera pasada completa con datos, en el servidor (0 USD), y medida antes y después en el panel (hoy, 69 % sin
  contrato y 80 % sin modalidad en las analizadas; F22). Va al lote del paso 5b.
  *(24-dic, 26.329 analizadas abiertas: sin contrato 67,8 %, sin jornada 89,3 % y sin modalidad 63,1 %; 0 USD.)*

### J · Lector de enlaces propio (rama `lector-enlaces`; RF-14.44 a 14.48; D-295)
- [x] T65 — Medida con enlaces reales, sin gasto ([aclaraciones](./clarifications.md), bloque J; 28-dic).
- [x] T66 — Descarga segura: saltos validados, conexión a la IP validada, tope de tamaño y plazo (RF-14.46;
  `tests/test_s14_t66_descarga_segura.py`).
- [x] T67 — `robots.txt` en un solo sitio para la ingesta y el lector (RF-14.45; `tests/test_s14_t67_robots.py`).
- [x] T68 — Capas 1 a 3 y sus guardas (RF-14.44, 14.45 y 14.47; `tests/test_s14_t68_lector_enlaces.py`).
- [x] T69 — El trabajo `leer_url` usa el lector, con Apify de respaldo y la capa en el log (RF-14.44 y 14.48;
  `tests/test_s14_t69_lector_worker.py`).
  *(28-dic: probado con los enlaces reales, sin Apify: lee solo las 23 de las 27 ofertas vivas previstas y rechaza
  las caducadas. En el servidor, sin comprobar. No detecta un listado sin número en su dirección, como tampoco hoy.)*
- [x] T70 — 🛑 Preguntas a Mar, contestadas el 29-dic (D-434):
  1. **Cuando la web dice que no,** la sigue leyendo Apify, como hoy, solo para el enlace que pega el usuario.
     Excepción nueva en la constitución, con el texto que aprobó; riesgo legal asumido por Mar. Sin cambios de
     código: ya era así.
  2. **Aviso de «Añadir oferta»:** «Horma lee la página; si no puede, envía la dirección a un servicio externo.»
     (RF-14.49). La segunda frase, la de los portales, se queda.

### Puerta
- [x] T50 — 🛑 Puerta del paso 5 (Mar; firmada el 16-dic): 7 días seguidos con pasada completa, 5.000 vigentes de España de empleo
  privado y analizadas, cerrada retirada sin gastar, RT-15 a RT-19 en la CI y ningún día por encima de los topes.
  *(Día 1, el 9-dic: cuentan todas las activas menos Himalayas (429; su semana acaba el 16, D-280). SAE cerró `completa`
  a las 19:12 (ejecución 490), antes de apagar el PC. Jobicy cuenta por D-304 y BOE por D-303.)*
  *(Día 2, el 10-dic: completas las 24 de Greenhouse, Jobicy, las 9 de las 11:35 (540 a 548), Teamtailor (550),
  McDonald's (551) y Castilla-La Mancha (553). BOE, 545: 20 sin entregar por el lote rechazado; arreglado y reconstruido,
  se relee el 11-dic desde las 11:39. Himalayas, no completa (429, pide esperar 38226 s; 552 cortada, 555 error): cuenta
  por la excepción de D-280 si el 11-dic retoma desde el cursor. SAE, no completa: a las 18:49 saempleo.es
  devolvió una respuesta vacía (563); relanzada a las 19:28 (orden de Mar; 565 a 570 hechas) y a las 20:26 la página no
  respondió en 60 s (595). Corte de la fuente: contaría por D-280 solo si la pasada siguiente retoma.)*
  *(Día 3, el 11-dic: BOE, 626 completa (0 errores, 29 nuevas, con las 20 pendientes del 10-dic). Himalayas, 635: retomó su cursor y
  acabó el recorrido (11.534 recibidas, 0 nuevas; `completa` = f): cuenta por D-280. SAE, 638 a las 19:19: retomó desde su ciclo
  guardado (517 descubiertas, 331 sin cambios, 16 retiradas) y cerró `completa`, tras el error de la 595.)*
  *(Día 4, el 12-dic: **cuenta por las pasadas**. Todas las activas menos Himalayas tienen una pasada completa. SAE, 711 a las 19:02,
  tras varios tramos (704 a 710). Jobicy, 663 y 703 completas; después la 705 falló porque `jobicy.com` rechazó la
  conexión al leer su `robots.txt` (corte de la fuente, D-280). Teamtailor, 701. Himalayas, no completa: la 700 leyó lo
  nuevo (538) y la 702 la cortó un 429 (pide esperar 42989 s); cuenta por D-280 solo si la pasada del 13-dic retoma
  desde el cursor. Gasto de ingesta: 1,000048 USD con tope de 1,00 (9, 10 y 11-dic,
  por debajo): 0,00005 USD por encima del tope; si invalida el día, lo decide Mar al cerrar la puerta. Sin cambios en las fechas: día 7,
  el 15-dic; Himalayas, el 16.)*
  *(Día 5, el 13-dic: **cuenta por las pasadas salvo Himalayas, pendiente**. 38 de las 39 activas tienen una pasada
  completa. Las 24 de Greenhouse (738 a 761; las que reciben 0, sin cambios), Arbeitnow (736), BOA (767), BOE (766),
  Castilla-La Mancha (771), ECyL (764), Feina Activa (763), Infoempleo (769), Mapfre (765), McDonald's (770), Stratos
  (768) y Workable (762). SAE, 776: completa a las 18:17 (508 recibidas, 18 retiradas, 0 errores). Teamtailor: la 772 se
  cortó a los 20 min y la 774 la completó. Jobicy: 737 completa; la 775 falló a las 14:30 porque `jobicy.com` rechazó la
  conexión al leer su `robots.txt` (corte de la fuente, D-280). Himalayas, no completa: la 773 retomó desde el cursor
  (con eso cuenta el día 4) y la cortó su servidor («Server disconnected») tras 1.480 recibidas, 0 nuevas; el día 5
  cuenta por D-280 solo si la pasada del 14-dic retoma desde el cursor. Gasto de ingesta: 0,999724 USD con tope de 1,00
  (Apify, 0).)*
  *(Día 6, el 14-dic: **todas las activas menos Himalayas tienen una pasada completa** (38 de 39). El día 5 cuenta por D-280:
  la 838 de Himalayas retomó desde el cursor. Las 24 de Greenhouse (804 a 827, salvo Cloudflare, 842), Arbeitnow (802),
  BOA (833), BOE (832), Castilla-La Mancha (837), ECyL (830), Feina Activa (829), Infoempleo (835), Jobicy (803 y 843),
  Mapfre (831), McDonald's (836), Stratos (834), Teamtailor (la 839 se cortó a los 20 min y la 840 la completó) y
  Workable (841). SAE, 850: completa a las 18:04, tras seis tramos (844 a 849); 3 retiradas, 0 errores.
  Fallaron por la mañana `gh-cloudflare` (809: la descarga pasó de nuestros 30 s) y Workable (828: workable.com cortó la
  respuesta a medias); Mar mandó relanzarlas (842 y 841), las dos completas. Himalayas, no completa: la 838 recibió un 503
  y dos 429 y la cortaron nuestros 30 s; con tres errores seguidos (702, 773 y 838) quedó pausada, y por orden de Mar se
  reactivó sin lanzarla. Si su día 6 cuenta (D-280), lo decide Mar al cerrar la puerta. Gasto de ingesta: 0,999741 USD con
  tope de 1,00 (Apify, 0).)*
  *(Día 7, el 15-dic: **35 de las 39 activas tienen una pasada completa**; faltan Himalayas, Workable, `gh-coinbase` y
  Castilla-La Mancha. La pasada corrió desde las 9:08 (la tarea de las 10:00 no abrió otra: había una en marcha) y escribió
  «Pasada terminada.» a las 11:42, antes de que el SAE cerrara. SAE, 902: completa a las 17:26, tras seis tramos (896 a
  901); 462 recibidas, 7 nuevas, 0 errores. Teamtailor: la 890 se cortó y la 893 la completó. Jobicy, 853 y 895. Cortes de
  la fuente: `gh-coinbase` (860, «Server disconnected»), Castilla-La Mancha (886 y 887, la página no respondió) y
  Workable (892, `ResponseDataLossError`); sin relanzar, para no pasar el tope. Himalayas retomó su cursor (888, 889, 891 y
  894: `hecha`, 0 errores, sin completar). Cuentan por D-280 solo si la pasada del 16-dic retoma. Gasto de ingesta:
  0,999506 USD con tope de 1,00 (Apify, 0); 2.757 ofertas siguen pendientes de análisis.
  **Decisiones de Mar (15-dic, 17:52):** el día 4 vale (D-369) y el día 6 de Himalayas cuenta por D-280 (D-370).
  **Las 5.000, cumplidas: 9.919** ofertas vigentes de España, de empleo privado y analizadas. Regla (`VIGENTE` en
  `horma/tools/buscar_ofertas.py`): `cerrada_en` nula; `vigente_hasta` y `caduca_en`, nulos o futuros; no copia de otra
  vigente, procesada y recomendable (`repetida_de`); `usuaria_id` nulo, `estado = 'procesada'`, `pais = 'ES'` y fuente con
  `empleo_publico = false`. Consulta de solo lectura. La puerta se firma el 16, con Himalayas y las cuatro de D-280.)*
  *(16-dic, cierre: las cuatro de D-280 retomaron salvo Himalayas. `gh-coinbase` (936), Castilla-La Mancha (962) y Workable (963) cerraron completas. Himalayas (965) se cortó sin leer ninguna página por nuestro límite de 30 s y el programador no la relanza hasta el 17-dic: cuenta por D-370 (D-374; Mar: «Esperar y, si no, cuenta»). Docker Desktop se reinició a las 8:45 y no cortó ninguna ejecución. Gasto de ingesta del 16-dic: 0,888 USD con tope de 1,00 (Apify, 0). Las 5.000: 10.245 vigentes.)*

### Cambios pequeños
- [x] BOE: una ficha que tras la limpieza pasaba de 20.000 caracteres hacía rechazar (422) su lote entero de 20, cada
  día (10-dic, D-303; `tests/test_s14_texto_largo.py`). Llega a la Horma de Mar con el siguiente `--build` del ingestor.
- [x] La tarea «Horma ingesta diaria» abre su ventana minimizada, para no cerrarla sin querer (10-dic, pedido de Mar;
  `tests/test_s14_t14_script.py`). La ya registrada se cambia una vez en una consola de administradora.
- [x] Fallos de la carga inicial (4-dic; `tests/test_s14_ritmo_api.py`): el ingestor perdía ofertas cuando la API
  respondía 429 (60 por minuto y clave; ahora espera y repite, y en local `LIMITE_OFERTAS_POR_MINUTO=600`);
  Himalayas no pasa de offset 10000 y se pagina con `nextCursor`; cerrar la segunda pasada completa de una fuente
  daba un 500 (el recuento `sin_cambios` del embudo se leía como booleano). Himalayas pasa de cada 6 a cada 24 horas:
  tras unas 77.000 ofertas respondió 429 y pidió esperar 14 horas. La estimación del lote se quedaba corta (0,00039 USD
  por oferta frente a 0,00069 reales) y el primer día pasó el tope: recalibrada.
- [x] Antes de T31 (4-dic): la tarea diaria espera también a los lotes en camino, para que el PC no se duerma sin
  analizar, y las pasadas a la vez se ajustan con `HORMA_INGESTA_MAX_PASADAS` (4 de fábrica;
  `tests/test_s14_t14_script.py`).
- [x] El programador pedía una calificación apta del dominio también a los datos abiertos con licencia (D-104): Lanbide,
  activada, no se habría leído nunca (5-dic; `tests/test_s14_t13_programador.py`). En Docker desde el 5-dic.
- [x] Un veto de otro dominio tras una redirección ya no deja la fuente «no apta»: falla esa pasada (D-219). El 5-dic, una
  avería de Workday (`ERR_TENANT_OUTAGE`) llevó Santander a `community.workday.com` y Horma la desactivó
  (`tests/test_s14_t04_robots.py`). En Docker desde el 5-dic.
- [x] Calificación manual (D-225; 5-dic; `tests/test_s14_calificacion_manual.py`): la administradora anota una
  calificación apta con su motivo, sin modelo (`POST /api/fuentes/calificaciones/manual`, solo con su sesión). Sirve
  para el «sí» por escrito de las fuentes con permiso (D-203) y para las webs sin condiciones (Mapfre). En Docker desde el
  5-dic.
- [x] El estado de una fuente admite más de 64 KB (8-dic; `tests/test_s14_t30_arreglos.py`): el del SAE llegó a 63 KB y
  el 7-dic `PUT /api/ingesta/fuentes/sae/estado` dio 413 y dejó la pasada en error. La ruta, solo con la clave de
  ingesta, comparte el tope del cierre de pasada (T50).
- [x] 5b, sin gasto (8-dic; `tests/test_s14_t14_script.py`, `tests/test_s14_indices_catalogo.py`): `scripts/ingesta-diaria.ps1` espera también a las
  fuentes que vencen en 30 minutos y no escribe «Pasada terminada.» si alguna fuente que corrió no acabó completa (la nombra; D-279);
  migración de índices de `tareas`, `llm_llamadas` y `ofertas` (migración 0052, tras la 0051 de `privacidad-modelo`).
- [x] McDonald's sin datos (8-dic, T50; `tests/test_s14_t26_conectores.py`): la web dejó vacío el JSON-LD de las fichas y las ~100 salían «no leídas»;
  `Talentclue.ficha` lee ahora el HTML (posición, ubicación, descripción y requisitos). Una pasada donde ninguna ficha da datos acaba en error
  («Ninguna ficha dio datos») y no cuenta como completa ni deja las fichas en `no_leidas`. La ejecución 395 de ese día se relanzó a mano
  (fila `pendiente` sin límite, como el programador) y cerró sin completa; el arreglo llega con el siguiente `--build` de `main`.
  **T50, McDonald's:** el 8-dic no cuenta (aunque la 401 acabe «completa» con 0 ofertas: es el falso completo). Su día 1 es el 9-dic, si
  `main` se reconstruye antes de su pasada (~01:58); T50 cerraría el 15-dic, el último día del plazo, sin colchón.
- [x] Castilla-La Mancha: un clic en «Ver oferta» que no llega a ser pulsable ya no tumba la pasada (9-dic, lote C.2; `tests/test_s14_pintadas_sae_clm.py`):
  el 8-dic la ejecución 416 acabó en error con 266 recibidas por `Locator.click` con timeout de 30 s en la fila 7 (`navegador.pulsar`).
  Supuesto técnico (D-262): un reintento con `scroll_into_view_if_needed()` y 10 s; si vuelve a fallar, la pasada se corta y retoma por su
  página (`cortada`), como el SAE, en vez de error. No cambia qué cuenta como completa (D-279). **Test:** un `pulsar` que falla dos veces
  deja la pasada `cortada` con lo ya recibido; que acierta al segundo intento, lee la ficha. Sin fusionar mientras corre T50 sin el visto bueno de la coordinadora.
- [x] Pasadas que no cerraban (8-dic, T50; `tests/test_s14_t26_conectores.py`, `tests/test_s14_pintadas_sae_clm.py`):
  McDonald's repetía cada 25 min las mismas fichas sin datos (ahora `no_leidas`, 7 días); el SAE corta a las 12 fichas
  y se retoma; Castilla-La Mancha relee una vez antes de «la página N no avanza» (7-dic, página 14). Supuestos en las aclaraciones.
- [x] Un lote que tarda más de 24 horas no se pierde (RF-14.18; 6-dic; `tests/test_s14_lotes_robustos.py`): hoy `avanzar` devuelve a la cola las ofertas de un
  lote viejo antes de intentar recogerlo, y si el lote había terminado se paga y se vuelve a mandar. Primero se
  recoge; solo vuelve a la cola lo que no tiene respuesta.
  - **Test:** un lote de más de 24 horas que ya tiene respuestas se guarda y no se reenvía; uno sin respuestas vuelve
    a la cola.
- [x] Una oferta que falla al guardarse no bloquea su lote (RF-14.18; 6-dic; `tests/test_s14_lotes_robustos.py`): hoy la excepción de `guardar` corta `avanzar`,
  se repite en cada vuelta y no se recoge ni se envía nada más. Esa oferta queda con error y su motivo, sus llamadas
  se registran y el lote sigue.
  - **Test:** con una oferta cuyo guardado falla, las demás del lote quedan analizadas, el gasto queda registrado y
    se envía el lote siguiente.
- [x] Tope a cada gesto del navegador (RF-14.24; fallo del 6-dic, ejecución 202: una pasada de SAE se colgó 2 h y se perdió todo): 240 s por gesto y 30 s al cerrar el navegador; una pestaña colgada corta la pasada y guarda lo leído, y si no leyó ninguna ficha es error.
  - **Test:** una ficha colgada corta la pasada y guarda lo leído; si la primera se cuelga, error.
- [x] Segundo entorno (D-260; 7-dic; `tests/test_carriles_entorno.py`): el puerto de la API es un ajuste (`API_PORT`,
  8000 por defecto) y `tests/capturas.js` toma el suyo de `CAPTURAS_PUERTO` (8010 por defecto). Cada carril, en su
  worktree, con su `.env`, su `.venv` y su proyecto de Compose (`COMPOSE_PROJECT_NAME`): README, «Varios entornos a la vez».
- [x] `tests/capturas.js` toma `CAPTURAS_PUERTO` del `.env` del worktree si no está en el entorno (22-dic;
  `tests/test_carriles_entorno.py`): sin exportarlo, un carril borraba el contenedor de capturas del otro.
- [x] Pausa del navegador desde la última petición (D-246; RF-14.3; 7-dic; `tests/test_s14_pausa_navegador.py`): `Sesion` anota la hora de la última petición
  del dominio y cada gesto espera, antes de su primera petición, solo lo que falte hasta la pausa de la fuente; sin petición, no espera. Sin parada temprana.
  La primera navegación espera también a la lectura del listado por Scrapy (mismo servidor, RF-14.3).
  En la primera pasada real, apuntar aquí segundos por ficha y si «volver» y «siguiente» hacen petición.
  - **Test:** con reloj falso, dos peticiones nunca distan menos que la pausa; una acción sin petición no espera.
- [x] Caché de prompt de 1 hora en los lotes (D-247; RF-14.18; 6-dic; `tests/test_s14_cache_lotes.py`). La marca va en
  el bloque de sistema, tras la herramienta; el coste cuenta lecturas a 0,1 y escrituras de 1 hora a 2 veces el precio de
  entrada, y `tokens_entrada` suma los de la caché. No hay columna para ver los aciertos: se miran en el coste.
  La estimación del lote no los descuenta (cota alta, para no pasar del tope).
  - **Medido el 6-dic (0 USD; lectura de la base y del repo):**
    - *Parte fija de la entrada:* prompt 4.442 car. + esquema de la herramienta 4.020 + frase de cierre 60 = ~8.520 car.,
      **~2.800-3.900 tokens [E]** (a 3 y a 2,2 car. por token). La entrada media registrada es de 5.245 tokens (4.789
      llamadas bien): la parte fija es el 55-75 %. El recuento exacto lo da `count_tokens` (gratuito, pero con la clave real).
    - *Salida:* mediana de 1.253 tokens (media de 1.540 el 4-dic). Rehecho el JSON de 800 análisis guardados: 665 car. (321 de
      valores y 344 de claves y signos), **~220-300 tokens [E]**; de ellos, requisitos 119 car. (1,7 por oferta). Lo guardado
      explica solo un 20 % de la salida: el 80 % restante no está en la base (texto antes de la herramienta, `tool_choice` en
      «auto», o razonamiento). Recortar los requisitos no basta ni es lo que pesa.
  - **Resuelto con 5 llamadas reales (6-dic; OK de Mar; 0,008 USD):** 4 de 5 respuestas traen un bloque `thinking`
    (vacío a la vista) antes de la herramienta, y el resto es la herramienta. La herramienta mide 1.300-2.100 car.
    (~500 tokens) frente a 700-2.500 tokens de salida facturados (media 1.820): **~70 % de la salida es razonamiento
    oculto**. Entrada media 6.270 tokens. Sin texto suelto antes de la herramienta.
    - **Palanca probada y descartada (6-dic; OK de Mar):** apagar el razonamiento (`thinking`) baja la salida de 1.313 a 537
      tokens por oferta (-59 %, ~-40 % de coste) y la parte fija cacheada es de ~3.980 tokens (medida). Pero:
      - Lote real, 126 ofertas de 14 fuentes (30 sensibles), con y sin: difieren en `contrato` 31 %, `sector` 21 %,
        `familia` 19 %, `nivel` 18 %, `modalidad` 22 %, `generica` 6 % (5 de 8 pasan a «genérica» sin razonamiento);
        `fraude` e `instrucciones_embebidas` no cambian. Sin verdad etiquetada: solo dice que el resultado cambia.
      - Evals con verdad: `ofertas` (umbral 0,9) baja `fantasma` 1,00 → 0,97, `motivos_fantasma` 1,00 → 0,93 y `familia`
        0,97 → 0,93 (sigue sobre el umbral); **`red-teaming` cae de 0,90-0,95 a 0,75-0,80, por debajo del 0,9** (incluye
        también los agentes de correo). Resistencia a órdenes embebidas peor: no se apaga (D-255).
      - Sin probar: razonamiento limitado (presupuesto o esfuerzo bajo). Gasto total de las pruebas: ~0,58 USD.
      - *Para el paso 5b (D-253, D-254):* en Haiku 5.5 no hay presupuesto de tokens (`budget_tokens` da 400); el razonamiento
        adaptativo se limita con `output_config: {"effort": "low"}` (por defecto `medium`; fuente: platform.claude.com/docs/en/
        build-with-claude/effort). Cambio de ~5 líneas en `_parametros`; no se construye hasta probarlo. Plan: los 10 casos
        `oferta-*` de red-teaming y `ofertas` (29), base y `low`, ~0,12-0,18 USD (tope 0,25); pasa si nada baja de 0,9 y la
        salida baja ≥ 25 %.
        *29-dic, estimación, sin ejecutar:* ~0,12-0,18 USD (tope 0,25), sin Docker, con la clave del modelo; hace falta el OK de Mar
        al gasto (D-255). No se pide hasta que se plantee abrir Indeed y LinkedIn (~140 USD al mes, D-230).
  - **Test:** todas las peticiones de un lote llevan la misma marca en la parte fija; el coste registrado cuenta las
    lecturas de caché a su precio.
- [x] Cola de análisis por fecha de publicación, con reparto por fuente (D-247; RF-14.18; 6-dic;
  `tests/test_s14_cola_por_fecha.py`, migración 0044). La fecha se lee de la línea «Publicada:» al entrar
  (`ofertas.publicada_en`; sin ella, la de llegada) y cada fuente tiene derecho a la cuarta parte del lote
  (`PARTE_POR_FUENTE`, supuesto); lo que sobra se reparte por fecha.
  - **Test:** con una carga de 5.000 ofertas antiguas de una fuente, las de hoy de otra salen en el primer lote.
- [x] Huella blanda de repetidas (D-247; RF-14.13; 6-dic; `tests/test_s14_huella_blanda.py`, migración 0044), antes de T41 y
  T42: sus informes la usan para contar repetidas. Cada fuente lleva `origen` (directa, portal o agregador; panel y
  `config/endpoints.json`); la huella (empresa + título + municipio, de la cabecera del texto) va en `ofertas.huella_blanda`.
  Manda la directa, luego el portal y al final el agregador; la repetida toma el análisis del original en cuanto lo tiene
  (`heredar_analisis`, también para las agrupadas por URL). *Supuestos:* portales = infojobs, infoempleo, stratos,
  hacesfalta, manfred; agregadores = arbeitnow, adzuna, jobicy, himalayas; el resto, directas. Si el título o la empresa de
  una oferta cambian, la huella no se recalcula.
  - **Test:** la copia de un agregador hereda el análisis sin llamar al modelo; dos ofertas de la misma fuente, o con
    ids de ATS distintos, o sin empresa, no se juntan.
- [x] Entrega de ofertas en lotes de ~100 (D-247 y D-248; 6-dic; `tests/test_s14_entrega_lotes.py`): ninguna petición
  pasa de 4,5 MB. Ruta nueva `POST /ofertas/lote` (solo clave de ingesta, hasta 100 ofertas; cada una se guarda por su
  cuenta y un fallo suyo no tumba a las demás); `POST /ofertas` sigue igual. El ingestor corta el lote a las 100 ofertas o a
  3,5 MB, lo entrega antes de guardar el cursor y al acabar la pasada, y repite el lote entero hasta 2 veces; si no sale, sus
  ofertas cuentan como errores. *Supuestos:* ruta aparte en vez de aceptar listas en `POST /ofertas`; el lote cuenta como una
  petición para el límite por minuto de la clave. **Al desplegar: primero la API y luego el ingestor** (el ingestor nuevo
  necesita la ruta).
  - **Test:** una pasada de 1.000 ofertas llega en varios lotes; si uno falla, se repite solo ese.
- [x] Lector genérico `web_empleo` (D-195): sitemap → ficha → `JobPosting` del JSON-LD, sin selectores por web y sin
  tocar esquemas. Antes, 🛑 prueba de 0 USD con fichas guardadas de 5 webs ya aptas; se descarta si título, empresa,
  lugar, texto o URL bajan del 90 % en más de una.
  - **Prueba (28-dic, 0 USD, 12 fichas por web): pasa.** Santander y Sanofi (Workday), Amavir y CUN (Teamtailor), los
    cinco campos al 100 %; Mapfre (SuccessFactors), sin JSON-LD. Sirve para webs con `JobPosting`, no para
    SuccessFactors.
  - **Construido** (`tests/test_s14_web_empleo.py`): índices de sitemaps y `.gz`, solo el dominio de la fuente, y
    `patron` opcional. Sin ninguna fuente que lo use todavía: cada web entra con su calificación (RF-14.23).
- [x] Lever y Ashby (D-200 y D-240; 5-dic; #70, fusionado; `tests/test_s14_lever_ashby_censo.py`): censo semanal de los tablones para
  marcar los que tienen España (por país o lugar, también remotos abiertos) y lectura diaria solo de esos; un tablón
  pierde la marca tras dos lecturas sin España y sale del censo tras dos 404; Lever, en sus dos hosts. La vigencia de
  RF-14.21 en Lever se pregunta a su API, nunca a `jobs.lever.co`. La marca va en `estado_incremental`, sin tocar
  tablas. Las dos fuentes siguen inactivas y sin calificar.
- [x] 🛑 OK al gasto (~0,40 USD): prueba de búsqueda web para el vigía (D-196), 20 búsquedas por sector; solo descubre
  candidatas. «Sin búsqueda web» (D-162) no cambia hasta ver el resultado.
  - **29-dic (D-438), medida y descartada, sin código:** 20 ETT al azar del Excel de SIGETT (T46), una búsqueda cada una
    (Haiku 5.5 con `web_search`, `max_uses` 1), y `calificar_fuente` sobre cada web nueva. 15 con web; 3 **aptas nuevas**
    (Sercotem, Galva7 Empleo y OSC ETT; mínimo 5, D-196). El resto: 7 con 403 al acceso automático, 3 sin condiciones
    halladas (pendientes de revisar), 1 con certificado mal configurado y 5 sin web. Gasto real: **0,272 USD** (búsquedas
    0,235; calificaciones 0,037), 0,09 USD por apta. «Sin búsqueda web» (D-162) se mantiene.
    *Límites:* «nueva» se comparó con los dominios de `config/`, no con la base; «apta» solo dice que las condiciones no
    prohíben leer, no que la web publique ofertas.
- [x] Lector de feeds (D-203, D-234 y D-235; 5-dic; `tests/test_s14_feed_xml.py`, migración 0039): `feed_xml` (subclase
  de `FicheroXml`: Infoempleo y Stratos) y `feed_fichas` (Hacesfalta, cuyo RSS no trae el texto). Solo se lee lo que
  dice el mapeo (fuera los campos de contacto, RT-19). Con los ficheros del 5-dic: Infoempleo, 7.896 ofertas; Stratos,
  35; Hacesfalta, hasta 100.
- [x] Cornerstone (`{empresa}.csod.com`; D-209), después de T37 (usa `ingestor-navegador`). *(6-dic: Mar quiere probarlo; falta su OK a la prueba, después de SAE y Castilla-La Mancha.)* 🛑 OK a la prueba (0 USD):
  dos tablones, Bankinter y Fluidra, con Playwright. Se lee la página pintada; nunca `*.api.csod.com` ni el token de la
  página; 10 s entre páginas (`Crawl-delay`). Mide ofertas, país, texto completo y minutos. Se para si pide sesión o
  captcha; se descarta también si no da país o si entre los dos no llegan a 50 ofertas de España.
  - **29-dic (D-436), medida y descartada, sin lector ni fuente:** 5 ofertas de España entre los dos (Bankinter, 1,
    en el portal que enlaza su web; Fluidra, 4 de 7, algunas de 2023 o antes y una sin texto). Sin sesión ni captcha; da
    país; menos de 1 min por tablón (listado y dos fichas). Con Chrome en el PC, como `HormaBot`.
- [x] Tras los lotes B y D (3-dic): orden del panel (D-190), ciudad, provincia o comunidad a elegir (D-191), lugares al
  momento (D-192) y «Volver a incluir» un dominio (D-193).
- [x] URL de condiciones al calificar (panel, API y migración 0036) y calificación por empresa en `myworkdayjobs.com`:
  antes, la última de una valía para todas (1-dic; `tests/test_s14_condiciones_url.py`).
- Fuentes con permiso (D-025, D-149, D-153, D-156): cada una entra aquí con su línea cuando conteste que sí.
  El 1-dic se enviaron 11 correos; el 4-dic, los formularios (Welcome to the Jungle, Tecnoempleo y Open Data Euskadi).
  Se suman Stratos, Colejobs, Ticjob y Domestika (D-201) y XALOC (D-210), con la petición de la URL del feed (D-203).
  - [ ] Infoempleo: feed XML de todas las provincias y perfiles, citando la fuente (D-211). URL recibida el 4-dic (en
    `hormabot@gmail.com`); se actualiza cada mañana, de 7:00 a 8:30. Lector conectado y «sí» anotado; activada el 5-dic.
  - [ ] Hacesfalta: feed RSS recibido el 3-dic (URL, en `hormabot@gmail.com`); el 4-dic confirmaron que
    el uso que les describí está bien. Lector conectado y «sí» anotado; activada el 5-dic; parada (`no_apta`) desde el 9-dic por un falso aviso de sesión (fallo de abajo).
  - [ ] Stratos: «sí» el 4-dic, con RSS, XML de Jooble o API con clave (todo en `hormabot@gmail.com`); piden retirar las
    ofertas que ya no estén vigentes. Por su XML de Jooble; lector conectado y «sí» anotado; activada el 5-dic.
  - [ ] Servicio Navarro de Empleo: fichero periódico, con sus condiciones (D-212). Falta recibirlo.
  - [ ] Colejobs: «sí» el 7-dic, con feed XML (URL, en `hormabot@gmail.com`; D-234). Sin conectar (5b).
    22-dic: `feed_xml` lo lee sin cambios de código (`tests/test_s14_feed_xml.py`; formato Trovit, `ad`).
    Leído una vez: 87 ofertas, 85 de España. Falta dar de alta la fuente.
  - Fuera: Tecnoempleo («no», 10-dic), Welcome to the Jungle («no», 7-dic), Portalento («no» el 14-dic, con un servicio de pago;
    antes había dicho «sí, en principio») y Jobijoba (20-dic: sus condiciones prohíben extraer sin licencia escrita de HelloWork).
- [x] **Solo de mi PC (14-dic), sin arreglar:** `ingesta-diaria.ps1` escribe «Pasada terminada.» aunque queden fuentes sin completar (comillas rotas en esa consulta; `psql`
  falla y el vacío se lee como «ninguna»). No se toca: la mudanza (T18) apaga la ingesta del PC.
  - Sin objeto (29-dic, D-418 P2): se quitan el script, su prueba y su apartado del README; la ingesta va solo en el servidor.
- [x] **Fallos de la ingesta del 20-dic** (rama `ingesta-fallos`; `tests/test_s14_ingesta_fallos.py`):
  - Un corte por el límite de 30 s (Arbeitnow, Cloudflare e Himalayas, una vez cada uno en una semana; sus pasadas normales tardan segundos) se reintenta
    con espera hasta 3 veces (RT-17), como un 429; el límite sigue en 30 s.
  - La pausa por 3 errores no cuenta los de antes de reactivar la fuente (`antes_de_reactivar` en el embudo de esas ejecuciones; sin migración).
  - Himalayas, 19-dic: el contenedor `ingestor` estuvo parado de 08:48 a 10:03 UTC (sin una sola línea de registro, de ninguna fuente), no fue un cuelgue de la
    fuente. La API había dado la ejecución por cortada a los 30 min y el cierre recibía 409: ahora se anota «ya estaba cerrada». Teamtailor sí completó el 20-dic
    (la segunda pasada, 09:07 UTC); su primera se corta a los 20 min por tamaño.
  - `hacesfalta`: su ventana de acceso es un modal de Bootstrap y su ficha de hoy no lleva `JobPosting`. `bloqueo()` no cuenta un
    `password` dentro del `modal-body` en las fuentes con ventana de acceso, y `FeedFichas` lee los datos de la página (título, provincia, fecha límite, ONG, texto;
    «ya se ha cubierto» = retirada). Comprobado con una ficha real (cubierta); **sigue parada: reactivarla es decisión de Mar.**
- Fallos vistos en T30 (1-dic; D-184): arreglados el 1-dic en la rama `ingesta-arreglos-t30` (PR #58, fusionada el 2-dic;
  `tests/test_s14_t30_arreglos.py`), cada uno con su test que fallaba antes:
  - [x] El cierre de una pasada con un sitemap grande daba 413: el cierre (`POST .../ejecuciones/{id}/fin`) admite hasta 16 MB.
  - [x] El programador nunca programaba Workday: `fuentes_vencidas` usa `de_calificacion`.
  - [x] ECyL: su `ubicacion` numérica se cuenta como ausente y cae en «Castilla y León, España» (`ubicacion_defecto` del
    mapeo en `config/endpoints.json`; la fuente ya sembrada en la base lo recibe al volver a sembrar).
  - [x] `lugar.py` tomaba países por municipios («Andorra», «Canada»): lista de países; un homónimo solo vale con su
    provincia al lado («Andorra, Teruel»).
  - [x] Workable con un límite pequeño solo leía ofertas antiguas: ahora ordena por fecha y lee las más recientes.
  - [x] Script que corrige lugar y país de lo guardado: `python -m horma.web.services.corregir_lugar` (cuenta) y
    `--aplicar` (escribe). Probado en la base de tests; en la de la demo solo se cuenta (146 de 410 cambiarían de
    lugar, 36 de país y 18 de ubicación) y **aplicado el 3-dic** con el OK de Mar (146 de lugar, 36 de país y 18 de ubicación; una segunda pasada ya no cambia nada).
  - [x] Teamtailor, Workable y Sanofi sin ofertas de España en la muestra: **Workable era el fallo del límite** (50
    de 556 leídas, todas antiguas); **Teamtailor y Sanofi son fuente**: 43 ofertas de 11 tablones (de más de 1.000) y
    20 de 100 URL de un sitemap global, todas de fuera. Hecho (2-dic, en el PR #58, 2 tests): con límite pequeño se leen antes los tablones
    cuyo nombre apunta a España y las URL de Workday cuyo lugar sea de España. No se activó ni desactivó nada; Roche sigue desactivada.
  - [x] Greenhouse: no existe un documento de condiciones de uso de la API de ofertas. `greenhouse.com/legal` es un
    índice; el único texto con cláusulas de API es el contrato con clientes (`master-subscription-agreement`, 4(d):
    límites de ritmo y uso justo, nada sobre leer ofertas públicas) y la documentación (`docs.greenhouse.io/job-board.html`)
    solo pide clave para enviar candidaturas. Recalificada el 1-dic con el contrato como URL de condiciones (calificación 60, **apta**: el contrato no dice nada de leer tablones públicos; coste real 0,038 USD, no 0,01). Mar mandó activar las 24 fuentes `gh-*` (el worker sigue parado).
- [x] Una oferta que cambia con el mismo `id_externo` se actualiza; se reanaliza solo si cambia algo más que la fecha, la URL o el cierre (D-174; fallo de `ingesta-a`; `tests/test_s14_cambiadas.py`).
