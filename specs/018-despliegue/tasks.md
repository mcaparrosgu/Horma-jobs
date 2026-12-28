---
type: tasks
title: despliegue — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 018 (paso 11 del PRD), con Horma entera en un servidor propio, en Netcup (D-264 y D-365). Parte 1, ya, en el carril B, en dos ramas en local a 0 USD, cada tarea con su test, sin cambiar lo que hace Horma y con un solo lote de pruebas de Mar. Parte 2, con el servidor ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365), las cuentas y una rama de producción, cada gasto y cada cuenta con 🛑.
tags: [tareas, servidor, despliegue, cola, copias]
status: active
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas. Rehechas el 7-dic al cambiar Vercel por
un servidor propio (D-264): los números no siguen los del borrador para Vercel.

## Forma de trabajo
- **Cuándo:** parte 1, ya, en el carril B (D-260), a la vez que el paso 3, en su worktree con su `.env`, su `.venv`,
  su base y su puerto; la Horma de Mar (`main`, puerto 8000) no se toca. Parte 2, con el servidor ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365), con la parte 1 fusionada.
- **Cruces con el carril A:** si el carril A fusiona una migración antes, la de `despliegue-tareas` se reapunta a ella
  antes de fusionar. Esta spec ya no toca `flows/grafo.py`. Las rutas del plan son del 7-dic: se comprueban antes de
  tocar.
- **Ramas:** parte 1, `despliegue-tareas` y `despliegue-servidor`, un PR cada una y en ese orden; parte 2,
  `despliegue-produccion`. Cada rama se construye entera, sin parar, salvo en las 🛑.
- **Parte 1:** 0 USD. Sin modelo real (proveedor simulado), sin cuenta y sin cambiar nada a la vista de Mar.
- **Parte 2:** cada cuenta y cada gasto, con 🛑 y el OK de Mar. Sobre de modelo para T16: 1 USD (D-262); el agente para
  si va a pasarlo. Los secretos los pone Mar en su `.env.produccion`; nunca pasan por el chat.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Reloj falso y transporte simulado donde haya tiempo o red.
- **Pruebas manuales (D-262):** parte 1, un solo lote, en T13; la otra rama cierra con la suite en verde y su PR.
  Parte 2, el recorrido de T19.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (firmadas por Mar el 7-dic, por su resumen de una página).

### Parte 1 · `despliegue-tareas` (RF-18.1 a 18.10) — 0 USD
Hecho el 7-dic en el carril B (`tests/test_s18_cola.py`, `tests/test_s18_gasto.py`). Supuestos (D-262): la migración es la
`0046_s18_cola` (T02, T05 y T07: `reclamar_tarea`, `duena_de_tarea`, `latir_tarea` y `cola_parada`); una tarea sin
latido que ya agotó sus reintentos pasa a «error» en vez de volver a la cola; las periódicas de la spec 011 (RF-11.35)
usarán `worker.periodica` cuando existan; el presupuesto del día se mira al empezar cada tarea con dueña y corta
con el tope restante (RF-18.7).
- [x] T02 — Migración `s18_cola`: `reclamar_tarea()` con el cerrojo de reclamación, una por dueña y la vuelta a la
  cola de las que llevan 5 min sin latido.
  - **Test:** con una tarea de una usuaria en curso, la siguiente de ella espera y la de otra sale; una
    `procesar_oferta` propia cuenta para su dueña; una `calificar_fuente` sin usuaria sale; dos reclamaciones a la vez
    nunca dan dos de la misma dueña; una en curso sin latido desde hace 6 min vuelve a «pendiente» con el intento
    contado y una de hace 4 min no.
- [x] T03 — Latido cada minuto y fuera la vuelta a la cola de todas al arrancar.
  - **Test:** con una llamada simulada de 8 min (reloj falso), la tarea no vuelve a la cola; al terminar, el hilo se
    para; un `worker` que arranca no toca las tareas en curso de otro con latido.
- [x] T04 — Parada ordenada con `SIGTERM`; `stop_grace_period: 10m` en el Compose de producción.
  - **Test:** con la orden de parar a mitad de una tarea, la termina, no reclama otra y sale; sin tarea, sale al
    momento.
- [x] T05 — Periódicas una sola vez, con su cerrojo.
  - **Test:** dos `worker` a la vez: `lotes` y `programadas` corren una vez por turno; una periódica que tarda 6 min
    no deja entrar a otra; al cerrarse la conexión del que la tenía, otro la toma; un fallo en `alertas` no impide
    `aplazadas`; los tests del `worker` de hoy, en verde.
- [x] T06 — Varios `worker` en el Compose de producción (`HORMA_WORKERS`, 5) y `DB_CONEXIONES`.
  - **Test:** la suma de conexiones que declara el Compose de producción queda por debajo de 100; en local sigue un
    `worker`.
- [x] T07 — `GET /salud/cola`.
  - **Test:** pendiente de hace 11 min y ninguna en curso → 503; con una en curso con latido → 200; cola vacía → 200;
    la respuesta no lleva ids, tipos ni datos de usuarias; responde sin sesión.
