---
type: plan
title: despliegue-vercel — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 018 (paso 11 del PRD) — parte 1 ya, en el carril B, en tres ramas locales a 0 USD (tareas y gasto, ficheros y tamaños, seguridad, conexiones y medida); parte 2 en la semana 2, una rama de despliegue más las cuentas de Mar, con vuelta atrás y el empujón solo si la prueba lo demuestra.
tags: [plan, vercel, despliegue, cola, ficheros, limites]
status: draft
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue-vercel — Plan

Rutas relativas a `horma/`, del 6-dic. El paso 3 (carril A) toca algunos de estos archivos a la vez: se comprueban
antes de tocar. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** Vercel Queues y Workflows (beta, sin precio ni residencia en la UE; D-250); el
`worker` en el servidor (D-250); Vercel Blob o S3 (D-251); Redis o el cortafuegos de Vercel (D-257); una tabla de
reservas de gasto (basta con una tarea por dueña a la vez y mirar lo que queda al empezar); una tabla de vistas para la
ingesta (basta con la hora de inicio de la ejecución); quitar LangGraph (RT-12); una ruta y un cron por cada periódica
(bastan dos rutas); construir el empujón sin saber si sirve (D-263); un segundo proyecto de Vercel para pruebas. Lo
nuevo: dos tablas pequeñas (`cerrojos` y `limites_ritmo`), una columna en `tareas`, dos en `cv_archivos`, tres rutas
del sistema y un comando de medida.

## Arquitectura
```
Vercel Cron (cada minuto) ───────────────┐
Servidor de ingesta (cada minuto, D-250) ┴─> GET /api/sistema/cola ─> trabajar_cola(hasta) ─> procesar_una() de hoy
Vercel Cron (cada 5 min) ─> GET /api/sistema/periodicas ─> con_cerrojo ─> programadas, alertas, aplazadas, limpiar_limites
Vercel Cron (cada 5 min) ─> GET /api/sistema/lotes ─> con_cerrojo ─> lotes.avanzar
Local: worker, con su bucle de hoy ─> las mismas funciones
Empujón al encolar: solo si la prueba de T30 lo demuestra (parte 2, D-263)
```
Una llamada a la cola reclama tareas solo durante sus primeros 80 s (mientras le quedan al menos 700 s de sus 780;
`maxDuration` 800) y cada tarea tiene 700 s de plazo. Las funciones de Vercel solo hablan con Postgres por el pooler.

## Parte 1 · Rama `vercel-tareas` (T y G; RF-18.1 a 18.13)
- **Rutas:** `web/routers/sistema.py` → `web/services/sistema.py` (los routers no tocan la cola: contrato de
  import-linter). `GET /api/sistema/cola` acepta `Authorization: Bearer <CRON_SECRET>` o la clave de ingesta (la que
  el servidor ya tiene); `GET /api/sistema/periodicas` y `GET /api/sistema/lotes`, solo `CRON_SECRET`, comparado en
  tiempo constante. Sin `CRON_SECRET`, 404. Las tres se declaran con `def`, no `async def`: corren en el grupo de hilos
  y no paran las demás peticiones que atiende la misma copia.
- **Lista única de periódicas:** `web/queue/periodicas.py` con `PERIODICAS = {"periodicas": [programadas, alertas,
  aplazadas, limpiar_limites], "lotes": [lotes.avanzar]}`; cada función, en su `try` y decidiendo si le toca, como hoy
  en `worker.py:559-590`. El `worker` recorre la misma lista en su bucle; `vercel.json` (parte 2) tendrá un cron por
  grupo y otro para la cola, con un test. Las tareas programadas del envío (spec 011, RF-11.35) entran en `periodicas`.
- **Cerrojos:** tabla `cerrojos (nombre text primary key, hasta timestamptz)`, solo del sistema (RLS). `tomar` es un
  `insert … on conflict do update … where cerrojos.hasta < now() returning`, con 15 min de caducidad; `soltar` pone
  `hasta = now()`. `web/repositories/cerrojos.py`.
- **Cola** (migración `s18_cola`): `reclamar_tarea(max_a_la_vez)` pasa a `plpgsql`. (1) `pg_advisory_xact_lock` con
  una constante: una reclamación a la vez, así el tope es exacto (se suelta al confirmar; vale con pooler). (2) Las «en
  curso» con `actualizada_en` de hace más de 15 min vuelven a «pendiente» (RF-18.4). (3) Si ya hay `max` en curso, no
  reclama. (4) Toma la pendiente más antigua (`order by id`, `for update skip locked`) cuya dueña no tenga otra en
  curso; dueña = `usuaria_id` o, en `procesar_oferta`, la dueña de la oferta; sin dueña (tareas del sistema), sin esa
  condición. (5) Suma el intento y anota `actualizada_en = now()`. Cada paso y cada tanda ya actualizan
  `actualizada_en`. Columna nueva `tareas.trozos int default 0`.
