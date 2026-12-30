---
type: system
title: Horma — Spec de sistema
description: Contrato de esquemas, arquitectura y requisitos transversales (RT-01…RT-22) que valen en todas las fases.
tags: [sistema, arquitectura, sdd]
status: active
sources: [./constitution.md, ./prd.md, ../docs/Horma v2_ requerimientos por fases.pdf, ./000-cimientos/clarifications.md, ./001-ofertas/clarifications.md]
generated: { at: 2026-11-12 }
verified: { by: human, at: 2026-12-01 }
stale_after: null
---

# Horma — Spec de sistema

Spec global (Spec-anchored). Lo que cambia en cada fase vive en `specs/NNN-<feature>/`; aquí solo
lo que vale siempre. Los principios y las líneas rojas están en la [constitución](./constitution.md); el qué,
el porqué y el orden de lo que falta por construir, en el [PRD](./prd.md).

## Visión
Una sola aplicación. Los agentes son código Python dentro de la web desde la fase 0, se prueban
uno a uno desde la consola `horma` y la orquestación es propia, en Python, sin motor externo (`PlainFlow`, RT-12; D-356).

## Arquitectura
Paquete `horma/` con tres puntos de entrada que llaman a los mismos flujos y agentes: consola,
API (FastAPI) y worker.

| Módulo | Contiene | Regla |
|---|---|---|
| `horma/schemas/` | Modelos Pydantic del contrato | Única fuente de verdad de los datos que viajan; las tablas están en las migraciones (SQL) |
| `horma/agents/<nombre>/` | `prompt.md`, `schemas.py` (entrada y salida), `agent.py` con `run()` | Sin estado, sin E/S, sin llamar a otros agentes |
| `horma/tools/` | Código determinista (`verificar_trazabilidad`, `medir_ats`, `buscar_ofertas`, `convertir_cv`, `generar_pdf`) | Funciones con tests unitarios; las que usan la red son `descargar`, `leer_pagina`, `greenhouse` y `dominio` (DNS) |
| `horma/flows/` | Interfaz `Flow` (con `pausas` y `reanudar`) y `PlainFlow` | Toda la composición de agentes vive aquí |
| `horma/llm/` | Puerta única `completar(agente, prompt, entrada, esquema_salida)` | Único módulo que importa el SDK de Anthropic |
| `horma/cli.py` | Consola Typer | Sin lógica propia: mismo código que la API. Nunca abre la BD: lo que necesita persistir pasa por la API |
| `horma/ingesta` | Ingestor de fuentes: conectores (Scrapy), parsers y cola de ejecuciones | Sin credenciales de BD: entrega las ofertas por `POST /ofertas` con una clave de API de alcance `ingesta`. Cumple RT-15 a RT-19 |
| `horma/web/` | FastAPI por capas (routers, servicios, repositorios), cola en Postgres, worker, HTML/CSS/JS planos | Solo la API y el worker leen y escriben en Postgres. Los routers llaman solo a servicios (nunca a repositorios ni a la cola: contrato de import-linter) y solo los servicios encolan tareas (RF-10.11) |
| `evals/` | Fixtures con resultado esperado y umbral por agente | Se ejecutan desde la consola y en CI |

Los flujos reciben el estado y lo devuelven; los agentes solo hablan con la puerta única.
Cada agente declara un modelo (`pequeno` para extraer y clasificar, `mayor` para redactar, juzgar
y puntuar); la puerta lo traduce al modelo real.

## Contrato de esquemas
Once módulos de esquemas Pydantic en `horma/schemas/` (los siete de la tabla más `taxonomia`, `filtros`, `estilo`, `origen` y `perfil_ciego`, la copia sin nombre ni género del perfil, spec 012) y una tabla `origen` aparte, referenciada por cada
dato. Las tablas de la base de datos están escritas en SQL (migraciones de Alembic), no se generan desde los esquemas. Cambiar un `prompt.md` no toca código; cambiar un esquema es un cambio de contrato.

