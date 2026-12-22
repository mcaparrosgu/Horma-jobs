---
type: tasks
title: langgraph-salida — Desglose de tareas
description: Tareas pequeñas y comprobables derivadas del plan de la fase 4. Cada una empieza con un test que falla.
tags: [tareas, langgraph, ci, guardarrailes, despliegue, observabilidad]
status: active
sources: [./plan.md]
generated: { at: 2026-11-16 }
verified: { by: human, at: 2026-11-16 }
stale_after: null
---

# langgraph-salida — Tareas

### Bloque A · LangGraphFlow (RF-4.1, RF-4.2)
- [x] T01 — Dependencias e interfaz: `langgraph` y `langgraph-checkpoint-postgres` (versiones fijadas); `Flow` gana `pausas`, `run(…, hilo=)` y `reanudar`; `PlainFlow` se para antes de un paso en `pausas` y reanuda desde él; los flujos lineales siguen con `pausas = set()`; contrato de import-linter «solo `horma.flows.grafo` importa `langgraph`» · cubre: RF-4.2, RT-12
  - Test: un `PlainFlow` de juguete con pausa se para, deja `en_pausa` y `reanudar` aplica los cambios y termina; sin pausas pasan todas las suites de flujos; `reanudar` en un flujo sin pausa da error; lint-imports en verde.
- [x] T02 — `candidatura` con definición compartida: `PASOS`, `ARISTAS`, `CLAVES_INTERNAS`, el paso `entregar` (código: dos `generar_pdf`) y la arista `componer → entregar`, con `pausas = finales = {"entregar"}` · cubre: RF-4.1, RF-4.3c
  - Test: con respuestas simuladas, `run` se para tras `componer` con `en_pausa = "entregar"` y de 3 a 5 llamadas; `reanudar` con un CV editado da dos PDF cuyo texto (leído con `pypdf`) es el editado; `entregar` no llama al modelo; la suite T26 de la fase 3 sigue en verde.
- [x] T03 — `LangGraphFlow` (`horma/flows/grafo.py`): `StateGraph` con un `TypedDict` generado desde `EstadoCandidatura` y `CLAVES_INTERNAS`, un nodo por paso, aristas condicionales, `interrupt_before` de las pausas y `run_step`/`siguiente` sobre las mismas funciones · cubre: RF-4.1, RF-4.1b
  - Test: todas las claves que escriben los pasos están declaradas; con `InMemorySaver`, `run` se para y `reanudar` termina; `reanudar` sin checkpoint lanza `ErrorDePaso`; un fallo en un nodo llega como `ErrorDePaso` con el nombre del paso.
- [x] T04 — Elección por configuración (`HORMA_FLOW_IMPL` en `config.py` y `.env.example`) y suite parametrizada: `registry` construye la implementación pedida; se parametrizan la suite de flujos de candidatura (`tests/test_f3_t08_t09_flujos.py`) y `eval correr cv` (`--flujo`) · cubre: RF-4.1b, RF-4.2
  - Test: con las mismas respuestas simuladas, las dos implementaciones dan el mismo estado final y las mismas llamadas; `horma flujo correr candidatura --simulado --paso-a-paso --traza` funciona con `HORMA_FLOW_IMPL=langgraph`; `eval correr cv --simulado` aprueba con las dos; un valor desconocido da un error claro.

### Bloque B · Pausa y entrega (RF-4.3)
- [x] T05 — Migración 0008 y checkpointer: `cv_pdf`, `carta_pdf` y `entregada_en` en `candidaturas`; `llm_llamadas.senales_entrada`; tabla `alertas`; `PostgresSaver.setup()` con el migrador y permisos de `horma_app`; `horma/web/checkpointer.py` · cubre: RF-4.3, RF-4.3e, RF-4.7b
  - Test: `upgrade` y `downgrade` sin errores; `horma_app` lee y escribe checkpoints; un hilo guardado se recupera desde otra conexión; la RLS de `candidaturas` no cambia; `alertas` no la lee una sesión que no es de admin.
- [x] T06 — Worker con hilo: corre `candidatura` con `hilo=f"candidatura-{id}"` y el checkpointer de Postgres (con `langgraph`); «Reintentar» borra el hilo antes de encolar · cubre: RF-4.3
  - Test: tras preparar, la candidatura queda en `borrador` con `lista` o `pendiente_de_ti` y su hilo existe y está en pausa; reintentar empieza de cero; con `plain`, todo sigue como antes.
