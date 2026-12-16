---
type: clarifications
title: simplificacion — Aclaraciones
description: Las 12 decisiones de la simplificación de Horma (S0), tomadas con Mar a partir de una auditoría externa de producto, UX y arquitectura, antes de escribir la spec 010, y los supuestos del bloque S11 (F26), firmado el 12-dic.
tags: [clarify, simplificacion, ux, costes, arquitectura]
status: active
sources: [../system.md, ../constitution.md, ../002-perfil-recomendacion/spec.md, ../003-candidatura/spec.md, ../005-correcciones-profesor/spec.md, ../008-portada-ofertas/spec.md, ../009-cv-maestro-entrevista/spec.md]
generated: { at: 2026-11-21 }
verified: { by: human, at: 2026-12-12 }
stale_after: null
---

# simplificacion — Aclaraciones

## Punto de partida
Al probar Horma, Mar vio que es demasiado complejo para la usuaria. Una auditoría externa (21-nov, solo
lectura, base `fa1077c`) contó el recorrido mínimo hasta descargar una candidatura:

| | Hoy | Propuesta |
|---|---|---|
| Pantallas | 6 | 4 |
| Clics | 9 | 4 |
| Esperas | 4 | 3 |
| Conceptos que tiene que entender | 18 (seis de ellos, «CV») | 8 |
| Agentes activos | 13 | 9 |

Comprobado en el código (21-nov):
- Sin un CV base, «Preparar candidatura» da error, y nada lleva a `/cv-base`; la landing no lo menciona.
- El CV estético se guarda y no lo usa ningún flujo: salió de la candidatura en la fase 3 (migración `0007`).
- `HORMA_FLOW_IMPL` vale `langgraph` en `.env`, `.env.example` y la CI, pero el valor por defecto del código
  es `plain` (`config.py:67`).
- Solo la puntuación del catálogo tiene tope diario (0,50 USD, RF-8.5b). Candidaturas, perfil, estilo y
  lectura de URL tienen tope por tarea, pero no por día. Los precios del modelo de `config.py` son estimados.
- `clasificador-respuesta` solo se usa desde la consola y en los evals.

## Preguntas y respuestas
- P1: ¿Sale el CV base del recorrido? → R: **sí**. La candidatura parte del CV maestro («Tu CV completo»).
  Las tablas `cv_base` y `cv_base_versiones` se dejan de escribir; no se borra ningún dato. La calidad se
  comprueba con el eval real `cv`: si no llega al umbral, el CV base vuelve como respaldo.
- P2: ¿Hace falta un CV general para usar fuera de Horma? → R: **sí: «Tu CV completo», en PDF y sin IA**.
  Lo compone el código a partir del perfil. Se ve y se descarga; no se edita: lo que esté mal se corrige en
  el perfil.
- P3: ¿Cuántas pestañas? → R: **tres: Ofertas · Candidaturas · Perfil**. «Añadir oferta» pasa a ser un botón
  dentro de Ofertas que abre una ventana. Admin sigue aparte.
- P4: ¿Qué nombres? → R: **los ocho conceptos de RF-10.2**. «Recomendadas» pasa a llamarse «Ofertas» y «CV
  maestro», «Tu CV completo». «Compatibilidad» es la única palabra para la nota (fuera «nota» y
  «puntuación»). «Hueco» solo nombra periodos sin actividad.
- P5: ¿Puntúa sola en cuanto termina de leer el CV? → R: **no; se queda como está** (RF-8.5: al abrir
  Ofertas si ha pasado 1 h, o al guardar «Qué buscas»). Así no se gasta en usuarias que no vuelven.
- P6: ¿LangGraph? → R: **sí, por defecto en `candidatura`**. El valor por defecto del código pasa a
  `langgraph`, como ya tienen `.env`, la CI y la spec 004. `PlainFlow` se queda en los tests como
  referencia. Los demás flujos siguen lineales.
- P7: ¿Un solo agente por oferta? → R: **sí, con el eval como puerta**. `analizador-oferta` sustituye a
  `extractor-oferta`, `clasificador-oferta` y `auditor-oferta` (de 3 llamadas a 1). SI no llega al umbral
  de `ofertas` y `red-teaming`, **se vuelve a las tres llamadas de hoy**, no a dos.