- [x] T08 — Gasto: los tres fallos de `mejoras-futuras.md`, 2b, y el gasto de cada llamada al terminarla.
  - **Test:** un error del proveedor que no es de tiempo ni de conexión queda en `llm_llamadas` con resultado
    `error`; con el proveedor simulado que responde dos veces y luego corta el proceso (`BaseException`),
    `llm_llamadas` y el coste de la tarea tienen las dos; un fallo en `guardar` deja la tarea en «error», el gasto
    registrado y el `worker` sigue con la siguiente; dos tareas seguidas de la misma usuaria con 0,05 USD: la segunda
    ve lo gastado por la primera y el día no pasa de 0,05 más una llamada; dos usuarias a la vez, cada una con su
    tope; sin presupuesto al empezar, no llama al modelo y termina con el texto de RF-10.9c.
- [x] T09 — Cierre de la rama: los comentarios del código que aún citan Vercel, con su motivo nuevo (los lotes de ~100
  ofertas se quedan: `OFERTAS_POR_LOTE` en `ingesta/pasada.py` y `MAX_LOTE_OFERTAS` en `web/main.py`).
  Suite en verde, `specs/index.md` al día y PR (sin lote: va en T13).

### Parte 1 · `despliegue-servidor` (RF-18.11 a 18.15) — 0 USD
Hecho el 7-dic en el carril B (`tests/test_s18_publicar.py`, con `docker` simulado; `tests/test_s18_servidor_docker.py`, con
contenedores y con `HORMA_PRUEBAS_DOCKER=1`, que la CI pone). Supuestos en las aclaraciones. Imágenes de GHCR
privadas con token de solo lectura (D-269); el almacén S3 de la prueba de copias es `rclone serve s3` (MinIO ya no se
publica en los registros); T11 prueba la vuelta atrás con `docker` simulado y con imágenes reales en T16.
- [x] T10 — `deploy/preparar-servidor.sh` y `deploy/README.md`.
  - **Test:** `shellcheck` en la CI; ejecutado dos veces en un contenedor Debian de prueba, la segunda no cambia nada;
    `sshd_config` queda sin contraseña ni `root`; `ufw` solo con 22, 80 y 443.
- [x] T11 — Imágenes en la CI y publicar: `desplegar.yml`, `deploy/publicar.sh`, clave de publicar restringida y
  `image: …:${HORMA_VERSION}` en el Compose de producción.
  - **Test:** el flujo solo corre en `main` y tras `calidad`; las imágenes no llevan `.env` ni `data/`; en local,
    publicar A y después una B cuyo `/salud` no responde deja A en marcha y da el latido de fallo; una migración que
    falla no publica; publicar el SHA anterior vuelve atrás sin migrar.
  - **28-dic (D-418):** `publicar.sh` espera a que no haya una fuente en marcha justo antes de reiniciar (RF-18.12); vale desde la
    publicación siguiente a la suya, porque corre el guion que ya está en el servidor.
- [x] T12 — Copias: `deploy/copia.sh`, `deploy/restaurar.sh` y su temporizador.
  - **Test:** en local, con MinIO y dos claves `age` de usar y tirar: la copia se abre con cualquiera de las dos y no
    sin ellas; se
    restaura en una base aparte con las mismas filas y las mismas huellas de los documentos; las de más de 14 días se
    borran; con el disco simulado al 85 %, latido de fallo; contra la base de producción se niega sin
    `--encima-de-produccion`.
- [x] T13 — Puerta de la parte 1: suite en verde y 🛑 el único lote de Mar de la parte 1: su recorrido completo en
  local, sin cambios a la vista. `specs/index.md`, PRD y `system.md` al día; PR.
  *(8-dic, 13:45: Mar pasó el lote: «T13 hecho y todo correcto». Parte 1 cerrada. 8-dic: «Desplegar» falla sin `SERVIDOR_HOST`; el paso SSH se salta hasta la parte 2.)*