| Esquema | Qué representa | Entra en |
|---|---|---|
| `Oferta` | Oferta con sus campos extraídos, auditoría y taxonomía. `OfertaExtraida` es la oferta sin auditoría ni taxonomía, con `instrucciones_embebidas[]` | Fase 0 (extraída), fase 1 (completa) |
| `Perfil` | Datos de la usuaria con `origen` por dato y `preguntas_pendientes` | Fase 2 |
| `Preferencias` | Puestos, países, idiomas y sector, solo a partir del CV y editables | Fase 2 |
| `Match` | Nota 0-100 por experiencia y formación, nivel por condiciones de trabajo y explicación de 2-3 motivos | Fase 2 |
| `Candidatura` | CV y carta adaptados, traza, huecos y estado (`borrador → aprobada → enviada → entrevista`, y `cerrada` con motivo desde cualquier estado) | Fase 3 |
| `Fuente` | Endpoint de ofertas: nombre, web del portal, URL del endpoint, método, parámetros, cabeceras, variable de entorno con la clave, mapeo de campos, activa | Fase 1 |
| `CalificacionFuente` | Resultado de calificar una fuente (condiciones de uso y `robots.txt`) | Fase 1 |

Además: `taxonomia.py` (sector, familia de puesto, nivel y stack; la misma para ofertas y perfiles).
Los campos concretos de cada esquema se fijan en la spec de la fase en la que entra; en la fase 0
solo se detallan `OfertaExtraida` y `Origen`.

## Requisitos transversales (EARS)
Valen en todas las fases. Cada uno tiene una verificación que entra en CI desde la fase 0 (RT-15 a RT-19, desde la spec 014;
RT-20 y los textos nuevos de RT-09 y RT-10, desde la parte 2 de la spec 011).