- P8: ¿Qué forma tiene la entrevista de la 9b? → R: **la sesión de 20-30 minutos que se firmó en la spec
  009** (RF-9.7i), no por tandas. Se puede dejar a medias, como ya dice la spec.
- P9: ¿Audio y valoración en la 9b? → R: **después**. La 9b se hace solo con texto. El audio (Whisper) y el
  `valorador_entrevista` vuelven cuando se mida cuánto se usa la entrevista.
- P10: ¿Se retira el CV estético? → R: **sí, hasta la fase de diseños de CV**. Al subir solo quedan «CV» y
  «Carta». Los ya subidos se conservan en «Documentos subidos».
- P11: ¿Un presupuesto diario único por usuaria? → R: **sí, 1 USD al día, provisional**. Se comprueba en un
  solo sitio, al encolar. Los topes por tarea se quedan como red de seguridad. La cifra definitiva sale del
  estudio de costes, con los precios oficiales del modelo.
- P12: ¿Se aparca `clasificador-respuesta`? → R: **sí**, con su eval `respuestas`. También se aparca
  `generador-cv-base` y se borra la tarea muerta `extraer_oferta`. `clasificador-respuesta` vuelve como
  **mejora próxima de prioridad alta**, junto al aplicador autónomo de ofertas (spec 011, parte 2: envío y
  correo).

## Además, de la auditoría (aprobado por Mar el 21-nov)
Entran en la spec sin pregunta propia: landing con Google directo; subir el CV al elegir el archivo; avance
en la cabecera; bandeja «Por resolver»; una sola elección de longitud; estado de la candidatura en una sola
etiqueta; quitar los textos internos; arreglar Ofertas en blanco sin perfil; caché de la compatibilidad que
sobreviva a ediciones menores; precios oficiales del modelo; «solo los servicios encolan»; `textos.js`.

## S11 · Lo que sobra (F26)
**Firmado por Mar el 12-dic** (D-358). Sale del informe F26 (documento de trabajo, fuera del
repo). Aquí, y no en una spec nueva, porque deshace cuatro requisitos de esta: RF-10.3d, 10.10b, 10.11b y 10.11d.

### Decisiones ya tomadas (no se repreguntan)
| Decisión | Qué dice |
|---|---|
| D-354 | Se borra el código de reserva: los tres agentes de oferta sustituidos, el CV base y `HORMA_FLUJO_EN_LINEA`. Git lo conserva. Las tablas `cv_base`, aparte y con otro OK |
| D-356 | Se quita LangGraph: `candidatura` corre con `PlainFlow` (cambia P6). Fuera sus dependencias, `HORMA_FLOW_IMPL` y sus tablas |
| Encargo de Mar, 12-dic | Entran los hallazgos 1 (cola), 2 (solo Ofertas; Perfil va en la 020), 7 (`worker`) y 10 (cliente de Anthropic) |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado |
| D-358 | Mar firma el bloque S11 con sus supuestos (12-dic, ~13:01). Cambia D-356 en dos puntos: las tablas que se borran son cuatro, y los PDF ya aprobados se vacían y se rehacen |

### Comprobado en el código (12-dic, `a633528`)
- **El motor de hoy guarda mal el PDF al aprobar.** `LangGraphFlow.reanudar` no usa el estado que le pasa el
  servicio: el PDF guardado sale **sin nombre, sin contacto y sin el diseño elegido**, desde la spec 013. Al descargar
  casi no se nota, porque la pantalla pide siempre un diseño y lo compone bien al momento; pero el guardado es el que
  se adjunta al enviar (`services/aplicar.py`, `_pdfs`) y el que va en «Descargar mis datos». No ha salido ninguno: el
  envío está en modo prueba. El test que lo cubría fuerza `plain`. `PlainFlow` lo hace bien.
- **Las tablas son cuatro, no tres:** `checkpoints`, `checkpoint_blobs` y `checkpoint_writes` (copia del CV y de la
  carta) y `checkpoint_migrations` (una cuenta de versiones, sin datos personales).
- **Dos migraciones antiguas las tocan:** la 0008 las crea con la librería (sin ella, no arrancaría una base nueva) y
  la 0054 les pone RLS.