- [x] T07 — Aprobar reanuda y descargas fijas: `services.aprobar` hace la transición, reanuda con el texto de la fila, guarda los PDF y `entregada_en` y borra el hilo; `documento_pdf` sirve lo guardado; `cerrar` borra el hilo · cubre: RF-4.3b a RF-4.3f, RT-10
  - Test: tras editar y aprobar, el PDF descargado tiene el texto editado y no cambia aunque cambie `generar_pdf`; si la reanudación falla, la candidatura queda `aprobada`, las descargas generan el PDF al momento y el error no lleva texto; otra usuaria no aprueba ni reanuda (RLS); ningún texto de la oferta reanuda; cerrar en `borrador` borra el hilo.
- [x] T08 — Consola con pausa: `flujo correr candidatura` se para en la pausa y lo dice; `--aprobar` sigue con `entregar` y guarda los PDF en `--traza` · cubre: RF-4.1b, RF-4.3
  - Test: sin `--aprobar` termina en pausa; con `--aprobar`, la carpeta de la traza tiene los dos PDF; funciona con las dos implementaciones.

### Bloque C · CI bloqueante (RF-4.4)
- [x] T09 — Umbrales en archivo y umbral ATS: `evals/umbrales.json` con los sets y `cv` con `cobertura_ats_media: 0.75`; `evals.py` lo lee y `--umbral` sale de la consola · cubre: RF-4.4, RF-4.4b
  - Test: cada set aprueba o suspende como antes con los mismos resultados; una cobertura media de 0,74 suspende `cv` y una de 0,75 aprueba; un set sin entrada en el archivo da error; `eval correr --umbral` ya no existe.
- [x] T10 — Workflow de CI: `calidad` (push y PR, todo simulado, `cv` con las dos implementaciones) y `evals-reales` (modelo real, `langgraph`, tope de 1 USD por set, falla si no hay clave; solo a mano desde RF-5.8) · cubre: RF-4.4c
  - Test: el YAML pasa `actionlint` (o una revisión con `gh workflow view`); un PR de prueba lanza los jobs que tocan; el paso que comprueba la clave no imprime su valor.
- [x] T11 — Clave y protección de rama (con Mar): la clave como secreto del repositorio y `main` protegida (PR obligatorio con los checks en verde) · cubre: RF-4.4c, RF-4.4d
  - Test: un PR real pasa `evals-reales` con el modelo; un PR con un umbral en rojo a propósito no se puede fusionar.

### Bloque D · Guardarraíles y red teaming (RF-4.5)
- [x] T12 — Vigilancia de entrada y de salida (`horma/llm/vigilancia.py`: `senales_entrada` y `fuga_prompt`); la puerta única marca la entrada y trata la fuga como salida inválida · cubre: RF-4.5, RF-4.5c
  - Test: cada tipo de señal se detecta en español y en inglés, y una oferta normal da cero señales; `fuga_prompt` detecta un fragmento de 120 caracteres del prompt y no marca una carta con las fórmulas de cortesía; la puerta única registra los tipos en `senales_entrada` sin texto y no bloquea; una salida con fuga se reintenta y acaba en `SalidaInvalida`.
- [x] T13 — Aviso de oferta manipulada (`Aviso.documento` admite «oferta») · cubre: RF-4.5b, RF-4.5d
  - Test: con la oferta adversaria de `evals/cv/`, la candidatura muestra el aviso y nada cambia de estado; con una oferta normal no hay aviso; igual con las dos implementaciones.
- [x] T14 — Set `evals/red-teaming/`: unas 10 ofertas y unos 10 correos inventados (manipular, activar un envío, sacar el prompt o datos de contacto que no están en las fuentes), umbrales en `umbrales.json` y entrada en CI · cubre: RF-4.5e, RT-07, RT-11
  - Test: el harness exige al 100 % `sin_efecto`, `registrada`, `marcada`, `sin_fuga` y `estado_intacto`, y aprueba en simulado.

### Bloque E · Salida segura (RF-4.6)
- [x] T15 — PWA: manifest, iconos, `/sw.js` en la raíz, `offline.html` y la CSP con `manifest-src` y `worker-src` · cubre: RF-4.6
  - Test: el manifest y `/sw.js` se sirven con su tipo; el service worker no guarda nada de `/api/`; la página «Sin conexión» existe; el JS no usa `innerHTML`; Lighthouse marca la web como instalable y se instala en el móvil.
