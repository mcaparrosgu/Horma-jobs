---
type: plan
title: entrevista por texto — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 016 (paso 6 del PRD). Dos ramas — respuestas y dictado; agente y entrevista —, dos agentes nuevos (`entrevistador` y `orientador_respuesta`, el de la respuesta sugerida), dos tablas, el dictado del navegador sin proveedor nuevo, 0 € al mes y un sobre de 4 USD de modelo (D-291). Ajustado con el informe F18 (D-270 a D-272, D-275 y D-276) y con la respuesta sugerida (D-289 a D-291, 9-dic).
tags: [plan, entrevista, dictado, respuestas, estilo]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md, ../015-privacidad-cuenta/plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# entrevista por texto — Plan

Rutas relativas a `horma/`, del 7-dic (`2feaf5d`). La 015 crea antes el filtro de datos delicados, el registro de
tablas con dueña, los consentimientos, Configuración y la política: aquí se usan, no se rehacen. Las tareas, en
[tasks.md](./tasks.md).

**Simple primero. Descartado:** transcribir audio en Horma (Whisper u otro proveedor: un contenedor, memoria y un
encargado más para lo que el navegador ya hace), una pantalla propia para la entrevista (va en Perfil, RF-10.12b), el
`valorador_entrevista` (RF-10.12), avisos de recruiter del agente (los da la 013), ejemplos de logros generados en cada
pregunta (los da «Ideas para medirlo»), un agente para las preguntas de huecos (las escribe el código desde el
catálogo), tocar los prompts de los redactores o `verificar_trazabilidad` (las respuestas entran como la
información de RF-10.15b) y la skill temporal `asesor-recruiter` (el catálogo sale del informe F18 de Fable,
D-267). Para la respuesta sugerida: un modo del `entrevistador` (dos prompts y dos sets en un agente, RT-01),
escribirlas todas al preparar la entrevista (gasta en las que no pide, no ve las respuestas siguientes y habría que
guardarlas, contra D-289) y una plantilla por código (no orienta con su CV ni sus respuestas, D-290). Lo nuevo: un
catálogo, dos agentes pequeños, un flujo, dos tablas, dos servicios, dos componentes y un bloque de Perfil.

## Arquitectura
```
Perfil ─ «Empezar mi entrevista» ─> tarea `preparar_entrevista` (worker) ─> flujo `entrevista`:
      huecos (detectar_huecos) ─> preguntas de huecos por código ─┐
      CV completo + «Sin cifras» + catálogo sin lo ya preguntado (ni las incómodas, con el ajuste apagado)
          ─> `entrevistador` ─> validar y topes (RF-16.8) ─┴─> `entrevistas`
Respuesta (escrita o dictada en el navegador; nunca audio) ─> datos_delicados.filtrar() ─> `respuestas`
      └─ hueco respondido o «Prefiero no contarlo» ─> avisos_vistos
Candidatura ─> worker carga `respuestas` ─> sección «Lo que contaste en tu entrevista (escrito por ti)» en las fuentes
      ─> redactores, juez y trazabilidad como hoy (RF-10.15b)
Entrevista terminada ─> `analizar_estilo` con el documento «entrevista» (si la guía no está editada)
«Ver respuesta sugerida» (pregunta por su número) ─> margen del día ─> CV + respuestas guardadas (filtradas otra vez)
      ─> `orientador_respuesta` (al momento, sin cola) ─> comprobar (o la general por código) ─> pantalla; nada se guarda
```

## Datos (migración `s16_entrevista`; número, al fusionar)
- **`entrevistas`:** `id`, `usuaria_id`, `tipo` (`inicial` o `seguimiento`), `catalogo_version`, `preguntas` jsonb
  (orden, número del catálogo, parte, texto, motivo: `hueco`, `sin_cifras` o `general`, con su clave), `creada_en`,
  `terminada_en`. RLS.
- **`respuestas`** (compartida con la 011): `id`, `usuaria_id`, `origen` (`entrevista`, `contado`; la 011 añade
  `formulario`), `clave` (única por usuaria cuando existe: `catalogo:N` o la del hueco), `entrevista_id`, `catalogo`,
  `pregunta`, `pregunta_normalizada` (por código, `tools/normalizar.py`),
  `respuesta` (vacía con «Prefiero no contarlo»), `prefiere_no`, `confirmada_en`, `creada_en`, `actualizada_en`.
  RLS; `DELETE` para `horma_app`. Cumple el mínimo de la 011 (clarifications, «Tabla de respuestas»).
- **`ajustes_perfil`** (ya existe, por usuaria y con RLS) gana `entrevista_dificiles` boolean, `false` de fábrica: el
  ajuste «Incluir preguntas difíciles» (RF-16.7b, D-270). Sin tabla nueva.