- **Salen 21 paquetes de `uv.lock`,** de 128 a 107. Uno, PyYAML, lo usan tres tests sin declararlo.
- **`SalidaAuditor` vive en `auditor-oferta`,** que se borra, pero la usa el camino de una llamada.
- **El eval `cv` mide el CV base en 13 de sus 46 casos:** 10 a 14 (los gemelos de 10, 11 y 12 sin CV base son 24, 25
  y 26) y 22 y 40 a 46. El caso 12 es el que deja `cv` sin aprobar, y falla por el verificador («Tengo inglés B1»
  frente a «Inglés B1»), no por el CV base: quitarlo sin más daría un verde falso.

### Supuestos de Opus (D-262)
| N.º | Supuesto | Por qué, y qué se descarta |
|---|---|---|
| S11-1 | La interfaz `Flow`, la pausa antes de `entregar` y `reanudar` se quedan; sale solo el `hilo` | La pausa es la línea roja «nada se entrega sin aprobar» y la usa la consola. Descartado: quitar también la interfaz, que toca diez flujos sin ganar nada |
| S11-2 | La 0008 pasa a crear las tablas con el SQL final de la librería, y una migración nueva las borra; la 0054 no se toca | Una base nueva y una antigua acaban iguales. Descartado: quitarlas de la 0008, que rompe la 0054 |
| S11-3 | La migración vacía los PDF guardados al aprobar; se componen otra vez, del mismo texto, al pedirlos | El texto aprobado no se puede editar: solo ganan nombre, contacto y diseño. Descartado: dejarlos, que adjuntaría un CV sin nombre |
| S11-4 | Una preparación que se corta empieza de cero (~0,16 USD, dentro del tope de la tarea) | En las 12 candidaturas de Mar no ha pasado nunca (D-356) |
| S11-5 | `redactor-cv` y `juez-candidatura` conservan el campo `cv_base`, siempre vacío en producción | Quitarlo cambia dos prompts y obliga a repetir el eval `cv` (~4,5 USD). Se limpia cuando se midan por otra razón |
| S11-6 | La lectura de candidaturas hechas con CV base (RF-10.3f) se queda con las tablas `cv_base` | Van juntas, con el otro OK de Mar |
| S11-7 | `clasificador-respuesta` sigue aparcado | Vuelve con el bloque G2 de la 011 (D-355); es lo único de reserva que queda, con fecha |
| S11-8 | Eval `cv`: fuera los casos 10 a 14; 22 y 40 a 46 pasan a salir del CV maestro, como en producción. Sin medida real ahora | Los 10 a 14 repiten casos o miden lo que se borra. Volver a medir los otros ocho cuesta ~1,4 USD: se deja para `evals-reales` (paso 9), y hasta entonces la última medida (46 casos, 11-dic) es de antes del cambio |
| S11-9 | Antes de quitar el caso 12, un test sin modelo fija su fallo («Tengo inglés B1») | Para que no desaparezca sin arreglarse. Si el arreglo del verificador es de pocas líneas, entra; si no, el test queda como fallo conocido |
| S11-10 | La cola: primero lo que tiene dueña; «Cómo escribes», detrás, salvo que esa dueña tenga una candidatura esperando | Sin la excepción, el CV y la carta saldrían sin su guía de estilo. Descartado: prioridades por tipo en una tabla, que nadie ha pedido |
| S11-11 | El programa de tareas periódicas pasa a una lista (nombre, cada cuánto, función), con los mismos tiempos | Son nueve copias de la misma función. Descartado: una librería de tareas programadas |
| S11-12 | `sin-cv-base` (T86 a T88) sale de `un-agente-oferta` (#3), no de `sin-langgraph` (#4), y se fusiona la última: #1 → #2 → #3 → #4 → `sin-cv-base` | Es la que menos choca: ya trae T89, T90 y T84 y `main`. Con #4 chocará en `flows/candidatura.py` (imports y `crear_grafo`), `tests/test_f4_t02` y `t03` (los borra #4), `specs/index.md` y `tasks.md`; se resuelve al traer `main` tras fusionar #4. Sin migración (las tablas `cv_base` se quedan). Descartado: apilarla sobre #4, que arrastra #1 y #2 (`gasto-*`) |
| S11-13 | RF-10.23 dice «nueve» tareas periódicas y el código tiene once (con los envíos y el buzón de la 011): la lista las lleva las once | Dejar dos fuera dejaría dos copias de la misma función. Supuesto (D-262), 16-dic |