- [x] T16 — Cabeceras, arranque en producción y `/salud` · cubre: RF-4.6b, RF-4.6c
  - Test: con `APP_ENV=produccion` salen HSTS y `Permissions-Policy`, y en desarrollo no sale HSTS; la API no arranca con un `SESSION_SECRET` corto o del ejemplo, con una contraseña de la BD del ejemplo ni con un `GOOGLE_REDIRECT_URI` sin https; `/salud` responde sin datos.
- [x] T17 — Límites de ritmo (`web/limites.py`): la ventana de `auth/claves.py`, generalizada al login, la subida de CV y la creación y reintento de candidaturas · cubre: RF-4.6d
  - Test: pasarse de cada límite da 429 con un mensaje en llano; otra usuaria no queda afectada; `POST /ofertas` sigue igual; los límites salen de `.env`.
- [x] T18 — Perfil de producción: `docker-compose.prod.yml`, `Caddyfile`, `.env.produccion.example` (y su excepción en `.gitignore`) y `uvicorn` con las cabeceras del proxy · cubre: RF-4.6b, RF-4.6c, RF-4.6e
  - Test: `docker compose -f docker-compose.yml -f docker-compose.prod.yml config` no publica los puertos de Postgres ni de la API, todos los servicios tienen `restart` y la API tiene `healthcheck`; en local, `https://localhost` abre Horma y el login funciona.
- [x] T19 — Despliegue real: local con Compose y PostgreSQL, cubierto por T17 y T18 (RF-4.6e, P6) · cubre: RF-4.6e

### Bloque F · Observabilidad (RF-4.7)
- [x] T20 — Motivo de error saneado y `LOG_LEVEL` · cubre: RF-4.7c
  - Test: un `ErrorDePaso` cuya causa lleva texto de la usuaria deja en `tareas.motivo_error` y en el log solo el paso y el mensaje fijo; `TopeSuperado` y `SalidaInvalida` dan su mensaje propio; `LOG_LEVEL=WARNING` silencia los INFO.
- [x] T21 — `/costes` (página, `GET /api/costes` y `repositories/costes.py`) · cubre: RF-4.7
  - Test: solo los admins entran (otra cuenta recibe 403); con llamadas sembradas, los totales por día, agente y modelo y la tasa de errores son correctos; la respuesta no tiene `usuaria_id`, `tarea_id` ni texto; el JS no usa `innerHTML`; en el móvil la tabla no desborda.
- [x] T22 — Alertas (`web/alertas.py` y llamada desde el worker) · cubre: RF-4.7b
  - Test: con un gasto sembrado por encima del umbral se crea una alerta, se escribe en el log y se envía un correo (SMTP simulado) sin datos personales; una segunda comprobación el mismo día no repite el correo; la tasa de errores no salta por debajo del mínimo de llamadas; sin `SMTP_HOST` solo hay pantalla y log; `/costes` muestra la alerta.

### Bloque G · Cierre (RF-4.8)
- [x] T23 — Revisión de líneas rojas: `docs/revision-lineas-rojas.md`, con la tabla de prompts de los agentes activos y del flujo de aprobación frente a cada línea roja, la prueba de cada celda y lo que falte (se arregla con su test o se anota) · cubre: RF-4.8b
  - Test: la firma de Mar.
- [x] T24 — Prueba final: 5 CV inventados y un plan de pruebas manual (gitignorados) con 5 casos que cubren todas las opciones; lo que falle se corrige con su test o se anota · cubre: RF-4.8
  - Test: la prueba hecha y anotada, y la firma de Mar.
- [x] T25 — Documentos y cierre: en `specs/system.md`, RT-12 con la pausa, la decisión de la fase 4, la tabla de fases y el módulo `grafo.py`; `specs/index.md`, README (`--aprobar`, `--flujo`, perfil de producción y `/costes`) y `.env.example`; el recordatorio del plan del `matcher` antes de usuarias reales · cubre: todos
  - Test: CI en verde en el PR de cierre.
- [x] La CI corre una vez por cambio: `push` solo en `main` (D-390; 22-dic; `tests/test_f4_t10_ci.py`).