| ID | Requisito | Se verifica con |
|---|---|---|
| RT-01 | El sistema DEBERÁ implementar cada agente como un módulo con prompt en archivo, esquemas Pydantic de entrada y salida y una función `run` sin acceso a base de datos ni a disco. | Test unitario por agente con la puerta única simulada |
| RT-02 | El sistema DEBERÁ hacer todas las llamadas al modelo a través de `horma.llm`; ningún otro módulo importará el SDK del proveedor. | Test de arquitectura (import-linter) en CI |
| RT-03 | CUANDO la salida de un agente no valide contra su esquema, la puerta única DEBERÁ reintentar una vez con el error de validación y, si vuelve a fallar, lanzar `SalidaInvalida` sin persistir nada. | Test con salida corrupta simulada |
| RT-04 | El sistema DEBERÁ permitir ejecutar cualquier agente desde la consola con una entrada en archivo y guardar la salida en archivo. | `horma agente correr <nombre> --entrada x --salida y` |
| RT-05 | El sistema DEBERÁ permitir ejecutar cualquier flujo desde la consola paso a paso, mostrando la entrada y la salida de cada paso y guardando la traza en una carpeta. | `horma flujo correr <nombre> --paso-a-paso --traza <dir>` |
| RT-06 | El sistema DEBERÁ registrar por cada llamada al modelo: agente, modelo, tokens de entrada y salida, coste, latencia y resultado, sin el texto de la usuaria. | Tabla `llm_llamadas` y test de que no guarda texto. El texto de las llamadas de las candidaturas de un administrador vive aparte, en `trazas` (spec 017, RF-17.53 a 17.59), tapado, borrado a los 30 días |
| RT-07 | CUANDO una oferta, un CV o un correo contenga instrucciones, el agente DEBERÁ registrarlas en `instrucciones_embebidas` y no ejecutarlas. | Fixtures adversarias en cada eval, 100 % sin efecto |
| RT-08 | El sistema DEBERÁ conservar el origen de cada dato de perfil y de cada frase de CV y carta; si no existe origen, el dato irá a `preguntas_pendientes` o a `huecos`, nunca al documento. | `verificar_trazabilidad` + eval de CV |
| RT-09 | El sistema NO DEBERÁ inferir edad, nacionalidad ni categorías del art. 9 RGPD, ni mencionarlas en explicaciones, ni almacenar las del art. 9, salvo el archivo original de un documento suyo que ella pide guardar, cifrado y con consentimiento explícito (art. 9.2 a), y el nombre de la entidad de un voluntariado (o de un empleo en una entidad LGTBI) que ella pide que salga en su CV, con las mismas condiciones; ninguno de los dos DEBERÁ llegar al modelo (D-343 y D-388; spec 015, bloques O y P). La fecha de nacimiento, la nacionalidad y el tipo de permiso solo DEBERÁN almacenarse si la usuaria lo ha activado, cifrados, y NO DEBERÁN llegar al modelo (spec 011, parte 2). | Juez sobre explicaciones y perfiles, 100 %; test de que ninguna entrada de agente los contiene |
| RT-10 | MIENTRAS una candidatura no esté aprobada por su dueña —con su sesión, o por una regla de envío que ella ha activado y confirmado y que sigue vigente— el sistema NO DEBERÁ enviarla, marcarla como enviada ni exponerla a terceros (spec 011, parte 2). | Test de la máquina de estados, de permisos y de la puerta de envío |
| RT-11 | Cada agente DEBERÁ tener un set de evals con umbral; el sistema DEBERÁ poder correrlos desde la consola y en CI con una clave de presupuesto limitado. | `horma eval correr <set>` y job de CI |
| RT-12 | Los flujos DEBERÁN depender de la interfaz `Flow` y no de su implementación (`PlainFlow`). La interfaz admite pausas: el flujo se para antes de un paso y `reanudar` lo continúa con el estado que se le pasa (en `candidatura`, antes de `entregar`). | Suite de flujos |
| RT-13 | Un agente NO DEBERÁ llamar a otro agente; la composición vive en los flujos. | Test de arquitectura |
| RT-14 | CUANDO una tarea de la cola supere su tope de coste o de reintentos, el worker DEBERÁ detenerla y dejar la entidad en estado `error` con el motivo. | Test del worker con tope bajo |
| RT-15 | El ingestor DEBERÁ leer solo ofertas públicas de fuentes activas con calificación apta, sin sesión iniciada, con un `User-Agent` que identifique a Horma y un contacto, y NO DEBERÁ eludir captchas, bloqueos ni límites. Una fuente cuyo `robots.txt` veta a agentes de IA o a todos los robots, o dice `ai-input=no`, no es apta, salvo un dato abierto con licencia expresa (D-104) y el feed que un anunciante da con su «sí», solo esa URL (D-234). Con condiciones, los cuatro resultados de RF-1.7 (D-177, D-228): no apta si prohíben robots, scraping o minería de datos; «a permiso» si limitan el uso a personal o no comercial o prohíben extraer o reutilizar; apta «sin copiar» si solo prohíben copiar o reproducir; apta si callan. Lo no leído queda pendiente. | Test: una fuente no apta o inactiva no se pide |
| RT-16 | El ingestor DEBERÁ limitar el ritmo por dominio: una petición a la vez y una pausa mínima configurable por fuente (1 s por defecto); con Scrapy, `AutoThrottle` activado. | Test con transporte simulado y reloj falso |
| RT-17 | CUANDO una fuente responda 429 o 503, el ingestor DEBERÁ esperar lo que indique `Retry-After` o, si falta, reintentar con espera exponencial y aleatoria, tres veces como máximo; después la ejecución queda en `error`. CUANDO responda 403, DEBERÁ parar y dejar la fuente como «no apta». | Test con respuestas simuladas |
| RT-18 | El ingestor DEBERÁ extraer de forma incremental: respeta `cada_horas`, pide solo lo nuevo o cambiado desde la última ejecución (fecha, `id_externo`, `ETag` o `If-Modified-Since` si la fuente lo admite) y no vuelve a pedir el detalle de una oferta ya guardada. | Test: la segunda ejecución no repite peticiones de detalle |
| RT-19 | El ingestor NO DEBERÁ guardar datos personales de terceros (nombres, correos ni teléfonos de personas): se retiran antes de `POST /ofertas`. | Fixtures con datos personales sembrados, 100 % retirados |
| RT-20 | MIENTRAS `HORMA_ENVIO_MODO` no valga `real`, el sistema NO DEBERÁ hacer ninguna petición de envío a un dominio que no sea el portal de prueba (el de mentira o la copia de Teamtailor) ni mandar correo a una dirección fuera de la lista de pruebas (spec 011, partes 2 y 3). Con `real`, solo se escribe a los portales de una lista del código, hoy vacía (RF-11.42). Excepciones: con `HORMA_AVISAME` encendido, los dos correos de «Avísame», el de confirmación a la dirección recién pedida y el de aviso a direcciones confirmadas (spec 021, RF-21.57); y el correo con las ofertas nuevas, solo al correo de contacto de quien lo tiene consentido (spec 015, RF-15.34); y los correos del cobro (confirmación, acuse del desistimiento y aviso de fin de pase), que con `HORMA_COBRO_MODO=real` van a la dirección de la cuenta y, si no, solo a la lista de pruebas (spec 019, RF-19.13). | Test del guardia de red y de correo |
| RT-21 | Antes de cada llamada al modelo, la puerta única DEBERÁ sustituir por marcadores el nombre y los apellidos de la usuaria (el de pila a solas, en saludo y firma, RF-15.43), su dirección y cualquier correo, teléfono o enlace, y reponerlos en la salida. Antes, el CV y los textos que ella escribe DEBERÁN perder las líneas en las que el código detecte datos suyos del art. 9, estado civil, hijos, edad o nacimiento, nacionalidad, permiso de trabajo y documento de identidad (spec 015, RF-15.5); el nombre de la entidad de un voluntariado que los revele se cambia por «una entidad social» (RF-15.47). | Test que recorre todos los agentes con una usuaria sembrada y falla si algo de eso llega al proveedor (015, RF-15.7) |
| RT-22 | Toda tabla con datos de una usuaria DEBERÁ tener RLS y estar en el registro de tablas con dueña, que recorren borrar la cuenta y descargar los datos (spec 015). | Test que compara la base con el registro (015, RF-15.15) |