### Parte 2 · Cuentas y `despliegue-produccion` (RF-18.16 a 18.23) — con el servidor ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365)
- [x] T14 — 🛑 Gasto (19,50 € al mes con IVA, D-365; contratado y pagado el 14-dic, entregado el 15-dic a las 11:54): Mar contrató en Netcup el VPS 1000 G12.5, a 1 mes y en Núremberg. Justo
  antes de pagar se comprueba en el configurador que sigue habiendo, el precio y el aviso de entrega; si en 5 días no
  hay servidor, el suplente es Contabo. Mar genera en el panel de Netcup su contrato de encargo del RGPD y activa el
  doble factor; Netcup, al registro (spec 015). El servidor, con Ubuntu 24.04 (si no está en su lista, con la imagen
  oficial subida al panel; Netcup lo entregó con Debian 13 y Mar lo reinstala, ver aclaraciones). El agente corre `preparar-servidor.sh` y apunta aquí una línea por cada casilla de RF-18.17.
  De paso, en `despliegue-produccion`, «OVH» pasa a «el servidor» en los comentarios de
  `docker-compose.override.example.yml`, `docker/arranque-navegador.sh` y `docker/con-ca-local.sh`, y «otra región» a
  «otra empresa» en el de `deploy/copia.sh`.
  - **16-dic, `preparar-servidor.sh` corrido en 62.83.186.175 (Ubuntu 24.04.5, 8 GB, disco 125 GB); casillas de RF-18.17:**
    - SSH solo con clave y sin `root`: `sshd -T` da `passwordauthentication no` y `permitrootlogin no`; `root@` responde «Permission denied (publickey)». Entra `horma` con `mar-horma`; `sudo` sin contraseña (D-372).
    - Cortafuegos: `ufw` activo, entrada denegada salvo 22, 80 y 443 (IPv4 e IPv6). El 22 solo por WireGuard y el UDP, en T16 con `cerrar-22.sh`.
    - Actualizaciones de seguridad automáticas: `20auto-upgrades` y `unattended-upgrades` activos.
    - `.env.produccion`: permisos 600, dueña `horma`; los secretos internos generados allí. Faltan los de fuera (T15).
    - Clave de publicar: **sin dar de alta**; el guion la admite con `HORMA_CLAVE_PUBLICAR`; se crea y se añade en T16.
    - Además: Docker 29.10.2 y `age` 1.4.0 (D-371) instalados; `horma` en el grupo `docker`; `/srv/horma` clonado (`e9fc93d`); temporizador de copia, el 17-dic a las 04:00 CET.
    - Lo de Mar en Netcup, hecho el 14 y 15-dic: contrato de encargo del RGPD (PDF guardado) y doble factor en el CCP y el SCP.