- **Plazo:** `llm/metricas.capturar(tope, hasta=None, al_cerrar=None)` guarda la hora límite; `llm/gateway.completar`
  lanza `PlazoAgotado` si quedan menos de 30 s y pasa como `timeout` lo que quede (sin pasar de `LLM_TIMEOUT_S`).
  `worker.procesar_una(engine, hasta=None)`: `PlazoAgotado` → «pendiente», devuelve el intento y suma un trozo; al
  décimo, «error» con «no avanza».
- **Candidatura:** `LangGraphFlow.run(estado, hilo=…, seguir=False)`. Con `seguir` y un hilo a medias que no está en
  la pausa, `invoke(None)` desde el último punto guardado; si no, como hoy. `PlainFlow` lo ignora. `_Candidatura`
  pasa `seguir=intentos > 1 or trozos > 0`; el avance cuenta los pasos ya hechos para que la barra no se pare. Toca
  `flows/grafo.py`, como el bloque R de la 013: va después de fusionarlo.
- **Lotes:** `queue/lotes.avanzar(…, maximo=300, hasta)` se para al llegar a 300 o a la hora; lo no recogido sigue
  «en lote» (solo salen las guardadas o con error), así que la llamada siguiente continúa.
- **Despertador:** `horma ingestar --escuchar` arranca un hilo que llama a `/api/sistema/cola` cada
  `HORMA_DESPERTAR_CADA_S` con su clave (0, apagado; 60 en el servidor), espera la respuesta hasta 800 s y no lanza
  otra mientras siga la anterior. El bucle de las pasadas (`ingesta/__init__.py:70-90`) no se toca.
- **Cola parada:** `alertas` suma una comprobación: pendiente más antigua de más de 5 min y ninguna en curso → alerta a
  la administradora, sin datos personales, con el aviso de repetición que ya usan las demás.
- **Gasto:** `gateway.completar` registra cualquier excepción del proveedor (`cerrar("error")`) antes de relanzarla.
  `procesar_una` pasa a `capturar` un `al_cerrar(llamada)` que, en una transacción corta, guarda la llamada en
  `llm_llamadas` y la suma al coste de la tarea (`horma.llm` sigue sin tocar la base, RT-02). Al acabar, otra
  transacción guarda el resultado y marca «hecha»; si falla, «error» o «pendiente» con el motivo. Nunca relanza: el
  bucle del `worker` y la ruta siguen. Al empezar, el tope de la tarea es el menor entre su tope restante y
  `presupuesto.restante_hoy(dueña)`; por debajo de `MIN_USD`, termina con `presupuesto.TEXTO` sin llamar al modelo.
- **Ajustes nuevos** (`config.py`, `.env.example` y `.env.produccion.example`): `CRON_SECRET`,
  `HORMA_DESPERTAR_CADA_S`, `PLAZO_TAREA_S` (700), `MAX_TAREAS_A_LA_VEZ` (5).

## Parte 1 · Rama `vercel-ficheros` (F; RF-18.14 a 18.20)
- **Migración `s18_cv_contenido`:** `cv_archivos.contenido bytea` y `huella text` (sha256), índice
  `(usuaria_id, huella)`; `ruta` pasa a admitir nulo. La RLS de `cv_archivos` ya los protege.
- **`web/services/almacen.py`:** `guardar(s, cv_id, contenido)`, `leer(s, cv_id)` y `borrar(s, cv_id)`; la única
  pieza que toca `contenido` (D-251). Mudarse a un almacén de ficheros sería cambiar solo esta pieza.
- **`services/cv.py`:** escribe por el almacén en la misma transacción (fuera los `unlink` de compensación);
  `_ya_subido` compara `huella`; `archivo()` devuelve bytes. `routers/cv.py`: `Response` con el mismo tipo y la misma
  `Content-Disposition` que hoy. `services/paginas_pdf.py`: `PdfDocument` con bytes.