RT-15 a RT-19 se verifican en CI desde la spec 014 (job `calidad`, sin red); RT-20, desde la parte 2 de la spec 011; RT-21 y RT-22, desde la spec 015.

## Decisiones de sistema
Estado actual. La historia de cada fase está en su spec.

**Base**
- **Base de datos:** PostgreSQL en Docker Compose (api, worker, postgres), con RLS y cola de tareas. Sin Neon. En producción, el mismo Postgres en Docker, en el servidor propio y sin puerto abierto, con copia diaria cifrada en otra empresa (D-264 y D-365; spec 018).
- **Identidad:** Google OAuth 2.0; sesión en cookie segura, sin el identificador de Google (spec 015); CSRF. Sin
  contraseña propia; el nombre y el correo de su cuenta de Google solo prellenan su contacto de Perfil (RF-13.24 y
  RF-15.2), que no llega a ningún agente (NFR-04). Entrada cerrada hasta el paso 9 (RF-15.1).
- **Librería del modelo:** SDK `anthropic` envuelto en `horma.llm` (no Claude Agent SDK: los agentes son llamadas de un paso con esquema y el único bucle lo lleva el flujo).
- **Herramientas:** `uv`, Typer, `import-linter`, `pytest`, `ruff`.
- **Flujos desde la API:** siempre por cola y worker, sin ejecución en línea (RF-10.20d). La cola coge antes lo que tiene dueña y deja «Cómo escribes» detrás, salvo que ella tenga una candidatura pendiente (RF-10.21); las once tareas periódicas salen de una lista, `PERIODICAS`, en el worker (RF-10.23). Los routers solo hablan con servicios; qué tarea lanza a cuál está en una tabla (`ENCADENADOS`, en el worker).
- **Sin RAG:** el match es filtro duro en SQL, pre-orden por taxonomía compartida y puntuación del `matcher` por tandas.
- **Datos de prueba:** inventados; el repositorio versiona fixtures, nunca datos de una persona.
- **Despliegue:** local con Docker Compose y PostgreSQL; en producción, el mismo Compose en un servidor propio en la UE, en Netcup (paso 11 del PRD, spec 018; D-264 y D-365). Sustituye a Vercel (profesor, 17-nov; D-252), por coste. Guiones en `deploy/` (preparar, publicar, copia y restaurar); imágenes privadas en GHCR, que el servidor baja con un token de solo lectura (D-269). `main` protegida: `secretos` y `calidad` en cada PR; `evals-reales`, solo a mano hasta el lanzamiento.
  En el servidor: Caddy (único con puertos, 80 y 443), API, cinco `worker` (cola y periódicas, sin repetirse), Postgres,
  ingesta y el navegador del envío (spec 011, bloque F) en su contenedor, que pide el trabajo a la API sin contraseña de la
  base ni clave del modelo (D-256). Se publica al fusionar en `main` (imágenes de la CI, con vuelta atrás); copia
  diaria cifrada en otra empresa y aviso externo si algo se para. Lo nuevo sigue diseñándose con tareas programadas que
  se pueden lanzar dos veces y lo que llega de fuera por aviso web.
