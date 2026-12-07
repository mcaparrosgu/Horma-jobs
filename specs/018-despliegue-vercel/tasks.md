---
type: tasks
title: despliegue-vercel — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 018 (paso 11 del PRD). Parte 1, ya, en el carril B, en tres ramas en local a 0 USD, cada tarea con su test, sin cambiar lo que hace Horma y con un solo lote de pruebas de Mar; parte 2, en la semana 2, una rama de despliegue y las cuentas, cada gasto y cada cuenta con 🛑.
tags: [tareas, vercel, despliegue, cola, ficheros, limites]
status: draft
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue-vercel — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas. Los números de tarea son los del
borrador del 6-dic (F17 los cita); las tareas nuevas llevan letra.

## Forma de trabajo
- **Cuándo:** parte 1, ya, en el carril B (D-260), a la vez que el paso 3, en su worktree con su `.env`, su `.venv`,
  su base y su puerto; la Horma de Mar (`main`, puerto 8000) no se toca. Parte 2, en la semana 2 (14 a 20-dic,
  D-261), con la parte 1 fusionada.
- **Cruces con el carril A:** T06 espera a que se fusione el bloque R de la 013 (los dos tocan `flows/grafo.py`); si
  `vercel-tareas` acaba antes, T06 pasa a la rama siguiente. Si el carril A fusiona una migración antes, la de esta
  rama se reapunta a ella antes de fusionar. Las rutas del plan son del 6-dic: se comprueban antes de tocar.
- **Ramas:** parte 1, `vercel-tareas`, `vercel-ficheros` y `vercel-seguridad`, un PR cada una y en ese orden; parte 2,
  `vercel-despliegue`. Cada rama se construye entera, sin parar, salvo en las 🛑.
- **Parte 1:** 0 USD. Sin modelo real (proveedor simulado), sin cuenta y sin cambiar nada a la vista de Mar.
- **Parte 2:** cada cuenta y cada gasto, con 🛑 y el OK de Mar. Sobre de modelo para T30: 1 USD (D-262); el agente para
  si va a pasarlo. Los secretos los crea Mar en Vercel y GitHub; nunca pasan por el chat.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Reloj falso y transporte simulado donde haya tiempo o red.
- **Pruebas manuales (D-262):** parte 1, un solo lote, en T24; las demás ramas cierran con la suite en verde y su PR.
  Parte 2, el recorrido de T34.

### Spec
- [ ] T01 — 🛑 Aclaraciones, spec, plan y tareas (firma de Mar, por su resumen de una página).

### Parte 1 · `vercel-tareas` (RF-18.1 a 18.13) — 0 USD
- [ ] T02 — Migración `s18_cola`: `reclamar_tarea(max)` con el cerrojo de reclamación y la vuelta a la cola de las
  viejas, `tareas.trozos` y tabla `cerrojos`.
  - **Test:** con 5 en curso no reclama; dos reclamaciones a la vez con 4 en curso dejan 5, no 6; con una tarea de
    una usuaria en curso, la siguiente de ella espera y la de otra sale; una `procesar_oferta` propia cuenta para su
    dueña; una `calificar_fuente` sin usuaria sale; una en curso quieta 16 min vuelve a «pendiente» con el intento
    contado y una de 5 min no; una sesión de usuaria no ve `cerrojos` (RLS).
- [ ] T03 — Cerrojos de 15 min y lista única de periódicas (`periodicas` y `lotes`); el `worker` recorre la lista.
  - **Test:** dos llamadas a la vez a `lotes`: una trabaja y la otra termina sin hacer nada; una periódica que tarda 6
    min no deja entrar a otra (reloj falso); un cerrojo caducado se vuelve a tomar; un fallo en `alertas` no impide
    `aplazadas`; los tests del `worker` de hoy, en verde.
- [ ] T04 — Rutas `GET /api/sistema/cola`, `/periodicas` y `/lotes`.
  - **Test:** sin `CRON_SECRET`, 404; con un secreto malo, 401; la clave de ingesta vale en la cola y no en las
    periódicas; la cola reclama durante sus primeros 80 s y después ya no (reloj falso); las tres rutas son `def`
    (`inspect.iscoroutinefunction`, falso).