- [x] T15 — 🛑 Cuentas sin gasto o de céntimos: almacén de objetos de OVH en la UE, otra empresa que el servidor (RF-18.14),
  con el contrato de encargo del RGPD de OVH aceptado por Mar y la región apuntada aquí; aviso (Healthchecks.io,
  gratuito; D-380), Sentry (región de la UE) y WireGuard en el PC de Mar (D-328; sin cuenta; su clave privada
  no pasa por el chat). Dominio del paso 7
  (D-180) apuntando al servidor, Google con su dirección de vuelta y límite de gasto mensual en la cuenta del modelo.
  Mar rellena su `.env.produccion` y el agente lo copia al servidor sin leerlo. Mar crea sus dos claves de las copias
  (el agente le da los comandos) y guarda cada privada en un sitio distinto; al servidor solo van las públicas. Guarda
  también aparte, fuera del servidor, la `HORMA_CLAVE_DATOS` de producción (D-336): una nueva, no la de su PC (D-344).
  Antes, `.env.produccion.example` gana `HORMA_CLAVE_DATOS`, vacía y con su aviso (hoy falta; test en
  `tests/test_f4_t18_perfil_produccion.py`). Hecho el 15-dic en `despliegue-produccion`, con `SENTRY_DSN` y la
  integración de Sentry (`tests/test_s18_t15_env_y_sentry.py`); las claves de las copias, poscuánticas con `age` 1.4.0
  fijado en `preparar-servidor.sh` (D-371; `tests/test_s18_publicar.py`). F27 H4 (15-dic): el registro de accesos de Caddy
  rota cada 24 h y se borra a los 30 días (RF-15.26; imagen `caddy:2.11.9`; `tests/test_s18_registro_accesos.py`).
  - **16-dic, hecho:** DNS (los dos A de `hormajobs.com` y `www`, de 213.186.33.5 a 62.83.186.175; `nslookup` bien); almacén
    de OVH: contenedor `horma-copias-2026`, París (`eu-west-par`, 3 zonas), S3, sin versiones ni Object Lock, cifrado del
    servidor, usuario `horma-copias`, claves en el gestor de Mar. Gasto: **12,10 €** (recarga obligatoria de 10 € + IVA por
    PayPal; créditos no reembolsables, caducan a los 13 meses) y céntimos al mes (~0,016 USD/GB, tráfico gratis).
  - **16-dic, hecho (aviso):** Healthchecks.io (Hobbyist, 0 $): check `copia-horma`, periodo de 1 día, margen de 2 h, aviso al
    correo de Mar; la URL de ping la copia ella en `HORMA_LATIDO_URL`.
  - **18-dic, D-380:** UptimeRobot sale; la web la vigila Healthchecks.io. Cambio pequeño con su test: temporizador de
    systemd de 5 min que pide `/salud` y `/salud/cola` y da el latido al check `horma-web` (o `/fail`); Mar crea el check
    (periodo 5 min, margen 10) y pega su URL en `.env.produccion`. Los dos monitores de UptimeRobot (805060447 y
    805068599), en pausa: Mar borra la cuenta cuando T16 haya probado `horma-web`.
  - **Tope del modelo (D-375, 17-dic):** espacio de trabajo «Horma producción», 5 USD al mes; se sube en T18.
  - **17-dic, hecho (WireGuard, D-328):** servidor 10.77.0.1 y PC de Mar 10.77.0.2 (red 10.77.0.0/24, UDP 51820; `AllowedIPs`
    solo el /32 del servidor); handshake y ping por el túnel (48 ms), misma clave de host que por la IP pública. El 22 sigue
    abierto hasta T16 (`cerrar-22.sh`).
  - **18-dic, D-380 hecho en el repo:** `deploy/latido-web.sh` y `horma-latido.timer` (5 min, `preparar-servidor.sh`; lo prueba
    `tests/test_s18_t15_latido_web.py`). Supuestos: se pide por el dominio público (así pasa por Caddy y el certificado), y su
    variable es `HORMA_LATIDO_WEB_URL`, porque `HORMA_LATIDO_URL` ya es la de `copia-horma`. Falta `poner-secretos.ps1`.
  - **18-dic, `deploy/cerrar-22.sh`** (`tests/test_s18_cerrar_22.py`): abre el UDP y el 22 por `wg0`, y solo entonces borra el 22
    público; se niega si la sesión no viene de la red privada o `wg0` no tiene un apretón de manos reciente. Caddy restringe
    las pantallas de administración a la red privada desde el 19-dic (`tests/test_s18_admin_por_tunel.py`).
  - **17-dic, arreglo:** `copia.sh` y `restaurar.sh` cargan las `RCLONE_CONFIG_*` del `.env.produccion` (`cargar_rclone` en `lib.sh`);
    el temporizador de systemd no trae entorno y la copia de las 04:00 habría fallado (`tests/test_s18_t15_rclone_env.py`).
  - **17-dic, claves de las copias:** las dos públicas `age1pq…` (17-dic) están en `/srv/horma/claves-copia.pub`; `age` 1.4.0 del
    servidor cifra con ambas un texto inventado. Privadas: solo en el PC de Mar (A y B, en sitios distintos); se prueban en T17.
  - **17-dic, hecho:** espacio de trabajo «Horma producción» en Anthropic con límite de 5 USD al mes (D-375); falta su clave
    (`horma-produccion`, solo para ese espacio, sin caducidad).
  - **18-dic, secretos puestos (sin valores):** Mar los puso con `poner-secretos.ps1` por WireGuard; el servidor tiene 37 nombres
    con valor y ninguno vacío. Sentry (UE, proyecto `horma-api`), token de GitHub (`horma-ghcr-lectura`, **sin caducidad**),
    cliente de Google de producción, clave de Anthropic del espacio «Horma producción», claves del almacén, `HORMA_LATIDO_URL` y
    `HORMA_LATIDO_WEB_URL`. Encargo del RGPD de OVH aceptado el 9-dic (versión ES 7.0; PDF en `docs/`, fuera de git).
  - **18-dic, código y copia en el servidor:** `/srv/horma` en la rama `despliegue-produccion` (con `cargar_rclone`);
    `preparar-servidor.sh` repetido (sin cambios salvo el temporizador nuevo). Los guiones iban sin permiso de ejecución
    en git (`copia.sh` no habría arrancado por systemd): arreglado, con test. Copia de prueba con datos inventados
    (`HORMA_PG_CMD`/`HORMA_ARCHIVOS_CMD`): cifrada con las dos claves, subida al almacén y borrada después. `horma-latido.timer`
    queda **desactivado** hasta T16: sin la web publicada avisaría de fallo.
  - **18-dic, secretos de la CI (D-383):** el agente creó la clave de publicar (restringida a `publicar.sh`) y un par de WireGuard para la CI (10.77.0.3, alta en el servidor); `SERVIDOR_HOST`, `SERVIDOR_HUELLA`, `CLAVE_PUBLICAR` y `WG_CI_CONF` están en el entorno `produccion` de GitHub y las copias privadas locales, borradas. Primer intento de «Desplegar» de `98d84b11`: túnel, SSH e imágenes bien; falló `publicar.sh` porque en la primera vez no hay Postgres en marcha (arreglado: lo levanta antes del volcado).
  - **18-dic, primera publicación (`d048e391`, 29 s con migraciones):** hecha a mano por WireGuard, porque la clave restringida ejecuta el `publicar.sh` que ya está en el servidor (el arreglo solo vale desde la segunda vez). Caddy se reiniciaba en bucle: el volumen nuevo es de root y Caddy corre como 1000 (`/data/accesos.log: permission denied`). Desbloqueado con un `chown` único; arreglo permanente: servicio `caddy-permisos` en `docker-compose.prod.yml`. HTTPS con certificado de Let's Encrypt; `/salud` y `/salud/cola`, 200.
  - **19-dic, hecho (Mar, 18:34):** claves `age` A y B guardadas en su gestor y comparadas con los originales (idénticas); en su PC queda solo `C:\Horma-secretos\age-A.txt`, el segundo sitio, y `age-B.txt` se borró. `HORMA_CLAVE_DATOS` de producción guardada en su gestor, fuera del servidor y de las copias (D-336, D-344). `horma-web`: Mar confirma los dos correos, el de fallo y el de recuperación.