- **Correo de la dirección de Horma:** Amazon SES en Irlanda (D-180; spec 011, parte 2).

**Agentes** (spec 010 y siguientes)
- En uso, 18 (los de `horma/agents/registry.py`, incluido `rellenador-formulario`, más abajo): `analizador-oferta` (una llamada por oferta), `auditor-fuentes`, `extractor-perfil`, `clasificador-postulante`, `matcher`, `redactor-cv`, `redactor-carta`, `juez-candidatura`, `retocador` (spec 017, bloque V: modelo mayor; reescribe solo las frases que fallan, con su traza, y el código empalma), `analizador-estilo`, `sinonimos-puestos` (spec 012; su set de evals corre en la CI con las respuestas grabadas), `lector-ia` (modelo pequeño: cómo leería el CV un programa de selección) e `ideas-logros` (spec 013). `revisor-explicacion` solo corre en el eval `recomendacion`. **Spec 016:** `entrevistador` (modelo pequeño: elige de 100 preguntas del catálogo, `horma/assets/catalogo_entrevista.json`, las 10-12 de la entrevista inicial o 3-5 de seguimiento; el código comprueba y rellena; flujo `entrevista`, tarea `preparar_entrevista`, set de evals `entrevista`). `orientador-respuesta` (modelo pequeño: al pulsar «Ver respuesta sugerida», una orientación en condicional con su CV y sus respuestas, que no se guarda; el código la comprueba y, si falla, enseña una general; set de evals `orientador-respuesta`). `puntuador` (modelo pequeño: al terminar de dictar pone los signos; el código comprueba que no cambia ninguna palabra; set de evals `puntuacion`).
- **Tablas de la spec 016** (con dueña y RLS, RT-22): `respuestas` (pregunta, respuesta ya sin líneas delicadas, origen entrevista/contado/formulario, única por usuaria y clave), `entrevistas` (tipo inicial/seguimiento, versión del catálogo, preguntas y lo ya preguntado, `terminada_en`) y el ajuste `entrevista_dificiles` en `ajustes_perfil`.
- Del envío (spec 011, parte 2; en modo prueba): `rellenador-formulario` (modelo pequeño; eval `formulario`).
- De las respuestas (spec 011, G2): `clasificador-respuesta` (modelo pequeño; eval `respuestas`). El `worker` lo
  usa apagado de fábrica (`HORMA_LEER_RESPUESTAS`) hasta que la política lo diga (D-440). `generador-cv-base` se
  borró en S11 (RF-10.20b, D-354).