- **Un fichero por petición:** `/api/cv/lote` admite uno y el campo `seguiran`. Con `seguiran`, la versión del perfil
  queda «en espera», el mecanismo de los dudosos (RF-10.18e); la última petición, o `cerrar`, lanza el único
  `perfilar`. La web (`static/`) mira el tamaño antes de enviar, los manda seguidos y junta las respuestas: mismos
  textos y mismo tope de 5. Cualquier 413, sea JSON o no, da el texto de «4 MB». `MAX_CV_BYTES` = 4 MB y `main.py`
  admite 4 MB más el margen en las dos rutas de subida.
- **Mudanza:** `horma cv mudar` (CLI): cada fila con `ruta` y sin `contenido` se lee, se guarda y se le calcula la
  huella; no borra ficheros y se puede repetir. Se corre en la base local de Mar al fusionar la rama, con su OK, y
  ella mira sus CV en el lote de T24. Quitar `ruta`, `RUTA_ARCHIVOS`, `carpeta()` y el volumen `horma_archivos` va en
  la parte 2 (T25b): primero se añade, después se quita.
- **Ingesta en trozos:** `POST /api/ingesta/ejecuciones/{id}/vistas` y `…/retiradas`, hasta 10.000 por petición;
  llaman a `repo_vigencia.vistas` y `con_410` al llegar. En `/fin` quedan el embudo, los números y los tablones;
  `pasada_completa` suma ausencias a lo que tiene `vista_ultima` anterior al inicio de la ejecución, en vez de mirar la
  lista. `GET …/conocidas?desde=&limite=20000`, por páginas. `ingesta/api.py` trocea y pagina. `MAX_CIERRE_INGESTA`
  baja a 4,5 MB.