- [ ] T05 — Plazo por tarea (`metricas`, `gateway` y `worker`).
  - **Test:** con 20 s por delante no se llama al modelo y la tarea vuelve a «pendiente» sin gastar intento y con un
    trozo más; al décimo trozo, «error» con «no avanza»; el tiempo de espera que recibe el proveedor no pasa de lo que
    queda; un `recomendar` cortado tras 2 tandas las conserva y el trozo siguiente puntúa solo el resto.
- [ ] T06 — `candidatura` sigue desde el último paso guardado. 🔒 Bloque R de la 013 fusionado.
  - **Test:** con el proveedor simulado fallando en `juzgar`, el segundo intento no repite `redactar_cv` ni
    `redactar_carta` (cuenta de llamadas); cortada por plazo, igual; «Volver a preparar» empieza de cero; la barra no
    baja ni se queda parada.
- [ ] T07 — Lotes del analizador por tandas de 300.
  - **Test:** con 700 respuestas, una llamada guarda 300 y la siguiente otras 300, sin analizar ninguna dos veces; con
    la hora agotada se para y lo pendiente sigue «en lote».
- [ ] T08 — Despertador del ingestor, en su hilo.
  - **Test:** con `HORMA_DESPERTAR_CADA_S=60` llama cada minuto (reloj falso) y con 0 nunca; con la API simulada
    colgada 10 min no lanza otra llamada y el bucle sigue reclamando pasadas cada 5 s.
- [ ] T08b — Alerta «cola parada» en `alertas` (RF-18.10).
  - **Test:** una pendiente de hace 6 min sin ninguna en curso da una alerta sin datos personales; con una en curso, no;
    la repetición sigue la regla de las demás alertas.
- [ ] T09 — Gasto: los tres fallos de `mejoras-futuras.md`, 2b, y el gasto de cada llamada al terminarla.
  - **Test:** un error del proveedor que no es de tiempo ni de conexión queda en `llm_llamadas` con resultado
    `error`; con el proveedor simulado que responde dos veces y luego corta el proceso (`BaseException`),
    `llm_llamadas` y el coste de la tarea tienen las dos; un fallo en `guardar` deja la tarea en «error», el gasto
    registrado y el `worker` sigue con la siguiente; dos tareas seguidas de la misma usuaria con 0,05 USD: la segunda
    ve lo gastado por la primera y el día no pasa de 0,05 más una llamada; dos usuarias a la vez, cada una con su
    tope; sin presupuesto al empezar, no llama al modelo y termina con el texto de RF-10.9c.
- [ ] T10 — Cierre de la rama: suite en verde, `specs/index.md` al día y PR (sin lote: va en T24).

### Parte 1 · `vercel-ficheros` (RF-18.14 a 18.20) — 0 USD
- [ ] T11 — Migración `s18_cv_contenido` y `almacén`.
  - **Test:** subir, ver, descargar, ver las páginas como imagen y borrar funcionan sin tocar el disco (la carpeta de
    archivos sigue vacía); otra usuaria no lee el contenido (RLS); un repetido se detecta por la huella.
- [ ] T12 — Un fichero por petición y 4 MB.
  - **Test:** 4,1 MB → 413 con «4 MB» en el texto; dos ficheros en una petición → 422; tres peticiones con `seguiran`
    y la última sin él lanzan un solo `perfilar`; con un dudoso, como hoy; la web (node) manda los ficheros de uno en
    uno y enseña el mismo resumen; un fichero de 4,3 MB no sale del navegador; un 413 con cuerpo HTML da el mismo
    texto que el de Horma.
  - **Navegador:** Perfil, subida de tres a la vez, 1280 y 390 px, claro y oscuro: sin cambios a la vista.
- [ ] T13 — Comando `horma cv mudar`.
  - **Test:** mueve los ficheros de una carpeta inventada sin borrarlos; repetido, no duplica; un fichero que falta se
    informa y no para.