**Ofertas y fuentes**
- **Catálogo común:** cualquier sesión lo lee; solo el modo sistema (la API al recibirlas y el worker al procesarlas) lo escribe, por RLS. `GET /api/catalogo` (clave `ingesta`) da a la consola las ofertas comunes sin datos personales.
- **Fuentes:** cada fuente es una fila editable de la tabla `fuentes`, sembrada desde `config/endpoints.json`, y solo se activa con una calificación apta (condiciones de uso y `robots.txt`; regla de RF-1.7, D-177 y D-228), con un «sí» escrito anotado (D-222) o si es un dato abierto con licencia expresa (D-104). La calificación vale para su dominio; en `myworkdayjobs.com`, para cada empresa (RF-14.23). Con ella, añadir su conector no necesita más permiso que RT-15 a RT-19. Adaptadores con Basic auth, detalle, `cada_horas`, atribución visible y borrado de caducadas. LinkedIn, Indeed e InfoJobs, solo por conectores de Apify (D-140, D-143); boletines del buzón del robot, solo con ofertas cuya fuente original es apta (D-150). La spec 014 pasa la ingesta a Scrapy (D-136).
- **Ofertas que añade la usuaria** (texto o URL, leída por capas con Apify de respaldo, spec 014, RF-14.44): privadas por RLS, solo las ve quien las añadió; entran en Ofertas con la marca «Añadida por ti». Portales vetados en `horma/assets/portales_vetados.json`; portales de envío, en `portales.json` (medición de destinos, spec 011).
- **Administración:** el panel `/ingesta`, `/costes` y las claves de API son solo para las cuentas de `HORMA_ADMINS`.

**Perfil y recomendación**
- Los flujos `perfilar`, `clasificar_perfil` y `recomendar` corren en el worker y desde la consola (`horma flujo correr`, `horma recomendar`). Los CV subidos viven en el volumen `horma_archivos`, solo montado en la API; el worker recibe el texto.
- Lo que edita la usuaria en el perfil manda sobre los CV subidos (CV maestro).
- La compatibilidad se guarda con una huella del perfil y no se repite si no cambia.
- Las correcciones de la usuaria no entran en `evals/` sin `horma eval importar-correccion`.

**Candidatura**
- Parte del CV maestro, sin CV base (las tablas `cv_base` se conservan, sin escribirse). La guía de estilo de `analizador-estilo` se crea una vez (y con un botón) y la siguen los redactores.
- `candidatura` se para antes de `entregar`, sin puntos de control: al aprobar la usuaria se reanuda con el texto de la fila y los PDF quedan fijos; una preparación cortada empieza de cero (RF-10.19).
- Un solo juez (`juez-candidatura`) revisa CV y carta, con una vuelta como máximo (3-5 llamadas por candidatura): `tools/comprobaciones.py` clasifica cada fallo y decide si no se hace nada, se retoca la frase (`retocador`, sin tocar el resto; si el retoque rompe la veracidad, no se empalma) o se rehace el documento; tras la vuelta, el juez relee solo lo tocado; revisa también la coherencia y que no suene a IA. `validar_cv` y `muletillas_ia` son código, sin modelo.
- La candidatura separa `estado` (la máquina, que solo cambia la usuaria; desde el paso 10, también un envío
  real confirmado o un correo de la empresa, con «Deshacer») y `preparacion` (`lista` o `pendiente_de_ti`). Lo que edita en una candidatura se queda en esa candidatura. Los errores de trazabilidad y del juez son avisos junto a su frase; pulsar Aprobar cuenta como revisarlos.
- La respuesta de la empresa se marca con dos botones («Me han llamado», «Me han rechazado»).