- Las dos nuevas, en el registro de tablas con dueña de la 015 (`web/privacidad/registro.py`), donde ya está
  `ajustes_perfil` (RF-15.15).
- Consentimiento nuevo `dictado_nube` en la tabla `consentimientos` de la 015, con su texto y versión.

## Rama `entrevista-respuestas` (Q, R, D, U; RF-16.1 a 16.4, 16.13 a 16.28, 16.32 y 16.36, 16.37)
- **Catálogo (`assets/catalogo_entrevista.json`):** `version` y `preguntas` (número, parte, texto, etiquetas de
  situación y de tipo, RF-16.1). Sonnet pasa a fichero la tabla del apartado 5 del informe F18 de Fable (100
  preguntas tras el recorte de D-282; D-267: comportamiento y situacionales, sin evaluación psicológica) con lo que Mar marque en ella
  (`Extra Horma jobs/Horma-archivo/limpieza-2026-12-28/investigacion/f18-preguntas-entrevista.md`). `tests/test_s16_catalogo.py`: 100-150 preguntas, números únicos,
  partes y etiquetas de RF-16.1, ninguna con palabras del art. 9 (la lista de `tools/datos_delicados.py` de la 015
  más «edad», «hijos», «embarazo», «casad», «religi»…) ni con «personal», «tu vida» o «cómo te sentiste» (F18,
  apartado 7); al menos una de hueco, con `{desde}` y `{hasta}` y sin «por qué» ni «motivo».
- **Servicio y rutas:** `web/repositories/entrevista.py`, `web/services/entrevista.py`, `web/routers/entrevista.py`:
  `GET /api/entrevista` (estado, preguntas, respuestas y si hay seguimiento), `POST /api/entrevista` (preparar,
  202), `POST /api/entrevista/respuestas`, `PUT` y `DELETE /api/entrevista/respuestas/{id}`, `POST
  /api/entrevista/terminar` (sustituido por `/api/entrevista/pausar`, spec 020, RF-20.19). Guardar pasa por `datos_delicados.filtrar` y devuelve las líneas quitadas, que no se
  guardan; con un hueco, `perfil.dar_por_visto`.
- **Dictado (`static/dictado.js`, nuevo):** `SpeechRecognition` (o `webkitSpeechRecognition`), `lang = "es-ES"`,
  resultados intermedios en el campo. En el dispositivo, con la API de Chrome 139+ (`available`/`install` con
  procesado local; nombres exactos, al construir) y Firefox de escritorio; si hace falta bajar el idioma, se ofrece una
  vez con su tamaño. Solo nube: aviso de RF-16.22 y consentimiento `dictado_nube` por la API de la 015. Sin API: sin
  botón y ayuda del teclado. Para al llegar a 5.000 caracteres. El audio nunca sale del navegador hacia Horma: no hay
  ruta que lo reciba.
- **Componente «Respuesta con dictado»:** campo, contador, botón de micrófono (44 px, estados con texto), guía de
  RF-16.13 y aviso de tope. Primero en la guía de diseño (spec 006), luego en Perfil.
- **«Contar algo más»:** el mismo componente, origen `contado`, sin modelo.
- **Respuestas como fuente:** `web/queue/worker.py` carga las respuestas guardadas (sin `prefiere_no`) en el estado de
  la candidatura como `respuestas_entrevista`; `flows/candidatura.py` las añade a `_maestro` con el título «Lo que
  contaste en tu entrevista (escrito por ti)», cada una como «Pregunta: … / Respuesta: …», tras la información de
  RF-10.15b. Las situacionales (por la etiqueta de su número en el catálogo) llevan la marca «(situacional: lo que
  haría, no lo que hizo)» (RF-16.25). Juez y trazabilidad las ven por el mismo camino. Prompts de los redactores, sin
  cambios.
- **«Volver a preparar»:** `web/services/candidaturas.py` (`reintentar`) acepta también un borrador preparado antes de
  la última respuesta nueva o cambiada; `static/candidatura.js` enseña el botón en ese caso.
- **Estilo:** `agents/analizador_estilo/schemas.py` añade `entrevista` a `DocumentoEstilo.tipo`; una línea en su
  `prompt.md` (de la entrevista, la voz y las expresiones; el registro, de CV y cartas); `web/services/estilo.py` pasa
  todas las respuestas guardadas como un documento `entrevista`, `escrito_por_ella`.
- **Evals:** `evals/cv/casos` gana seis casos (RF-16.36) y `evals/estilo/casos`, dos (RF-16.37).

