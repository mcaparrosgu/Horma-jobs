---
type: clarifications
title: despliegue-vercel — Aclaraciones
description: Decisiones que sostienen la spec 018 (paso 11 del PRD) — D-221, D-232, D-233, D-248, D-250 a D-252, D-256 a D-258 y D-260 a D-263 —, lo aplicado y lo descartado de la revisión externa (7-dic), el inventario de F16 comprobado en el código y los supuestos de Opus. Pendiente de firma.
tags: [clarify, vercel, despliegue, cola, ficheros, limites]
status: draft
sources: [../prd.md, ../system.md, ../011-aplicacion-autonoma/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue-vercel — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en los informes F16 y F17 (`docs/investigacion/`), documentos de trabajo fuera del
repo. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| D-221 | Todo vale con usuarias reales y cobrando: nada que haya que deshacer al abrir |
| D-232 | La lectura larga de ofertas, en un servidor pequeño alquilado aparte de Vercel (Hetzner u OVH), siempre encendido |
| D-233 | Base en un Postgres gestionado de la UE, ~12 al mes (Aiven en Fráncfort o Scaleway en París). Al contratar se comprueban copias diarias, pooler desde Vercel y contrato de encargo; si falla algo, Supabase en Irlanda (25 USD) |
| D-248 | Toda la lectura de ofertas corre en el servidor de ingesta; Vercel se queda la web, la API y las tareas cortas con cron |
| D-250 | Sin `worker`, las tareas las hacen funciones de Vercel con un cron cada minuto; el servidor de ingesta llama cada minuto a la misma ruta (segundo despertador), sin contraseña de la base ni clave del modelo. La cola de Postgres sigue. El empujón al encolar, matizado por D-263 |
| D-251 | Los CV de la usuaria, en Postgres, detrás de una sola pieza (`almacén`); 4 MB por CV y un fichero por petición |
| D-252 | Paso 11 en dos partes: preparar (0 USD) y desplegar (~40-55 USD al mes). Su orden lo cambian D-260 y D-261 |
| D-256 | El navegador del envío, en el servidor de ingesta, en un contenedor que pide cada envío a la API con su clave; cambia RF-11.35d |
| D-257 | Los cinco límites de ritmo, en un contador en Postgres; la IP, seudonimizada, y nada guardado más allá de su ventana |
| D-258 | Base del entorno de pruebas: la gratuita de Aiven; si no sirve, una de pago (~12 USD al mes). Llega con el paso 9 (D-261) |
| D-260 | Dos carriles de construcción; la 018 va en el B, a la vez que el paso 3 |
| D-261 | Se despliega en la semana 2 (14 a 20-dic), solo con la cuenta de Mar; comprobaciones en producción con datos inventados y copia restaurada en el Postgres local; la base de pruebas, en la puerta del paso 9 |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado; un lote de pruebas al cerrar cada paso; un sobre de gasto por paso |
| D-263 | Revisión externa (7-dic): 12 mejoras aplicadas y 4 descartadas; el empujón pasa a la parte 2 y se construye solo si la prueba en Vercel demuestra que funciona |

## Revisión externa (7-dic, D-263)
Dieciocho sugerencias de una revisión independiente del borrador del 6-dic (F17, anexo). Se aplican en doce grupos:

| # | Qué | Dónde |
|---|---|---|
| 1 | El gasto de cada llamada al modelo se guarda al terminarla, no al final de la tarea | RF-18.12, T09 |
| 2 | El cron de Vercel solo corre en producción: las comprobaciones, en producción con datos inventados; en pruebas, las rutas a mano | RF-18.28, T27, T30 |
| 3 | Vuelta atrás con un clic; ninguna rama se publica sola; se publica el commit que migró; copia antes de cambiar datos | RF-18.30, 18.31, T25 |
| 4 | Las tareas sin dueña se reclaman (el cerrojo por dueña las dejaba colgadas); el tope de 5 es exacto con dos reclamaciones a la vez | RF-18.8, T02 |
| 5 | Pasarse del plazo no gasta intento; 10 trozos como mucho | RF-18.5, T05 |
| 6 | Cerrojos de 15 min como mínimo, más que la vida de una función | RF-18.3, T03 |
| 7 | Tres crons en vez de siete: las cuatro periódicas cortas, en una ruta; la vuelta a la cola, dentro de cada reclamación | RF-18.2, 18.4, T02 a T04, T25 |
| 8 | Scrapy sale del paquete de la función | RF-18.20, T16b |
| 9 | Base con conexión cifrada y certificado verificado; por escrito, que admite cualquier origen | RF-18.27, T26 |
| 10 | La web avisa de «4 MB» antes de enviar; cualquier 413, el mismo texto | RF-18.16, T12 |
| 11 | Servidor de ingesta endurecido; alerta si la cola se para | RF-18.10, 18.32, T08b, T29 |
| 12 | Despertador en su hilo; rutas síncronas; IP «seudonimizada»; umbral de la cola aclarado (80 s); criterios de aceptación completos | RF-18.1, 18.9, 18.22; criterios |

**Empujón (sugerencia 9):** pasa a la parte 2 y se construye solo si T30 demuestra que sirve (RF-18.34, T31).

**Descartadas (4):**
- Dejar sin borrar la columna `ruta`: se quita, en una versión posterior (T25b).
- Dar prioridad a las tareas con usuaria: se sigue el orden de llegada, como hoy.
- Un segundo proyecto de Vercel solo para pruebas: con D-261 no hay entorno de pruebas hasta el paso 9.
- Un límite de ritmo aparte para peticiones sin IP: Vercel pone siempre la cabecera; si falta, la conexión y un aviso.

## Inventario de F16 comprobado en el código
F16, apartado 3, línea a línea, sobre `main` del 6-dic (865bb02). Rutas relativas a `horma/`.

| F16 | Qué | En el código | Lo que F16 no decía |
|---|---|---|---|
| 1 | `worker` en bucle infinito | ✅ `web/queue/worker.py:603` | — |
| 2 | Tarea cortada, «en curso» para siempre | ✅ `reencolar_interrumpidas` solo al arrancar (`worker.py:595`) | Devuelve todas las «en curso», también las vivas: con varias funciones no sirve. `reclamar_tarea` no anota la hora (migración 0001); `tareas.actualizada_en` ya existe (0020). `tareas.usuaria_id` admite nulo (0002): hay tareas sin dueña |
| 3 | CV en disco | ✅ `web/services/cv.py:76,197,286`; `web/routers/cv.py:126,147`; `web/services/paginas_pdf.py:15,25` | Los repetidos se detectan leyendo los ficheros (`cv.py:120-127`) |
| 4 | 5 MB por CV y lote de 5 (25 MB) | ✅ `config.py:42`; `cv.py:97`; `web/main.py:81-86` | — |
| 5 | Límites en memoria | ✅ `web/limites.py` | El de `POST /ofertas` por clave usa el mismo contador (`web/auth/claves.py:40`) |
| 6 | Conexiones | ✅ `web/db.py:17` (grupo por defecto, hasta 15); `web/checkpointer.py:36-44` (una fija por proceso) | El checkpointer prepara todas las sentencias (`prepare_threshold=0`, `:32`) y SQLAlchemy con `psycopg`, desde la quinta: chocan con un pooler que no las admita |
| 7 | `APP_ENV` vale `development` por defecto | ✅ `config.py:10`; `main.py:52-53` | Un valor que no sea `development` ni `produccion` arranca sin las comprobaciones de producción ni HSTS |
| 8 | IP del proxy | ✅ `limites.py:42`; hoy la corrige `--proxy-headers` (`docker-compose.prod.yml`) | — |
| 9 | Región por defecto en EE. UU. | No es código | — |
| Menor | Dos avisos del cron a la vez | ✅ `programador.comprobar` y `lotes.avanzar` sin cerrojo; nada impide dos ejecuciones pendientes de una fuente | — |
| Menor | Tres fallos de gasto (`mejoras-futuras.md`, 2b) | ✅ `llm/gateway.py:97` solo registra tiempo agotado y conexión; `worker.py:516-521` registra el gasto en la misma transacción que el guardado; `web/services/presupuesto.py:24` mira lo que queda solo al encolar | El gasto se registra al final de la tarea (`worker.py:497` y `:516`): si la función muere, se pierde |
| Menor | 24 min por llamada en el peor caso | ✅ `config.py:21-22` (240 s × 3) y `gateway.py:88` (2 vueltas) | — |
| Menor | `candidatura` empieza de cero | ✅ `flows/grafo.py:65` (`delete_thread`) | — |
| Menor | Alertas por SMTP | ✅ `web/alertas.py:46` | — |
| Menor | Estáticos y sus cabeceras | ✅ `main.py:97` y `:116` | — |
| Menor | Registros | ✅ salen por la salida estándar (`logs.py`); el gasto, en `llm_llamadas` | — |
| Nueva | Peticiones de la ingesta de más de 4,5 MB | El cierre de una pasada admite 16 MB (`main.py:44`; `vistos` y `retiradas`, hasta 100.000 cada una, `web/routers/ingesta.py:110-112`); `GET …/conocidas` devuelve toda una fuente (`web/repositories/ingesta.py:74-80`) | Con D-248, el servidor habla con la API de Vercel: fallaría con las fuentes grandes |
| Nueva | Scrapy en las dependencias principales (`pyproject.toml:28`; Playwright ya es opcional, `:33`) | Ningún módulo de `horma/web` importa Scrapy ni `horma.ingesta` (comprobado el 7-dic) | Engorda el paquete y el arranque en frío |
| Sin tocar | FastAPI, cookie firmada, Google, cabeceras de la API, `SKIP LOCKED`, PDF en memoria (`tools/generar_pdf.py:122`), `assets/` en el paquete | ✅ | `config/` está fuera del paquete, pero solo lo leen la ingesta, la CLI y las migraciones. Horma no usa `/tmp` fuera de la ingesta: el tamaño de `/tmp` (F16, apartado 10) no importa |

## Supuestos de Opus (sin pregunta; corrígelos al firmar)
Consecuencias técnicas con una sola salida razonable (D-262). Todas siguen valiendo con usuarias y cobrando (D-221).
- **Región:** la de la base (`fra1` con Aiven en Fráncfort; `cdg1` con Scaleway en París); se fija al contratar.
- **Conexiones:** pooler del proveedor en modo transacción, 2-3 conexiones por copia, 10 s de espera como mucho y
  sentencias preparadas apagables por ajuste. El checkpointer abre conexión al usarse y la cierra.
- **Cerrojos:** una tabla pequeña con caducidad de 15 min. Descartado `pg_advisory_lock` de sesión: con un pooler en
  modo transacción la sesión no es de quien la pidió.
- **Reclamar:** un cerrojo de transacción con una constante hace las reclamaciones de una en una (milisegundos cada
  una): el tope de 5 es exacto y la regla «una por dueña» es una consulta, sin cerrojo por dueña, así que las tareas
  sin dueña no se quedan fuera. Orden de llegada, como hoy.
- **Rutas del sistema:** `GET /api/sistema/cola`, `/periodicas` y `/lotes` (Vercel Cron llama por `GET`), síncronas.
  La de la cola admite `CRON_SECRET` o la clave de ingesta que el servidor ya tiene: ningún secreto nuevo en el
  servidor. Las periódicas, solo `CRON_SECRET`. Sin `CRON_SECRET` configurado responden 404: en local las hace el
  `worker`. Se descarta `/api/tareas/<nombre>`: choca con `GET /api/tareas/{tarea_id}`.
- **Umbral de la cola:** una llamada reclama durante sus primeros 80 s; cada tarea, 700 s de plazo. Con un cron y un
  despertador cada minuto no hace falta que una llamada siga reclamando hasta el final.
- **Varias tareas a la vez:** cinco como máximo (ajuste; NFR-07 pide cinco usuarias a la vez) y nunca dos de la misma
  dueña, como hoy con un solo `worker`. Así el presupuesto diario no se pasa sin reservas ni tablas nuevas; la spec
  017 puede afinarlo.
- **Plazo por tarea:** 700 s, igual en local y en Vercel, para probar en local lo que correrá allí. Pasarlo no gasta
  intento; un corte de la función (vuelta a la cola por RF-18.4) sí. Diez trozos como mucho.
- **Gasto por llamada:** `horma.llm` recibe un `al_cerrar` y no toca la base (RT-02); el `worker` lo conecta a una
  transacción corta. Una transacción por llamada (decenas por tarea) es poco.
- **Cola parada:** pendiente de más de 5 min y ninguna en curso. Solo «pendiente de más de 5 min» daría falsas alarmas
  en local, con un solo `worker` ocupado en una tarea larga.
- **IP:** la cabecera que pone Vercel; si falta con el ajuste puesto, la conexión y un aviso en el registro (Vercel la
  pone siempre). La seudonimización usa una clave derivada de `SESSION_SECRET`: ningún secreto nuevo; si se cambia,
  los contadores empiezan de cero, sin más.
- **Ingesta en trozos sin tabla nueva:** las vistas se mandan por trozos y se marcan al llegar; el cierre usa la hora
  de inicio de la ejecución en vez de la lista entera.
- **Apify:** T40 de la 014 (#75) lee en síncrono desde el servidor de ingesta: no hay aviso web que deduplicar (T16,
  retirada).
- **Mudanza de los CV:** copia sin borrar, al fusionar `vercel-ficheros` y con el OK de Mar; ella la comprueba en el
  lote de T24. Quitar `ruta` va en la parte 2 y en dos versiones (expandir y contraer).
- **`APP_ENV` de la Horma de Mar:** su `.env` debe decir `development` antes de fusionar `vercel-seguridad`; si no, su
  Horma local exigiría HTTPS y no podría entrar.
- **Migraciones y publicación:** una acción de GitHub al entrar en `main` migra con el rol migrador y después publica
  ese mismo commit con la CLI de Vercel. La contraseña del migrador y el token de Vercel viven solo en GitHub. Descartado
  migrar a mano (con usuarias, un olvido rompe producción) y el aviso de despliegue de Vercel (publica lo último de la
  rama, no lo que migró).
- **Acceso a la base:** cualquier origen, porque ni Vercel ni GitHub tienen IP fija; descartado migrar desde el
  servidor de ingesta (IP fija), porque tendría la contraseña de la base (RF-18.32).
- **Servidor de ingesta:** su ingesta, apagada hasta la mudanza: lo que entrara en producción antes se perdería al
  restaurar la copia de la base local. La clave de ingesta se cambia creando la nueva antes de retirar la vieja (la API
  admite varias claves).
- **Copia restaurada:** en una base aparte del Postgres local (la del carril B o una nueva), nunca en la de la Horma de
  Mar, y antes de la mudanza, cuando solo hay datos inventados.
- **Estáticos:** las cabeceras de hoy, en `vercel.json`, con un test que las compara con `main.py`.
- **Alertas:** siguen por SMTP si el puerto 587 sale de Vercel; si no, por la API de SES (paso 7).
- **Errores:** Sentry gratuito (F14), en su región de la UE y sin datos personales.

## Sin comprobar (se mide en la parte 1 o en producción con datos inventados)
- Que una función siga hasta el final si quien la llamó corta la conexión (decide el empujón, T30).
- Cuánto duran una candidatura y una tanda de puntuar (parte 1, con lo ya registrado).
- Si el plan de ~12 USD de D-233 trae pooler, región y copias, o es uno más caro (la página de Aiven describe su nivel
  «Developer» sin pooler ni región; se confirma en T26).
- Base de producción: roles, `SECURITY DEFINER`, pooler con sentencias preparadas y número de conexiones.
- Salida SMTP por el 587; cabecera exacta con la IP de quien llama; arranque en frío de la API.
- Contrato de encargo de Vercel y dónde guarda los registros.
- El cron de Vercel figura como función heredada que pasará a «Schedules»; se relee antes de T25.
- Con la base de pruebas (paso 9): roles y pooler de Aiven gratuita, su apagado por inactividad y si Vercel protege
  ese entorno.