- **Aviso de Apify:** no hace falta hoy. T40 de la 014 (en `main`, #75) llama a `run-sync-get-dataset-items` desde el
  servidor de ingesta y espera el resultado; no hay aviso web. RF-18.19 entra si el paso 5b lo cambia.
- **Paquete:** `scrapy` pasa de `dependencies` a un grupo opcional `ingesta`, como `navegador` (Playwright); la imagen
  del ingestor instala los dos y Vercel solo el principal. Ningún módulo de `horma/web` importa Scrapy ni
  `horma.ingesta` (comprobado el 7-dic); el test lo vigila.

## Parte 1 · Rama `vercel-seguridad` (S y M; RF-18.21 a 18.25)
- **`APP_ENV`:** `produccion` de fábrica; un validador solo admite `development` y `produccion`. `.env.example`, el
  `.env` de la CI y el `.env` de la Horma de Mar dicen `development` (sin él, su Horma local exigiría HTTPS y no
  podría entrar). Los tests que crean `Ajustes(_env_file=None)` lo pasan explícito. `arranque.problemas_de_arranque`
  pide también `CRON_SECRET` (32 caracteres o más, no de ejemplo).
- **IP:** `HORMA_CABECERA_IP` (vacío: la conexión). Con valor, el primer elemento de esa cabecera; si falta, la
  conexión y un aviso en el registro.
- **Límites (D-257):** `web/limites.py` conserva la interfaz `permitir(clave, limite, ventana)` y guarda en Postgres:
  tabla `limites_ritmo (clave text, en timestamptz)` con índice `(clave, en)`. Por clave: cerrojo de transacción,
  borrar lo viejo, contar e insertar si cabe (ventana deslizante, como hoy). La IP entra como HMAC-SHA256 con una clave
  derivada de `SESSION_SECRET` (`HMAC(SESSION_SECRET, "limites")`). `auth/claves.py` usa el mismo. `limpiar_limites`
  borra lo de más de una hora.
- **Conexiones:** `db.py` con `pool_size=DB_CONEXIONES` (3), `max_overflow=0`, `pool_timeout=10`, `pool_recycle` y
  `prepare_threshold=None` si `DB_SENTENCIAS_PREPARADAS=false`. `checkpointer.py` sin `_cache`: un `with` abre la
  conexión para cada uso (`_Candidatura`, `_entregar`, `borrar_hilo`) y la cierra.
- **Medida:** `horma medir duraciones` lee `tareas` y `llm_llamadas` (suma de `latencia_ms` por tarea; una llamada
  del `matcher` es una tanda) y da mediana, percentil 90 y máximo. Solo lee: 0 USD.

## Parte 2 · Rama `vercel-despliegue` y cuentas (RF-18.26 a 18.35)
- **Código (0 USD, antes de ninguna cuenta):** punto de entrada con `app = crear_app()` donde Vercel lo busque;
  `vercel.json` con la región, `maxDuration` 800, tres crons (`cola`, cada minuto; `periodicas` y `lotes`, cada 5),
  las cabeceras de `/static/(.*)` y `git.deploymentEnabled: false` (ninguna rama se publica sola); `.vercelignore`
  (tests, evals, docs, datos). Tests: cada grupo de periódicas tiene su cron y su ruta; las cabeceras coinciden con
  `main.py`; la región no es la de fábrica; el despliegue automático está apagado.
- **Publicar:** `.github/workflows/desplegar.yml`. Al entrar en `main`: `alembic upgrade head` con el migrador del
  entorno `produccion` de GitHub (conexión directa, cifrada y con el certificado verificado) y después
  `vercel deploy --prod` de ese mismo commit (`github.sha`), con el token de Vercel guardado en ese entorno. Si la
  migración falla, no se publica. Antes de una migración que cambie datos, copia de la base (a mano, con 🛑).
- **Vuelta atrás:** la instantánea de Vercel, a un clic; conserva los cron y el `CRON_SECRET` de la versión a la que
  vuelve. Funciona porque las migraciones solo añaden.
- **Quitar lo viejo (T25b), tras el OK de Mar en T24 y en dos versiones:** primero el código deja de usar `ruta`,
  `RUTA_ARCHIVOS`, `carpeta()` y el volumen `horma_archivos` (sale del `docker-compose`; Docker no borra sus
  ficheros); después, la migración que quita la columna. Así la versión anterior nunca pide una columna que ya no está.
- **Base:** conexión con `sslmode=verify-full` y el certificado del proveedor en Vercel, en GitHub y en las
  herramientas. Admite cualquier origen (Vercel y GitHub no tienen IP fija): se escribe en el registro del RGPD.
- **Cuentas, en este orden (cada una con 🛑):** base de producción y sus comprobaciones; Vercel Pro, con su contrato
  de encargo, el dominio, Google y Sentry; servidor de ingesta. Después, las comprobaciones en producción con datos
  inventados, la copia restaurada y, tras T50, la mudanza. La base y el entorno de pruebas, en la puerta del paso 9.
- **Servidor de ingesta:** Docker con `ingestor` e `ingestor-navegador`, una clave de ingesta nueva y el despertador a
  60 s; la ingesta del servidor, apagada hasta la mudanza (si no, lo que entre se perdería al restaurar). Clave SSH,
  sin `root`, cortafuegos (solo SSH), `unattended-upgrades` y `.env` con permisos 600. Cambiar la clave de ingesta:
  crear la nueva, ponerla en el servidor y retirar la vieja (la API admite varias). El navegador del envío (D-256)
  entra cuando exista (spec 011, parte 2).
- **Empujón (T31, solo si T30 lo demuestra):** `tareas.encolar` marca `s.info["empujar"]`; un `after_commit` de la
  sesión (`web/empujon.py`) llama a `HORMA_EMPUJON_URL` con `CRON_SECRET`, con 1 s de espera y sin mirar la respuesta.
  Vacío, apagado.

## Costes
| Concepto | Coste |
|---|---|
| Parte 1 | 0 USD: sin modelo (tests simulados) y la medida solo lee |
| Vercel Pro | 20 USD al mes; cron y tareas, dentro de su crédito [E, F16] |
| Base de producción (D-233) | ~12 USD al mes (Supabase, 25 USD, si falla una comprobación) |
| Servidor de ingesta (D-232) | 5,49-9,99 EUR al mes |
| Sentry | 0 hasta 5.000 errores al mes (F14) |
| Comprobaciones en producción (T30) | Sobre de 1 USD de modelo [E]: unas candidaturas y una recomendación con datos inventados |
| **Total desde la semana 2** | ~40-55 USD al mes (F14), un mes antes que con D-252 (D-261) |
| Base de pruebas (D-258), en el paso 9 | 0 (Aiven gratuita); ~12 USD al mes si no sirve |

## Orden
Parte 1, ya, en el carril B (D-260), a la vez que el paso 3: `vercel-tareas` → `vercel-ficheros` →
`vercel-seguridad`, un PR cada una. Primero las tareas, que son el riesgo mayor y las usan los pasos 6 y 7 (T06, tras
fusionar el bloque R de la 013); después los ficheros, que necesita el paso 4; al final `APP_ENV`, que toca los tests
y la CI. Parte 2, en la semana 2 (14 a 20-dic, D-261): `vercel-despliegue` y las cuentas; la mudanza, tras cerrar T50
(15-dic). Estimación de F17: 3 días la parte 1 y 2 la parte 2 [E].