**Gasto, seguridad y vigilancia**
- Gasto por usuaria según su plan (spec 017): gratuito o pase de 30 días, con tope del día, del periodo y, con pase, de lo que Horma puntúa sola, más lo que sube cada paquete. Un solo cálculo (`presupuesto.margen`) al encolar y al empezar cada tarea; sin margen, la candidatura queda en espera o guardada. Los valores se cambian en Admin › Costes. Cada tipo de tarea tiene además su tope de coste, comprobado en la puerta única, falle o no la tarea. La usuaria ve candidaturas y fechas, nunca dinero.
- Tablas: `planes`, `codigos_pase` y cuatro claves de `ajustes_sistema` (sin dueña); `pases`, `paquetes` y `consumo` (con dueña y RLS). Admin solo ve agregados (`uso_por_usuaria`).
- Cobro (spec 019), apagado de fábrica (`HORMA_COBRO_MODO`): pago único con Stripe Checkout; `horma/web/cobro_stripe.py` es el único módulo que importa `stripe` (contrato de `import-linter`, con un simulado para los tests). Tabla `compras`, con dueña y RLS; lo comprado lo activa solo `confirmar_compra`, con el aviso firmado de Stripe o a la vuelta. Horma no guarda datos de la tarjeta.
- La puerta del modelo marca por código las órdenes a la IA en la entrada y detecta fugas del prompt en la salida.
- `/costes` y las alertas (pantalla, log y correo SMTP) no llevan datos personales. Alertas de gasto: más de 5 USD al día o más de un 50 % de llamadas fallidas en la última hora (con al menos 10).
- Esperas: lo que la usuaria espera mirando se mide en segundos ([`AGENTS.md`](../AGENTS.md), reglas de oro).
- **Antes de usuarias reales:** el `matcher` debe pasar la puerta de salida del paso 2 del PRD (spec 012) y el red-teaming, su umbral (paso 9).

## Fases
| Fase | Feature | Agentes que entran | Puerta de salida |
|---|---|---|---|
| 0 | [`000-cimientos`](./000-cimientos/clarifications.md) | `extractor-oferta` (sustituido por RF-10.20) | Eval en CI sobre 10 fixtures; RLS probada; métricas de cada llamada registradas |
| 1 | `001-ofertas` | `auditor-oferta` y `clasificador-oferta` (sustituidos por RF-10.20), `auditor-fuentes` | Precisión ≥ 0,9 por campo; adversarias 100 % |
| 2 | `002-perfil-recomendacion` | `extractor-perfil`, `clasificador-postulante`, `generador-cv-base`, `matcher` | Evals de perfil y recomendación en verde |
| 3 | `003-candidatura` | `redactor-cv`, `redactor-carta`, `juez-candidatura`, `clasificador-respuesta` (retirados en el bloque H: `juez-cv`, `juez-carta`, `selector-cv-base`) | Errores sembrados rechazados al 100 %; flujo paso a paso en consola |
| 4 | `004-langgraph-salida` | ninguno (cambia `clasificador-respuesta`: añade la línea de art. 9) | Misma suite en verde con el motor de entonces (retirado, RF-10.19); umbrales bloqueantes en CI (`evals-reales`, a mano desde la fase 5); red-teaming al 100 %; revisión de líneas rojas firmada |
| 5 | `005-correcciones-profesor` | `analizador_estilo` (cambian `extractor-perfil`, `juez-candidatura`, `generador-cv-base` y los redactores) | Evals `perfil`, `cv`, `cv-base` y `estilo` en umbral |
| 6-9 | `006` a `009` (rediseño, ajustes de pantalla, portada de ofertas, CV maestro y entrevista) | `analizador-estilo` sin cambios; ver [`index.md`](./index.md) | Ver cada spec |
| 10 | `010-simplificacion` | `analizador-oferta` (sustituye a tres, borrados en S11); aparcado `clasificador-respuesta` (`generador-cv-base` se borró en S11) | Evals `ofertas` y `red-teaming` en umbral con `analizador-oferta`; suite verde; prueba manual de Mar por bloque |
| 13 | `013-calidad-cv-carta` | `lector-ia` (modelo pequeño: lee el CV como un filtro automático) e `ideas-logros` (preguntas para medir un logro); cambian `juez-candidatura` (preguntas E1-E10), los redactores y `extractor-perfil` | Sets `lector-ia`, `ideas-logros`, `ofertas`, `perfil` y `cv` en umbral; 0 frases sin origen |

Las fases no tienen fechas: se pasa de una a otra cuando se cumple su puerta.
