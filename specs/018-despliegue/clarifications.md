---
type: clarifications
title: despliegue — Aclaraciones
description: Decisiones que sostienen la spec 018 (paso 11 del PRD) — D-221, D-256, D-260 a D-262, D-264 (Horma entera en un servidor propio, 7-dic), D-299 y D-328 (red privada con WireGuard, 11-dic) y D-365 (en Netcup, 13-dic) —, las alternativas comparadas, lo que queda de la revisión externa, el inventario comprobado en el código y los supuestos de Opus. Firmada el 7-dic.
tags: [clarify, servidor, despliegue, cola, copias]
status: active
sources: [../prd.md, ../system.md, ../011-aplicacion-autonoma/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en los informes F14, F16, F17 y F28 (`docs/investigacion/`), documentos de trabajo fuera
del repo. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| D-221 | Todo vale con usuarias reales y cobrando: nada que haya que deshacer al abrir |
| D-256 | El navegador del envío, en un contenedor que pide cada envío a la API con su clave, sin contraseña de la base ni clave del modelo; con D-264, en el mismo servidor |
| D-260 | Dos carriles de construcción; la 018 va en el B, a la vez que el paso 3 |
| D-261 | Se despliega en la semana 2 (14 a 20-dic), solo con la cuenta de Mar; comprobaciones en producción con datos inventados y copia restaurada en el Postgres local; el entorno de pruebas, en la puerta del paso 9 |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado; un lote de pruebas al cerrar cada paso; un sobre de gasto por paso |
| **D-264** | **Horma entera en un servidor propio en la UE**, con el Docker Compose de producción de hoy. Copia diaria cifrada fuera del servidor y aviso externo gratuito. Riesgo aceptado: una sola máquina y la base a nuestro cargo. El profesor recomendó Vercel; Mar elige el servidor propio por coste (7-dic). Era en OVH (VPS-2): proveedor, plan y precio, en D-365 |
| D-299 | **Red privada para administrar** (9-dic): el puerto 22 se cierra al público; SSH y las páginas de administración, solo por la red privada; la consola del proveedor, de respaldo. Iba a ser con Tailscale; cambiada por D-328 |
| D-328 | **WireGuard propio** en vez de Tailscale, cuyo plan gratuito no admite uso comercial (11-dic, 13:47; Mar: «WireGuard propio (Recomendado)»). Cambia D-299: el 22 y `/admin` quedan solo por WireGuard; GitHub Actions entra con una clave fija limitada a publicar |
| **D-365** | **El servidor, en Netcup** (13-dic): VPS 1000 G12.5 (4 núcleos, 8 GB, 128 GB) en Núremberg, Alemania; a 1 mes, **19,50 € al mes con IVA**; suplente, Contabo. Mar, 19:51: «si», a «¿Contratamos el servidor de Horma con Netcup, por 19,50 € al mes con IVA, y dejamos Contabo de suplente?»; 20:16: «sí, fijamos Núremberg», a «¿Fijamos el servidor en Núremberg, por 2,54 € más al mes (19,50 € en total, con IVA)?». Netcup no hace copia automática: queda una sola, la propia, y volver de una avería llevaría unas horas. El dominio, el DNS y el almacén de copias siguen en OVH. La parte 2 (T14 a T17) empieza cuando Mar lo contrate |

**Cambiadas por D-365:** D-326 y D-327 (VPS-2 de OVH, cuándo y a qué precio), D-339 y D-351 (la copia automática de
OVH) y D-357 (aplazarlo): el VPS-2 se agotó en OVH antes de contratarlo.

**Cambiadas por D-264:** D-232 y D-248 (servidor de ingesta aparte), D-233 (Postgres gestionado), D-250 y D-263
(tareas en funciones de Vercel, crons y empujón), D-251 (CV en Postgres: siguen en disco, dentro de la copia), D-252
(nombre del paso 11), D-257 (límites de ritmo en Postgres: en espera, con un solo proceso de API valen en memoria) y
D-258 (base de pruebas en Aiven: se elige en el paso 9). D-256 sigue, en el mismo servidor.

## Alternativas comparadas (7-dic)
Comparación con la que se eligió el servidor propio. El proveedor se volvió a comparar el 13-dic (D-365).

Precios sin IVA salvo que se diga, leídos el 7-dic. Fuentes: páginas de OVH (VPS y opciones), Hetzner (ajustes de
precio de 2026), Oracle (Always Free), Railway (planes y residencia), Scaleway (bases gestionadas) y F14.

| Opción | Al mes | Por qué no |
|---|---|---|
| **A · Todo en un servidor propio (elegida; entonces, en OVH)** | ~8,3 € + IVA (~10 €) | — |
| B · Vercel Pro + base y lectura en OVH | ~30 USD | La base, abierta a internet y a nuestro cargo, y toda la adaptación a Vercel |
| C · Vercel Pro + base gestionada + servidor aparte (plan anterior) | ~40-55 USD | Cuatro veces más; tres proveedores y aun así un servidor que cuidar; ~3 días más de construcción |
| Vercel Hobby | 0 | Prohíbe el uso comercial (D-221) |
| Oracle Always Free | 0 | En 2026 bajó a 2 núcleos y 12 GB, apaga las máquinas paradas y a menudo no tiene hueco en Europa |
| Bases gratuitas (Supabase, Neon, Aiven) | 0 | 0,5-1 GB y sin copias (F14) |
| Railway | 5 USD + uso | No sale más barato y guarda los registros en EE. UU. |
| Hetzner | 5,49-8,49 € | Dos subidas en 2026 y sus planes baratos, agotados para clientes nuevos |
| Scaleway (base gestionada DB-DEV-S) | ~11,4 € solo la base | Más que el servidor entero |

## Revisión externa (7-dic, D-263): lo que queda
De las 12 mejoras aplicadas a la versión para Vercel, siguen las que no dependían de Vercel:

| # | Qué | Dónde |
|---|---|---|
| 1 | El gasto de cada llamada al modelo se guarda al terminarla | RF-18.9, T08 |
| 2 | Comprobaciones en producción con datos inventados antes de mudar los de Mar | RF-18.21, T16 |
| 3 | Ninguna rama se publica sola; se publica el commit que migró; vuelta atrás; copia antes de migrar | RF-18.12, 18.13, T11 |
| 4 | Las tareas sin dueña se reclaman; «una por dueña» exacta con dos reclamaciones a la vez | RF-18.2, T02 |
| 11 | Servidor endurecido; aviso si la cola se para | RF-18.7, 18.17, T07, T14 |

Las demás (crons, cerrojos de 15 min para funciones, plazo y trozos, Scrapy fuera, base con TLS verificado, aviso de
4 MB, despertador y empujón) solo servían en Vercel y salen con D-264.

## Inventario comprobado en el código
Sobre `main` del 7-dic (8b67c30). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| `worker` en bucle sin fin, una tarea cada vez, con las periódicas dentro | `web/queue/worker.py:591-610` | Varios `worker` repetirían las periódicas: cerrojo (RF-18.5) |
| Al arrancar devuelve a la cola todas las «en curso» | `reencolar_interrumpidas`, `worker.py:595` | Con varios `worker` robaría las tareas vivas: latido (RF-18.3) |
| Reclamar con `SKIP LOCKED`, sin regla por dueña | `reclamar_tarea()`, migración 0001; `web/queue/cola.py` | Dos tareas de la misma usuaria a la vez podrían pasar su presupuesto (RF-18.2) |
| `tareas.actualizada_en` ya existe; `tareas.usuaria_id` admite nulo | Migraciones 0020 y 0002 | El latido no pide columnas nuevas; hay tareas sin dueña |
| Grupo de conexiones por defecto (hasta 15) y una fija del checkpointer por proceso | `web/db.py:17`; `web/checkpointer.py` | 5 `worker` con el grupo de hoy rozarían las 100 de Postgres (RF-18.6) |
| Tres fallos de gasto (`mejoras-futuras.md`, 2b) | `llm/gateway.py:97`; `worker.py:516-521`; `web/services/presupuesto.py:24` | RF-18.8 a 18.10 |
| Perfil de producción con Caddy (solo 80 y 443), Postgres sin puerto y `--proxy-headers` | `docker-compose.prod.yml` | Ya probado en la spec 004: es la base de la parte 2 |
| Contenedores sin `root` | `Dockerfile` (usuario `horma`); Caddy con `1000:1000` | — |
| El ingestor habla con la API con su clave, sin contraseña de la base | `docker-compose.yml`, servicios `ingestor` e `ingestor-navegador` | La lectura de ofertas no necesita secretos de la base |
| Una imagen para API, `worker` e `ingestor`; otra para el navegador | `Dockerfile`; `docker/navegador.Dockerfile` | Dos imágenes en la CI |
| CV en el volumen `horma_archivos` | `web/services/cv.py`; `docker-compose.yml` | Entran en la copia con un `tar` (RF-18.14) |
| Límites de ritmo en memoria | `web/limites.py` | Con un solo proceso de API, valen |
| Tarea programada de Windows para la ingesta | `scripts/ingesta-diaria.ps1` | Se apaga en la mudanza (T18) |

## Supuestos de Opus (sin pregunta; corrígelos al firmar)
Consecuencias técnicas con una sola salida razonable (D-262). Todas siguen valiendo con usuarias y cobrando (D-221).
- **Centro de datos:** Núremberg, Alemania (D-365). Las copias, en el almacén de OVH, en la UE (propuesta: Gravelines o
  París); la región se fija al crearlo (T15).
- **Cinco `worker`:** NFR-07 pide cinco usuarias a la vez. Con ~300 MB cada uno caben de sobra en 8 GB, junto a
  Postgres, el navegador y Caddy, porque las imágenes se construyen en la CI.
- **Latido de 60 s y vuelta a la cola a los 5 min:** una llamada al modelo puede tardar hasta 24 min en el peor caso
  (240 s × 3 × 2), así que sin latido una tarea viva parecería muerta.
- **Parada ordenada de 10 min:** cubre una candidatura normal. Si una tarda más, el latido la devuelve a la cola.
- **Periódicas con cerrojo de sesión de Postgres:** sin pooler, la sesión es del `worker` que lo pidió, y Postgres lo
  suelta si el proceso muere.
- **Cola parada a los 10 min:** más que los 5 de la versión anterior, para no dar falsas alarmas mientras se publica.
- **CV en disco:** siguen en el volumen, como hoy, y entran en la copia. Pasarlos a Postgres (D-251) era por Vercel.
- **Límites de ritmo en memoria:** con un solo proceso de API valen; si un día la API corre en varios, se retoma D-257.
- **Imágenes en GHCR, privadas, con token de solo lectura (D-269):** el servidor no construye y volver atrás no
  reconstruye; las baja con `docker login` y un token de solo lectura (`read:packages`) que Mar pone en su
  `.env.produccion` (`GHCR_USUARIA`, `GHCR_TOKEN`). No llevan secretos de todos modos. 0 €.
- **Publicar al fusionar en `main`:** solo Mar fusiona; el agente nunca. Con usuarias, publicar a mano sería un
  olvido esperando a pasar.
- **Clave de publicar restringida:** en `authorized_keys`, solo puede lanzar `publicar.sh`. Si se filtrara desde
  GitHub, solo serviría para publicar una versión de `main`.
- **Migraciones en el servidor:** la contraseña del migrador vive en el `.env.produccion`, junto a las demás; la base
  no sale de la máquina.
- **Copia antes de migrar:** automática y local, la última; las diarias van fuera.
- **Cifrado con `age` para dos claves de Mar:** cualquiera de las dos abre la copia. Las privadas, en dos sitios
  suyos distintos (p. ej., su PC y su gestor de contraseñas, o una copia en papel), nunca en el repo ni en el
  servidor: si alguien entra en el servidor, no lee las copias antiguas. Se prueban en cada restauración. Descartado
  dejar el cifrado al almacén de OVH: quien entrara en la cuenta leería los CV.
- **14 días de copias:** cubre dos semanas de un fallo sin ver. Lo que una usuaria borra desaparece de las copias en
  14 días; se escribe en el registro del RGPD (spec 015).
- **Servicio de aviso (D-380, 18-dic):** solo Healthchecks.io gratuito (latidos; 20, sin límite comercial en su página de
  precios), con dos checks: `copia-horma` (diario) y `horma-web` (5 min; el servidor pide `/salud` y `/salud/cola` y da
  el latido). Si el servidor cae, el latido no llega y avisa igual. UptimeRobot, que el supuesto del 11-dic añadía para
  la web, sale: una cuenta menos. Se pierde solo un fallo que se vea desde fuera y no desde el servidor. Better Stack
  gratuito, descartado: solo uso personal.
- **Secretos:** las claves de fuera las escribe Mar en su `.env.produccion` y el agente lo copia sin leerlo; las de
  dentro se generan en el servidor.
- **`HORMA_CLAVE_DATOS` (D-344, 11-dic, 19:31):** «A · Clave nueva y reescribes (Recomendado)». Producción estrena la
  suya (RF-18.18); Mar la guarda además aparte (D-336). En la mudanza, lo cifrado con la del PC (`datos_envio` y, si
  los hubiera, originales guardados con su consentimiento) se borra, y Mar vuelve a escribir sus datos del envío cuando un
  formulario los pida. Descartadas: la misma clave que en local (quedaría en los `.env` de trabajo) y recifrar en la
  mudanza (~medio día de código).
- **WireGuard (D-328, 11-dic; supuestos técnicos, D-262):** (1) el servidor escucha en un puerto UDP (51820), que no
  contesta a quien no tenga una clave dada de alta; (2) `ufw` deja abiertos 80, 443 y ese UDP, y el 22 solo por `wg0`, y
  no antes de comprobar que se entra por la red privada; (3) «páginas de administración» son `/costes`, `/envios`, `/ingesta`, `/catalogo` y sus `/api` (las rutas con `exigir_admin`) (Horma no tiene `/admin`; corregido el 19-dic): Caddy las
  sirve solo a la red de WireGuard y da 404 al resto; en el PC de Mar, la IP del servidor va por el túnel (se comprueba en
  T16); (4) la clave privada de cada equipo se genera en él y no pasa por el chat; la de la CI es fija, vive como secreto
  `WG_CI_CONF` del entorno `produccion` y el cortafuegos solo la deja llegar al 22, donde la clave SSH solo publica;
  (5) no hay tercero que coordine la red: nada nuevo que anotar en la 015; (6) si WireGuard falla, se reabre el 22 desde
  la consola del panel de Netcup (SCP).
- **Errores:** Sentry gratuito (F14), en su región de la UE y sin datos personales.
- **Alertas:** siguen por SMTP, con STARTTLS en el puerto 2587 de Amazon SES (supuesto, D-262, 19-dic): el servidor tiene cerrados el 25, 465 y 587 de salida y el 2587 sí abre. Desde este servidor solo sale correo por SES, no por smtp.gmail.com; `SMTP_PORT=2587` en `.env.produccion`.
- **Supuestos de la parte 2 (15-dic, D-262; el carril B antes de T14):**
  - **Ubuntu 24.04:** Netcup entregó el servidor con Debian 13. Mar lo reinstala desde el SCP («Media» → «Images» →
    Ubuntu 24.04) con su clave pública SSH dada de alta allí; si no está entre sus imágenes, B prepara la oficial
    (`noble-server-cloudimg-amd64.img`, formato qcow2, con la suma de `SHA256SUMS` de Ubuntu) para subirla al panel.
    La contraseña de `root` que llega por correo va al gestor, nunca al chat; tras reinstalar, solo clave SSH
    (`preparar-servidor.sh` ya cierra contraseña y `root`).
  - **Sentry (RF-18.20):** el repositorio no lo usaba. Entra ahora: `sentry-sdk` (<3: la 3.x cambió las opciones),
    `SENTRY_DSN` en `.env.produccion.example` y `horma/logs.py` (`iniciar_sentry`, desde `configurar_logs`). Solo
    arranca con DSN; sin datos por defecto, sin trazas y con un filtro que deja tipo de error y pila (sin petición,
    usuaria, mensaje de la excepción, variables ni migas de pan). Pequeño, sin migración ni pantalla (D-254).
  - **Claves `age` (D-371):** poscuánticas (`age1pq…`); `preparar-servidor.sh` instala `age` 1.4.0 oficial con su
    SHA-256 (solo x86_64) en vez del de Ubuntu 24.04 (1.1.1). Mar genera con la versión actual de su PC.
  - **Cliente de Google:** uno nuevo para producción (RF-18.18), con la URI de vuelta de la guía.
  - **Almacén de copias:** OVH Object Storage, clase Standard, contenedor S3 propio y usuario propio. Otra empresa que el
    servidor (RF-18.14). Región final (16-dic): **París (`eu-west-par`, 3 zonas)**, no Gravelines: es la que OVH propone y
    el formulario trae marcada; en la UE y con tres zonas. Un proyecto nuevo de Public Cloud está en modo Discovery y no
    crea contenedores: hay que activarlo con una recarga de **10 €** (12,10 € con IVA, 16-dic; no reembolsable, 13 meses). Mar
    lo aceptó. Endpoint de la guía, `https://s3.eu-west-par.io.cloud.ovh.net`: sin comprobar hasta T17.
  - **DNS (16-dic):** los dos A que OVH traía de fábrica (raíz y `www`, a 213.186.33.5) se cambiaron a la IP del servidor.
    MX, SPF, DKIM y `_dmarc` de SES, intactos.
  - **Registro de accesos (F27 H4, RF-15.26):** Caddy rotaba solo por tamaño (100 MiB) y, con poco tráfico, el archivo
    activo guardaba IP de hace meses. `roll_interval` no existe en la 2.10.2 (`caddy adapt` lo rechaza); sí en la
    2.11: la imagen sube a `caddy:2.11.9` y el `Caddyfile` rota cada 24 h, borra lo rotado a los 30 días y no limita
    el número de archivos (`roll_keep -1`; de fábrica son 10). Rota al escribir: lo garantiza el aviso web, que pide
    `/salud` cada 5 min. En T16 se comprueba en marcha que rota.
  - **`HORMA_CLAVE_DATOS` (D-344):** ya está en `.env.produccion.example`, vacía y con su aviso, antes de T15.
  - **Administración (D-372):** `horma` usa `sudo` sin contraseña (`/etc/sudoers.d/horma`, validado con `visudo`); root
    no entra por SSH (RF-18.17) y la clave de publicar (`restrict`) no llega a `sudo`. `horma` ya está en el grupo `docker`,
    que equivale a root: el `sudo` no añade exposición y WireGuard y `cerrar-22.sh` se corren sin pasar por la consola.
  - **Para seguir en T15 (16-dic):** servidor 62.83.186.175, Ubuntu 24.04.5. Se entra con `ssh horma@62.83.186.175` y la
    clave `C:\Horma-secretos\horma_ssh` (con frase de paso: Mar la carga en un `ssh-agent` con `ssh-add -t 8h`; el agente
    se abre con `ssh-agent -a <socket>` y se usa con `SSH_AUTH_SOCK=<socket>`). Root no entra; `sudo` sin contraseña.
    Faltan: `.env.produccion` completo (Mar lo rellena; se copia con `scp` sin leerlo), `claves-copia.pub` con las dos
    `age1pq…`, `GHCR_USUARIA`/`GHCR_TOKEN`, la clave de publicar (T16) y WireGuard (`cerrar-22.sh`, T16).
  - **T18 (la mudanza):** espera a T50 y al OK de Mar; F27 (entregado el 15-dic) no la bloquea.
  - **Mudanza de T18, supuestos técnicos (20-dic, D-262):** la base del PC se restaura en una base nueva del servidor y se renombra
    (la de prueba se conserva renombrada hasta que Mar diga); el PC se congela al empezar. En el servidor, `LIMITE_OFERTAS_POR_MINUTO=600`
    y `HORMA_INGESTA_MAX_PASADAS=2`, como en el PC (sin lo primero, la clave de ingesta va a 60 ofertas por minuto); ninguno está en
    `.env.produccion.example`. `APIFY_TOKEN` lo pone Mar antes de T19 (el vigía y «leer URL» lo usan; ninguna fuente activa).
  - **GHCR:** «Desplegar» recreó `horma` y `horma-navegador` al fusionar #7 (15-dic, 18:17) y salieron públicos;
    se pasaron a privados esa tarde (~18:55; 403 sin credenciales, D-269; la visibilidad del repositorio no se toca).
    En cada fusión en `main` se comprueba que siguen privados, antes de T16.

## Sin comprobar (se mide al contratar o en producción con datos inventados)
- Que el puerto 587 salga del servidor. **No sale** (19-dic): se usa el 2587 de SES.
- Cuánto tarda restaurar la copia, la única que hay (T17).
- Cuánto tarda Netcup en entregar el servidor (su web avisa de «un leve retraso») y si Ubuntu 24.04 está en su lista de
  imágenes; si no, se sube la oficial (T14).
- **`publicar.sh` comprueba «SHA de main»** con `git merge-base --is-ancestor` sobre un clon del repositorio en `/srv/horma`
  y hace `git checkout` del SHA: así el servidor tiene el Compose y los guiones de esa versión (7-dic, T11).
- **Latido de fallo:** la misma URL del servicio de aviso con `/fail` (convención de Healthchecks); si el servicio elegido
  usa otra, se cambia en `lib.sh` (7-dic, T12).
- **T11 en local con `docker` simulado:** publicar A, una B que no responde y la vuelta atrás se prueban con un `docker`
  de pega; la prueba con imágenes reales es T16 (7-dic).
- **Secretos de la CI** (entorno `produccion` de GitHub, parte 2): `SERVIDOR_HOST`, `SERVIDOR_HUELLA` y `CLAVE_PUBLICAR`.
- **Sin servidor, sin fallo** (8-dic): mientras no exista `SERVIDOR_HOST`, el paso SSH de `desplegar.yml` se salta (aviso en el log) y el flujo
  acaba en verde; desde el 7-dic fallaba en cada fusión a `main`. Las imágenes se siguen publicando. Al crear el secreto, el paso vuelve solo.
- **Construir tras AVG** (8-dic, T21): en el PC de Mar, AVG Web/Mail Shield re-firma el TLS y `docker compose build` falla con `UnknownIssuer`. Supuesto (D-216, arreglo estable): el certificado raíz de AVG, exportado del almacén de Windows (solo lectura) a `.ca-local/ca.crt`, entra como secreto de BuildKit desde un `docker-compose.override.yml` local; ambos, ignorados por git. `docker/con-ca-local.sh` lo suma a la confianza solo mientras corre cada comando. La CI y OVH no tienen el override y construyen igual.
- **Chromium tras AVG** (8-dic, T21; Mar: «A · Herramienta en la imagen»): Chromium en Linux ignora `/etc/ssl` y `SSL_CERT_FILE`, y solo confía en su base NSS, así que la pasada del SAE y de Castilla-La Mancha fallaba con `ERR_CERT_AUTHORITY_INVALID`. La imagen del navegador lleva `libnss3-tools` y `docker/arranque-navegador.sh`, que carga el certificado de `/run/ca-local/ca.crt` solo si existe (volumen del override local ignorado por git). OVH y la CI no lo montan y arrancan igual; la verificación TLS sigue encendida.
- **Certificado local en la API** (8-dic, T21; Mar, 18:43: «Certificado local en la API»): AVG también cortaba la API (entrada con Google y llamadas al modelo). En el PC de Mar, `api`, `worker` e `ingestor` reciben por el override local (ignorado por git) un bundle certifi + AVG en `.ca-local/bundle.crt` y `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE`; se reinician sin reconstruir. OVH y la CI no lo llevan. El del navegador, con el OK de Mar de las 18:36.
- **Espera antes de reiniciar** (28-dic, D-418; supuesto técnico): 30 min como mucho. Si se agota, no reinicia: sigue la
  versión anterior, latido de fallo y la CI en rojo; con la fuente acabada, basta con relanzar el job. No se publica
  «igualmente» porque nunca se reinicia con una fuente en marcha; una pasada de navegador (hasta 2 h) puede hacerlo fallar.
  Si la base no contesta, cuenta como fuente en marcha.