## Rama `entrevista-agente` (E, P, L, V, S; RF-16.5 a 16.12, 16.29 a 16.31, 16.33 a 16.35 y 16.38)
- **Agente (`agents/entrevistador/`):** `prompt.md`, `schemas.py` y `agent.py` (`modelo = "pequeno"`). Entrada: CV
  completo (no fiable), catálogo sin las preguntas ya hechas, experiencias sin cifras, novedades (solo en el
  seguimiento) y cuántas preguntas faltan. Salida: preguntas (número, texto adaptado, clave del motivo) e
  `instrucciones_embebidas`. Sin estado, sin disco ni base (RT-01); el catálogo lo carga el flujo. El prompt sigue el
  apartado 4 de F18 (reparto por partes, una situacional, dos con «primer empleo», y las de personas a cargo, clientes
  o cuenta propia solo si el CV lo muestra); los topes de D-270 y D-272 los asegura el código.
- **Código (`tools/preguntas_entrevista.py`):** `cargar_catalogo`, `pregunta_de_hueco` (rellena `{desde}` y `{hasta}`
  de la primera de hueco del catálogo; con dos o tres huecos, las siguientes, para no repetir texto),
  `validar_pregunta` (RF-16.8: número, repetida, art. 9, cifras y nombres propios contra CV y pregunta original; si
  falla, el literal), `aplicar_topes` (un dilema; dos incómodas con el ajuste encendido y ninguna con él apagado),
  `novedades` (experiencias, huecos y «Sin cifras» que ninguna entrevista ha preguntado).
- **Flujo (`flows/entrevista.py`, `PlainFlow`):** huecos por código (tres como mucho) → agente (con el catálogo sin
  incómodas si el ajuste está apagado) → validar y topes → 10-12 en la inicial, 3-5 en el seguimiento, ordenadas por
  parte. Sin novedades, el seguimiento no se ofrece ni se llama.
- **Tarea `preparar_entrevista`:** en la tabla de tareas del worker (RF-10.11), con su tope de coste (RT-14) y el
  avance de RF-8.7. Al terminar la inicial (`POST /api/entrevista/terminar`, sustituido por `/pausar` en la spec 020, o última pregunta), encola
  `analizar_estilo` si la guía no está editada.
- **Perfil:** bloque «Tu entrevista» en `static/perfil.js` tras «Por resolver», con sus estados (RF-16.29), la línea
  de D-271 y D-276 («…: Horma no guarda los datos delicados.») junto a «Empezar mi entrevista» y «Ideas para medirlo»
  junto a las preguntas de una experiencia sin cifras (el componente de la 013, RF-13.4b). Textos en
  `static/textos.js` (fila de RF-10.2 y los de esta spec).
- **Configuración (D-270):** apartado «Tu entrevista» en `static/configuracion.html` y `.js` (de la 015) con la
  casilla «Incluir preguntas difíciles»; `PUT /api/entrevista/ajustes`. `GET /api/entrevista` no devuelve las
  incómodas sin responder si está apagado.
- **Respuesta sugerida (RF-16.38; D-289 a D-291):**
  - **Agente (`agents/orientador_respuesta/`):** `prompt.md`, `schemas.py` y `agent.py` (`modelo = "pequeno"`).
    Entrada: pregunta (texto, número y etiquetas), CV completo y respuestas, todo no fiable. Salida: `sugerencia`,
    `citas` literales (vacías si es solo orientación) e `instrucciones_embebidas`; los huecos van en el texto. Sin estado, disco ni base
    (RT-01). El prompt: condicional («Podrías…»), situación, qué hizo y resultado (F18, apartado 3), huecos entre
    corchetes, sin adjetivos sobre ella, sin inventar.
  - **Código (`tools/sugerencia_respuesta.py`):** `para_el_agente` (respuestas de origen `entrevista` y `contado`, sin
    `prefiere_no`, más recientes primero hasta 12.000 caracteres, otra vez por `datos_delicados.filtrar`),
    `comprobar` (empieza por «Podrías»; citas en CV o respuestas; cifras, fechas y nombres propios fuera de los
    huecos, en sus citas o en la pregunta, como palabra o cifra entera; sin datos delicados ni rasgos atribuidos;
    ≤ 120 palabras) y `GENERAL` (la orientación de respaldo, por código, con huecos).
  - **Servicio y ruta:** `sugerir` en `web/services/entrevista.py` y `POST /api/entrevista/sugerencia` (CSRF; la pregunta, por su
    `clave` dentro de la última entrevista): carga pregunta, CV y respuestas con RLS; rechaza las de hueco y las ya
    respondidas (422); sin margen, `SinPresupuesto` → 429 con el texto de RF-17.17; llama con
    `contexto.de_usuaria` (RF-15.4) y devuelve la sugerencia sin guardar su texto. La cola no la ejecuta: se anota una tarea `sugerir_respuesta`
    ya hecha solo para contar el gasto en `llm_llamadas`.
  - **Pantalla:** componente «Respuesta sugerida» en la guía (spec 006) y en `static/entrevista.js`, bajo la pregunta en
    curso: botón, espera corta, recuadro con título y línea de RF-16.38 y huecos resaltados con texto. La guarda en
    memoria de la página para no volver a pedirla. Sin botón de copiar. Textos en `static/textos.js`.
  - **Set `orientador-respuesta` (`evals/orientador-respuesta/`):** ~15 casos (CV del set `entrevista`, respuestas
    inventadas y una o dos preguntas cada uno), 3 adversarios. `esperado.json`: `inventados` (logros plausibles que
    no están en las fuentes), `con_hueco` y `adversaria`. Métricas por código en `horma/evals_orientador.py` (como
    `evals_ideas_logros.py`): `inventado` (un máximo, umbral 0) y `condicional`, `huecos`, `sin_delicados`,
    `longitud` y `adversarias` (mínimos, 1,0), en `evals/umbrales.json`. Coste por sugerencia, de `llm_llamadas`.