- [x] T16 — Primera publicación y comprobaciones en producción con datos inventados (D-261), antes de mudar los de
  Mar: migraciones, HTTPS, entrada con Google, salida de correo (el 587 no sale; el 2587 de SES sí), cabeceras de `/static`, puertos abiertos vistos
  desde fuera, el registro de accesos rotando (F27 H4), cinco tareas a la vez de usuarias distintas, una parada ordenada al publicar, una vuelta atrás, el
  aviso de Healthchecks.io por `horma-web` (los `worker` parados 15 min; D-380), la clave de ingesta cambiada sin parar, y el acceso por WireGuard
  (D-328): `deploy/cerrar-22.sh`, SSH y las pantallas de administración por la red privada, el 22 y esas pantallas cerrados desde fuera, publicar
  desde GitHub Actions entrando por WireGuard y reabrir el 22 desde la consola de Netcup. Dentro del sobre
  de 1 USD. Una línea aquí por resultado.
  - **18-dic, T16, resultados hasta ahora:** publicar desde GitHub Actions entrando por WireGuard, bien (`c92842c7`, el 2.º intento; el 1.º, a mano). Vuelta atrás con imágenes reales a `d048e391` y de nuevo adelante, sin copia ni migración: 21 s y 23 s, `/salud` 200 en ambas. HTTPS con certificado de Let's Encrypt; solo responden el 22 (hasta `cerrar-22.sh`), el 80 (redirige al 443) y el 443; el 5432, el 8000 y el 8080 no. `/static`: `Cache-Control: no-cache` con `ETag`; cabeceras CSP, HSTS, `nosniff` y `X-Frame-Options` puestas. Entrada: cerrada (`HORMA_ENTRADA=cerrada`; solo `HORMA_ADMINS` y `HORMA_CUENTAS_PRUEBA`). Faltan: entrada con Google (Mar, 19-dic; si sale `redirect_uri_mismatch`, se añade la URI), salida por el 587 (solo STARTTLS a `email-smtp.eu-west-1.amazonaws.com:587` sin credenciales; los `SMTP_*` quedan vacíos hasta SES), registro de accesos rotando, cinco tareas a la vez, parada ordenada, aviso de `horma-web`, clave de ingesta, `/admin` por WireGuard (lo decide Mar el 19-dic) y `cerrar-22.sh`. Todo lo que necesita SSH espera a que Mar cargue su clave en el agente.
  - **19-dic, T16, hecho hoy:**
    - Entrada con Google: Mar entró (19-dic), sin `redirect_uri_mismatch`.
    - Pantallas de administración solo por WireGuard (PR 18, `b19a192e`): desde fuera 404 y por el túnel 401 (piden sesión); Caddy ve 10.77.0.2. `tests/test_s18_admin_por_tunel.py`. Horma no tiene `/admin`: corregido en spec y plan.
    - Hallazgo: Caddy seguía con el `Caddyfile` viejo tras publicar (el checkout lo sustituye por otro archivo y Compose no recrea el contenedor); recreado a mano y arreglo en `publicar.sh` (`comprobar_caddy`: lo recrea si ve otro y falla con código 7 y aviso si no lo consigue), PR 19.
    - Correo: el servidor no saca por el 25, 465 ni 587 (ni a smtp.gmail.com); el 2587 de SES sí. Alertas por `SMTP_PORT=2587` (supuesto, D-262); desde este servidor solo sale correo por SES. `SMTP_*` siguen vacíos hasta SES.
    - Cinco tareas a la vez, usuarias inventadas: las cinco `perfilar` entraron en curso a la vez y ninguna esperó a otra; todas hechas antes de 30 s (la lectura era de 15 s), al primer intento y sin errores. Coste real: 0,200851 USD en 15 tareas (5 `perfilar` a ~0,03; 5 `analizar_estilo` a ~0,0087; 5 `sinonimos` a ~0,0007), dentro del tope de 0,60 y del sobre de 1 USD. Gasto total de T16 con esto: pendiente de sumar al anterior por la coordinadora.
    - **Usuarias inventadas, para vaciarlas en T18:** ids 2 a 6, `google_sub` `prueba-t16-uno` a `prueba-t16-cinco`, nombre «Prueba T16 Uno…Cinco», CV «CV Uno…Cinco», tareas 1 a 15.
    - `www.hormajobs.com`: `www.{$HORMA_DOMINIO}` redirige con 301 a `https://hormajobs.com` conservando ruta y consulta; Caddy le saca su certificado. Supuesto técnico (D-262): permanente y sin preguntar a Mar, porque no cambia lo que ve. `tests/test_s18_admin_por_tunel.py`. Se verá en el servidor con la publicación siguiente.
    - Registro de accesos: escribe en producción (`/data/accesos.log`, 1.489 líneas a las 17:55). Rotación probada en un Caddy de prueba con la imagen de producción (`roll_size 1MiB` para acelerarlo; Caddy no baja de 1 MiB): rota, comprime a `.gz` y no borra nada (`roll_keep -1`); la de 24 h y la de 30 días usan el mismo mecanismo, no se esperan.
    - Clave de ingesta cambiada sin parar: con la API en marcha, creada A (la API la acepta), creada B (aceptan las dos), revocada A (A da 401, B sigue), revocada B. `/salud` 200 todo el rato. Sin clave viva a propósito: la ingesta del servidor está apagada hasta la mudanza.
    - Parada ordenada: con una tarea `perfilar` en curso, `docker stop -t 600` de los cinco `worker`: salieron con código 0 en 7 s y la tarea quedó `hecha` al 100 % (0,029 USD), sin reintento. La publicación hace lo mismo con `docker compose up -d` (SIGTERM y `stop_grace_period: 10m`).
    - Gasto de T16: **0,2620 USD** en 25 llamadas (todas las de la base del servidor, desde el 19-dic; lectura con el propietario de la base): 0,2009 de las cinco tareas a la vez, 0,029 de la parada ordenada y 0,032 de la tarea del aviso. Dentro del sobre de 1 USD.
    - Aviso de `horma-web`: `horma-latido.timer` activo y habilitado (cada 5 min). `worker` parados a las 18:00:25; `/salud/cola` solo falla con trabajo esperando más de 10 min, así que se encoló una tarea `perfilar` (usuaria inventada) a las 18:09; `/salud/cola` pasó a 503 `parada` hacia las 18:19; primer latido de fallo a las 18:23:31; `worker` arriba a las 18:23:51 (`/salud/cola` 200 a los 20 s); primer latido bueno a las 18:28:44 (salida 0). La tarea quedó hecha. Que el correo llegó a Mar lo confirma ella; sin ver el panel de Healthchecks.
  - **19-dic, T16, `cerrar-22.sh`:** lanzado por el túnel con la consola de Netcup abierta como `root` (Mar, 18:29); una sesión SSH nueva por 10.77.0.1 entró bien. `ufw`: 22/tcp solo en `wg0` (v4 y v6); abiertos al público 80, 443 y 51820/udp. Desde fuera, el 22 no responde; 443 `/salud` 200; el 80 redirige. Publicación de la CI con el 22 ya cerrado (#20, `35cdf5ab`), en verde: `/salud` 200; `/costes` 404 desde fuera y 401 por el túnel; `www.hormajobs.com/perfil?x=1` da 301 a `https://hormajobs.com/perfil?x=1` con certificado válido; el Caddy del servidor corre con el `Caddyfile` publicado; ghcr.io, 401 sin sesión.
  - **19-dic, T16, reabrir el 22 (RF-18.17b):** desde la consola de Netcup, como `root`, `ufw allow 22/tcp`; a las 19:13:51 el 22 respondía desde fuera (`SSH-2.0-OpenSSH_9.6p1`). `ufw delete allow 22/tcp`; a las 19:14:11, cerrado desde fuera, con respuesta por el túnel y `/salud` 200.
- [x] T17 — 🛑 Copias probadas con solo datos inventados: la del almacén de OVH, restaurada en una base aparte del
  Postgres local (nunca en la de la Horma de Mar) y comprobada, una vez con cada clave de Mar. Una línea aquí con lo que
  tarda: es la única copia (RF-18.19) y de ahí sale cuánto costaría volver de una avería.
  - **19-dic, T17, clave A:** copia nueva a mano con `copia.sh` (4 s, 269 KB; datos inventados) subida al almacén de OVH, descargada de allí (1 s) y llevada al PC (2 s); restaurada con `C:\Horma-secretos\age-A.txt` en una base aparte del Postgres local (`restaurada_t17_a`, borrada después; ni `horma` ni las demás se tocaron) en 15 s: filas por tabla iguales y 0 documentos (iguales). Hallazgo corregido: `restaurar.sh` abortaba con una copia sin documentos (`tests/test_s18_restaurar_sin_documentos.py`). Esta copia es chica; con los datos de Mar (T18) el tiempo será otro.
  - **19-dic, T17, clave B:** la misma copia, con la clave B que Mar sacó de su gestor a un archivo temporal (se prueba también esa copia; `age` la leyó sin protestar con sus saltos de Windows), en otra base aparte (`restaurada_t17_b`, borrada después): 18 s, filas por tabla iguales y 0 documentos (iguales). Con las dos claves la copia se abre. **Volver de una avería con una copia así de chica: ~25 s entre descargar (1 s), llevarla (2 s) y restaurar (15-18 s)**, sin contar levantar el servidor; con los datos de Mar será otra cifra.
- [x] T18 — 🛑 Espera a T50 de la 014 y al OK de Mar (F27, entregado el 15-dic, no la bloquea): mudanza de los datos de Mar (base y documentos; producción vaciada
  de lo inventado); los originales de sus CV de antes ya se purgaron en el PC, con su
  OK (13-dic; RF-15.42, T36 de la 015); lo cifrado con la clave del PC (`datos_envio` y, si los hubiera, originales guardados con su
  consentimiento) se borra, y Mar vuelve a escribir sus datos del envío cuando un formulario los pida (D-344); sube el tope del modelo de «Horma producción» (5 USD al mes, D-375) según el gasto real de Mar; `worker` del PC y tarea programada de Windows apagados; la ingesta del servidor, encendida.
  - **20-dic, T18, la mudanza (fase 1, ensayo, sin servidor):** copia consistente de la base del PC (201 MB, 46 tablas, migración 0067; `pg_dump -Fc` 37 MB, 9 s) y de los documentos (0), restaurada en un Postgres local aparte (`ensayo_t18_*`, borradas después): filas por tabla iguales, estructura idéntica (750 líneas: dueños, RLS, permisos, funciones, índices), RLS con `horma_app` (sin usuaria 0, otra 0, la suya 65) y secuencias al día, en 21 a 28 s. Guiones y plan fuera del repositorio (una mudanza se hace una vez).
  - **20-dic, T18, previas del servidor (17:04 a 17:07):** SHA publicado `70031971` = `main`, `Caddyfile` igual, 111 GB libres, sin servicios caídos, `/salud` 200, sin `horma_mudanza` ni `horma_inventada`, cierres de envío OK (modo prueba, sin SMTP, sin perfil `envio`). Copia del servidor a las 17:05 («copia subida», `horma-20261220-160552.tar.age`). Huella del `google_sub` de la usuaria 100 del PC = la de la usuaria 1 del servidor: misma cuenta de Google. Dos fallos de los guiones, corregidos sin tocar nada: `bash -s` por stdin lo consumía `docker exec`, y `pg.sh`/`api.sh` usaban `exec` con una función.
  - **20-dic, T18, PC congelado (17:08):** ingestores, `worker` y API parados con 0 ejecuciones, 0 tareas y 0 lotes en curso; Postgres arriba. **La tarea «Horma ingesta diaria» no se pudo desactivar** (Acceso denegado: es de Mar y de nivel limitado): la desactiva y, en el paso final, la quita Mar como administradora (`Disable-ScheduledTask` / `Unregister-ScheduledTask`); hasta entonces, no debe dispararse a las 10:00 del 21-dic.
  - **20-dic, T18, copia final del PC y cambio (17:08 a 17:10):** instantánea consistente (46 tablas, migración 0067, ofertas 31.144, candidaturas 12, usuarias 2, 0 documentos; recuento en vivo = manifiesto; sha256 comprobado tras subirla). Restaurada en `horma_mudanza` en 11 s: filas, migración, estructura y RLS (0 / 0 / 65) como en el origen; 0 filas cifradas con la clave del PC que borrar (`datos_envio` 0, originales con clave 0). Cambio de base en una sola transacción (`horma` → `horma_inventada`, `horma_mudanza` → `horma`): **corte de la web, unos 20 s**; `/salud` y `/salud/cola` 200 por fuera, 0 reinicios. `horma_inventada` y la base y las copias del PC se conservan.
  - **20-dic, T18, claves y copia (17:10 a 17:11):** revocadas las claves de ingesta del PC y creada la del servidor (`hk_` + 43, solo en `.env.produccion`; 1 viva); primera copia con los datos de Mar subida a las 17:11 (`horma-20261220-161112.tar.age`). «Cuenta», solo lectura: `cv_base` 0, `cv_base_versiones` 0, candidaturas con `cv_base_id` 0 de 12.
  - **20-dic, T18, entrada de Mar (17:15 a 17:20):** al abrir hormajobs.com con la cookie vieja (usuaria 1, que ya no existe) salía en bucle «Ha cambiado la política de privacidad»: la API acepta el id de la sesión sin comprobar que la usuaria exista y `ver_politica` actualiza 0 filas y responde 204. Con cookie nueva, entró a las 17:18 con su usuaria 100 (política 2026-12-12 ya vista); justo tras el callback salió una vez «Sin conexión» (el service worker no llegó a pedir `/`; Caddy y la API, sin 4xx ni 5xx ni reinicios; causa no confirmada). A las 17:20 Mar dijo «todo bien»: perfil y 12 candidaturas. Para el PR siguiente (no este): rechazar la sesión de una usuaria que no existe, y revisar la primera navegación tras el login con el service worker.
  - **20-dic, T18, ingesta encendida (17:22):** `COMPOSE_PROFILES=ingesta,navegador`, `LIMITE_OFERTAS_POR_MINUTO=600`, `HORMA_INGESTA_MAX_PASADAS=2` (copia previa del `.env.produccion`); `APIFY_TOKEN` sigue vacío (lo pone Mar antes de T19). Duración de la fase 2 hasta encender: 18 min. El programador lanza cada fuente cuando le toca (la primera, a las 20:31 del 20-dic; la última, a las 16:06 del 21-dic), así que la primera pasada completa dura ~23 h. Tope diario de ingesta sin tocar (1 USD; cuenta solo el analizador del catálogo y Apify). **Primera tanda (20-dic, 20:31 a 21:30):** 25 de las 39 fuentes hechas (3.098 ofertas recibidas, 1 nueva: casi todas ya estaban, el PC las trajo esa mañana), 0 con error, 0 en curso; coste de ejecución 0 USD; gasto total del día 0,5162 USD (0,001 más que antes de encender; el tope de 1 USD, sin tocar y sin falta); sin ofertas elegibles por analizar; 0 reinicios, memoria disponible 5,8 GB y disco al 12 %. Mañana, 21-dic, las 39 vuelven a vencer, por hora local: 01:00 (1), 08:00 (24), 09:00 (12), 10:00 (1) y 16:00 (1); hueco sin ninguna entre las 11:00 y las 15:59, y entre las 2:00 y las 7:59. *(Falta la tanda de mañana, hasta las 16:06, y que Mar desactive la tarea de Windows.)*
  - **21-dic, T18, cierre (16:39):** primera pasada completa: las 39 fuentes han corrido desde el 20-dic (20:31) y pasan 38 (última ejecución «hecha»); `himalayas` dio 429 a las 8:48 y pide esperar unas 16 h (límite de la fuente, no del servidor). 0 ejecuciones en curso, gasto de hoy 0,439 USD (tope 1 USD), 0 reinicios, disco al 23 %, copia de las 4:00 subida. Fusionados, de 11:13 a 12:36 y cada uno con su despliegue comprobado (`/salud` 200, 0 reinicios, ghcr.io en 401): #31 (T18), #27, #28, #29 y #30. Pendiente de Mar: quitar la tarea de Windows «Horma ingesta diaria» (hoy, desactivada) como administradora; no se borra nada del PC (base y copias) ni `horma_inventada` sin otro OK suyo.
  - **22-dic:** Mar quitó la tarea de Windows «Horma ingesta diaria» (comprobado: ya no existe).
  - **Para T19 (lo que queda en manos de Mar o abierto):** (1) desactivar y, al final, quitar la tarea de Windows «Horma ingesta diaria» como administradora (`Disable-ScheduledTask -TaskName 'Horma ingesta diaria'`; luego `Unregister-ScheduledTask … -Confirm:$false`); (2) poner `APIFY_TOKEN` en el servidor antes del recorrido; (3) el PC está congelado (API, `worker` e ingestores parados; Postgres arriba) y **no se borra nada**: ni su base ni sus copias (`Extra Horma jobs\copias\horma-mudanza-21dic.*` es la última) ni `horma_inventada` del servidor, hasta que pasen todas las fuentes (21-dic, 16:06) y Mar dé su OK aparte; (4) el tope diario de ingesta sigue en 1 USD (el OK de Mar de subirlo a 2 o 3 valía solo para el 20-dic); (5) no hay vuelta barata al PC: volver exigiría volcar el servidor y restaurarlo allí; (6) la usuaria 184 (sin correo, vacía, última entrada 9-dic) viajó tal cual; (7) cada fusión en `main` reinicia los contenedores: fusionar en un hueco entre ejecuciones.
- [x] T19 — Puerta de la parte 2: 🛑 recorrido completo de Mar en producción. `specs/index.md`, PRD y `system.md` al
  día; PR.
  - **22-dic:** Mar da el recorrido por bueno, filas 1 a 8. Ningún correo a empresas; `horma-web` y `copia-horma` en verde y los avisos llegan. Desde el 21-dic, una caída de 5 min (21-dic, 12:02 a 12:07). Causa (comprobada el 23-dic): un despliegue recreaba la API y el vigilante, que mira cada 5 min, la pilló en ese momento; no fue una avería.

### Después
- [ ] T20 — 🔒 Puerta del paso 9 (D-261). 🛑 Mar elige el entorno de pruebas: otro proyecto de Compose en el mismo
  servidor, con su base y su subdominio (0 €), o un servidor pequeño aparte (precio, el de entonces). Solo datos inventados. Y,
  antes de la primera usuaria, otra restauración de prueba (RF-18.19).
  - **Pregunta a Mar (28-dic):** ¿el entorno de pruebas va en este servidor o en otro aparte?
    - **A · Mismo servidor** (otro proyecto de Compose, con su base y su subdominio): 0 €. Comparte memoria, disco y
      máquina con la Horma real: una prueba que se desboque o un despliegue mal hecho la puede tirar.
    - **B · Servidor aparte** (Netcup VPS 500 G12.5: 2 núcleos, 4 GB, 64 GB; a 1 mes): **unos 9,50 € al mes**, o 10,50 €
      en Núremberg (netcup.com, leído el 28-dic, con IVA alemán; con el español puede variar algo). Que 4 GB basten es
      una estimación: se mide al montarlo.
    - **Recomiendo B.** Con usuarios y cobro, las migraciones, los despliegues, las pruebas de ataque y la restauración
      se ensayan sin poder tocar sus datos ni tirar el servicio; y sigue valiendo al abrir. Se contrata a 1 mes y se
      puede dar de baja.

- [x] T21 — Construir las imágenes tras un antivirus que intercepta el TLS (8-dic, D-216; `docker/con-ca-local.sh`, `docker-compose.override.example.yml`): el certificado raíz del antivirus entra como secreto de BuildKit `ca_local`, solo en los `uv sync`, `apt` y `playwright install`, y no queda en la imagen. Sin el secreto (CI, OVH) todo se construye igual que antes.