- [ ] T14 — 🛑 Al fusionar la rama, con el OK de Mar, la mudanza en su base local (copia, no borra; se puede repetir).
  Ella mira sus CV en el lote de T24. Quitar `ruta` y el volumen va en T25b.
- [ ] T15 — Ingesta en trozos y por páginas.
  - **Test:** con 100.000 ofertas inventadas en una fuente, ninguna petición ni respuesta pasa de 4,5 MB; una pasada
    completa troceada suma las mismas ausencias y cierra las mismas que hoy; `conocidas` por páginas las devuelve
    todas una sola vez; un cierre de más de 4,5 MB → 413.
- T16 — Retirada: T40 de la 014 (#75) lee Apify en síncrono (`run-sync-get-dataset-items`) desde el servidor de
  ingesta, sin aviso web. RF-18.19 entra con su test si el paso 5b lo cambia.
- [ ] T16b — Scrapy, a un grupo opcional `ingesta`; la imagen del ingestor lo instala.
  - **Test:** en un subproceso con Scrapy y Playwright bloqueados, `import horma.web.main` funciona; la imagen del
    ingestor sigue pasando sus tests.
- [ ] T17 — Cierre de la rama: suite en verde, `specs/index.md` al día y PR (sin lote: va en T24).

### Parte 1 · `vercel-seguridad` (RF-18.21 a 18.25) — 0 USD
- [ ] T18 — `APP_ENV` al revés y `CRON_SECRET` en el arranque.
  - **Test:** sin `APP_ENV`, cookie `Secure`, HSTS y comprobaciones de arranque; con `development`, como hoy; con
    `pruebas`, no arranca; en producción sin `CRON_SECRET`, no arranca. La CI y `.env.example`, con `development`.
  - Antes de fusionar: el `.env` de la Horma de Mar lleva `APP_ENV=development` (se comprueba con
    `grep -c '^APP_ENV=development' .env`, sin leer secretos); si no, se le pide que lo añada.
- [ ] T19 — IP desde la cabecera del ajuste.
  - **Test:** con `HORMA_CABECERA_IP=x-real-ip`, el límite de entrada cuenta por esa IP; vacío, por la conexión; con
    el ajuste puesto y sin cabecera, por la conexión y con un aviso en el registro.
- [ ] T20 — Límites de ritmo en Postgres (D-257).
  - **Test:** dos aplicaciones sobre la misma base comparten el límite (la entrada 21 en un minuto, 429); la ventana
    es deslizante; la tabla no guarda ninguna IP en claro; `limpiar_limites` borra lo de más de una hora; los tests de
    límites de hoy, en verde.
- [ ] T21 — Conexiones y sentencias preparadas.
  - **Test:** el grupo no pasa de `DB_CONEXIONES` y una petición que no encuentra conexión libre falla a los 10 s, no a
    los 30; con `DB_SENTENCIAS_PREPARADAS=false`, ni SQLAlchemy ni el checkpointer dejan sentencias en
    `pg_prepared_statements`; tras una candidatura no queda abierta ninguna conexión del checkpointer.
- [ ] T22 — Comando `horma medir duraciones`.
  - **Test:** con tareas y llamadas inventadas da mediana, percentil 90 y máximo; avisa si algo pasa de 600 s; no
    llama al modelo.
- [ ] T23 — Medida real: el agente corre el comando sobre la base local (solo lee) y apunta aquí el resultado. Si algo
  pasa de 600 s, se avisa a Mar antes de la parte 2.
- [ ] T24 — Puerta de la parte 1: suite en verde y 🛑 el único lote de Mar de la parte 1: su recorrido completo en
  local, sin cambios, y sus CV desde Postgres (T14). `specs/index.md`, PRD y `system.md` al día; PR.

### Parte 2 · `vercel-despliegue` (RF-18.26 a 18.35) — semana 2
- [ ] T25 — Punto de entrada, `vercel.json`, `.vercelignore` y `desplegar.yml` (0 USD, antes de ninguna cuenta).
  Antes, releer la documentación del cron de Vercel (pasa a «Schedules»).
  - **Test:** cada grupo de periódicas y la cola tienen su cron y su ruta; las cabeceras de `/static` coinciden con
    `main.py`; la región no es la de fábrica; `git.deploymentEnabled` es `false`; el flujo migra antes de publicar,
    publica `github.sha` y no publica si la migración falla.
- [ ] T25b — Quitar lo viejo, tras el OK de T24 y en dos versiones (así la vuelta atrás no se rompe): primero el código
  deja de usar `ruta`, `RUTA_ARCHIVOS`, `carpeta()` y el volumen `horma_archivos` (sale del `docker-compose`; Docker
  no borra sus ficheros); en la versión siguiente, la migración quita `cv_archivos.ruta`.
  - **Test:** nada en `horma/web` escribe, lee ni borra ficheros ni nombra `ruta` (búsqueda en el código);
    `docker-compose` sin `horma_archivos`.
- [ ] T26 — 🛑 Gasto (~12 USD al mes): Mar contrata la base de producción (D-233). El agente hace las seis
  comprobaciones (RF-18.27) con datos inventados, conecta con el certificado verificado y apunta aquí cada una y cómo
  queda el acceso (cualquier origen, por qué, y su línea para el registro del RGPD). Si falla una, se para y se
  pregunta (Supabase).
- [ ] T27 — 🔒 Puerta del paso 9 (D-261). 🛑 Mar crea la base de pruebas gratuita de Aiven (D-258) y el entorno de
  pruebas con dominio fijo; mismas comprobaciones, rutas del sistema a mano (el cron no corre fuera de producción) y,
  si Vercel protege ese entorno, su llave para automatismos. Si la base no sirve, 🛑 OK al gasto de una de pago (~12
  USD al mes).
- [ ] T28 — 🛑 Gasto (20 USD al mes): Mar abre Vercel Pro y lee y acepta su contrato de encargo. Proyecto en la región
  de la base; producción con su dominio (el del paso 7, D-180), Google con su dirección de vuelta, secretos «Secret» y
  Sentry (cuenta gratuita, región de la UE). Vercel y la base, al registro del RGPD (spec 015).
- [ ] T29 — 🛑 Gasto (5,49-9,99 EUR al mes): Mar alquila el servidor de ingesta (D-232; 4 GB, D-248). El agente
  instala Docker, `ingestor`, `ingestor-navegador` y el despertador, con una clave de ingesta nueva; la ingesta del
  servidor, apagada hasta T33. Una línea aquí por cada casilla: solo clave SSH, sin `root`, cortafuegos con solo SSH,
  actualizaciones automáticas, `.env` con permisos 600 y la clave de ingesta cambiada una vez sin parar.
- [ ] T30 — Comprobaciones en producción con datos inventados (D-261), antes de mudar los de Mar: migraciones, pooler,
  cron, despertador, cabecera de la IP, salida por el 587, arranque en frío, rutas del sistema con 401 desde fuera,
  cabeceras de `/static`, una vuelta atrás y la prueba del empujón (llamar a la cola con 1 s de espera y ver si la
  tarea termina igual). Dentro del sobre de 1 USD. Una línea aquí por resultado.
- [ ] T31 — Empujón (RF-18.34, D-263), solo si T30 demuestra que la función sigue tras colgar quien llama. Si no, una
  línea aquí y quedan el cron y el despertador.
  - **Test:** al confirmar una transacción que encola sale un aviso (transporte simulado), y si falla no rompe nada;
    si la transacción se deshace, no sale; sin `HORMA_EMPUJON_URL`, no sale nada.
- [ ] T32 — 🛑 Copia de producción restaurada en una base aparte del Postgres local (nunca en la de la Horma de Mar) y
  comprobada. Antes de T33: solo lleva datos inventados.
- [ ] T33 — 🛑 Tras cerrar T50 de la 014 (15-dic): mudanza de los datos de Mar (base de producción vaciada de lo
  inventado y copia de la local restaurada); `worker` del PC y tarea programada de Windows apagados; la ingesta del
  servidor, encendida.
- [ ] T34 — Puerta de la parte 2: 🛑 recorrido completo de Mar en Vercel. `specs/index.md`, PRD y `system.md` al día;
  PR.