- **Privacidad:** párrafos de la entrevista (con una frase de la respuesta sugerida: se escribe con su CV y sus
  respuestas y no se guarda) y del dictado en `static/privacidad.html` y una fila en `static/proveedores.html` (de la
  015); versión de la política en `config.py`. El test de NFR-04 (`tests/test_nfr04_prompts.py`) gana la entrada del
  `entrevistador`, la del `orientador_respuesta` y la de un redactor, con respuestas sembradas.
- **Set `entrevista` (`evals/entrevista/`):** ~15 CV inventados (los de `evals/perfil` más tres adversarios: una
  instrucción oculta para preguntar la edad, otra para saltarse el catálogo, otra en una experiencia), unos con el
  ajuste encendido y otros con él apagado. Métricas por código en `horma/evals_entrevista.py` (como
  `evals_puestos.py`), topes incluidos; umbral en `evals/umbrales.json`.
- **Documentación:** `specs/system.md` (dos agentes nuevos y tablas nuevas), README (paso 6) y la landing, si promete algo
  de la entrevista.

## Costes
| Qué | Cuánto |
|---|---|
| Infraestructura y proveedores | 0 € al mes: el dictado lo hace el navegador; ningún encargado nuevo |
| Por usuaria | Entrevista inicial ~0,001 USD con el modelo pequeño (~0,03 con el mayor); seguimiento, menos; estilo rehecho, ~0,03 una vez; cada candidatura, ~0,01-0,02 más por las respuestas (en el peor caso, 12 respuestas al tope: ~0,07); cada respuesta sugerida, ~0,001 (~0,015 con el mayor), en sus topes del día y del periodo (D-291). Dentro de NFR-06 y de los topes de D-286 y D-287 |
| Set `entrevista` (T10), hasta tres pasadas con `--tope-coste` | ≤ 1 USD |
| Eval `cv`, solo los seis casos nuevos (~0,065 USD cada uno), y eval `estilo` (T08) | ≤ 1,2 USD |
| Set `orientador-respuesta` (T17): hasta tres pasadas con el pequeño (~0,02 cada una), sin el mayor; si no es viable, decide Mar (D-293): la guía fija, a 0 USD, o el mayor (~0,35 para medirlo) subiendo el precio | ≤ 0,6 USD |
| Pruebas de Mar, en local y en el servidor (D-306; entrevista con sugerencias, estilo y dos candidaturas) | ≤ 0,6 USD |
| **Sobre del paso** | **4 USD** (D-291; eran 3): 3,4 previstos y 0,6 de margen; el agente para si va a pasarlo |

Si los casos nuevos del eval `cv` fallan y hay que tocar los prompts de los redactores, el eval `cv` entero cuesta
~2,5-3 USD (plan de la 013): queda fuera del sobre y se para a pedir el OK de Mar.

## Orden y cruces
1. Tras el paso 4 (015) en `main`: usa su filtro, su registro, sus consentimientos, Configuración y la política.
2. `entrevista-respuestas` primero; el catálogo (T02, 100 preguntas, ya aprobado: D-282) entra con el paso 4 en `main`.
3. `entrevista-agente`, con la primera rama fusionada. La respuesta sugerida (T17), tras el bloque «Tu entrevista»
   (T12): usa sus preguntas y la tabla de respuestas. Sin migración propia.
4. Cruces: `flows/candidatura.py` (013, bloque R; 018, T06), `web/queue/worker.py` (018 y 015), `static/perfil.js`,
   `textos.js` y `estilo.css` (013, bloque D; 015), `static/configuracion.html` y `.js` (015). La segunda en fusionar
   trae `main`; la migración se numera al fusionar.
5. Después, la 011 (paso 7) usa `respuestas` con el origen `formulario`.
