---
type: plan
title: despliegue — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 018 (paso 11 del PRD), con Horma entera en un servidor propio, en Netcup (D-264 y D-365). Parte 1, en el carril B, en dos ramas locales a 0 USD (varios worker y gasto; guion del servidor, publicar y copias). Parte 2, con el servidor ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365), una rama de producción más las cuentas de Mar, por 19,50 € al mes con IVA.
tags: [plan, servidor, despliegue, cola, copias]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue — Plan

Rutas relativas a `horma/`, del 7-dic. El paso 3 (carril A) toca algunos de estos archivos a la vez: se comprueban
antes de tocar. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** Vercel, la base gestionada y el servidor de ingesta aparte (D-264), y con ellos
las rutas de la cola, los crons, el plazo por tarea, los trozos, el empujón, los CV en Postgres, el límite de 4 MB, la
ingesta en trozos, Scrapy fuera del paquete, el pooler y los límites de ritmo en Postgres. También, Kubernetes,
Coolify o un panel de despliegue (el Compose de hoy basta) y construir las imágenes en el servidor (la RAM se la
quedan los `worker`). Lo nuevo: una migración pequeña de la cola, un hilo de latido, un cerrojo para las periódicas, una
ruta de salud y la carpeta `deploy/` con cuatro guiones.

## Arquitectura
```
Internet ─> Caddy (80/443, HTTPS automático) ─> API ─┐
                                                     ├─> Postgres (sin puerto abierto) <─ worker ×5 (cola y periódicas)
ingestor e ingestor-navegador ─> API (clave de ingesta) ┘
navegador-envio (paso 7, D-256) ─> API (su clave)
Cada día, 04:00: copia.sh ─> copia cifrada ─> almacén de OVH, otra empresa ─> latido al servicio de aviso
GitHub: PR fusionado en main ─> CI construye las imágenes (SHA) ─> GHCR ─> SSH ─> publicar.sh en el servidor
Servicio de aviso (fuera) ─> /salud, /salud/cola y el latido de la copia ─> correo a Mar
```

## Parte 1 · Rama `despliegue-tareas` (T y G; RF-18.1 a 18.10)
- **Reclamar (migración `s18_cola`):** `reclamar_tarea()` pasa a `plpgsql`. (1) `pg_advisory_xact_lock` con una
  constante: una reclamación a la vez (milisegundos), así «una por dueña» es exacta sin cerrojo por dueña. (2) Las «en
  curso» con `actualizada_en` de hace más de 5 min vuelven a «pendiente» (el intento cuenta). (3) Toma la pendiente
  más antigua (`order by id`, `for update skip locked`) cuya dueña no tenga otra en curso; dueña = `usuaria_id` o, en
  `procesar_oferta`, la dueña de la oferta; sin dueña, sin esa condición. (4) Suma el intento y anota
  `actualizada_en = now()`. Sin columnas nuevas: `tareas.actualizada_en` ya existe (migración 0020).
- **Latido:** `worker.procesar_una` arranca un hilo que, cada 60 s y mientras dure la tarea, pone
  `actualizada_en = now()` en su fila con una conexión propia; se para al terminar. `reencolar_interrumpidas` deja de
  llamarse al arrancar: la regla de los 5 min la sustituye.
- **Parada ordenada:** el `worker` atrapa `SIGTERM`: termina la tarea en curso y sale sin reclamar otra. En el
  Compose de producción, `stop_grace_period: 10m` para `worker`.
- **Periódicas una sola vez:** cada `comprobar_*` de `worker.py` toma `pg_try_advisory_lock(<constante de la
  periódica>)` en una conexión propia y lo suelta al acabar; si no lo consigue, la salta. Postgres va sin pooler: un
  cerrojo de sesión es seguro. Si el `worker` muere, Postgres lo suelta al cerrar la conexión. Las tareas
  programadas del envío (spec 011, RF-11.35) entran igual.
- **Varios `worker`:** en `docker-compose.prod.yml`, `deploy.replicas: ${HORMA_WORKERS:-5}`; en local sigue 1.
  **Conexiones:** `db.py` lee `DB_CONEXIONES` (grupo, 3 en el `worker`; la API, como hoy) y `max_overflow=0` en el
  `worker`. Con 5 `worker` (3 + el checkpointer cada uno), la API (15 + 1) y las herramientas, unas 40, por debajo de
  las 100 de Postgres. Un test suma lo que declara el Compose.
  *(Lo del checkpointer, sustituido por RF-10.19: una conexión menos por `worker` y otra en la API.)*
- **Cola parada:** `GET /salud/cola` en `web/routers/salud.py` → `web/services/salud.py` (los routers no tocan la
  cola: contrato de import-linter). Una consulta: pendiente más antigua de más de 10 min y ninguna en curso con
  `actualizada_en` de menos de 5 min → 503 con `{"estado": "parada"}`; si no, 200 con `{"estado": "ok"}`. Sin sesión,
  como `/salud`.
- **Gasto:** `gateway.completar` registra cualquier excepción del proveedor (`cerrar("error")`) antes de relanzarla.
  `procesar_una` pasa a `capturar` un `al_cerrar(llamada)` que, en una transacción corta, guarda la llamada en
  `llm_llamadas` y la suma al coste de la tarea (`horma.llm` sigue sin tocar la base, RT-02). Al acabar, otra
  transacción guarda el resultado y marca «hecha»; si falla, «error» o «pendiente» con el motivo. Nunca relanza: el
  bucle del `worker` sigue. Al empezar, el tope de la tarea es el menor entre su tope restante y
  `presupuesto.restante_hoy(dueña)`; por debajo de `MIN_USD`, termina con `presupuesto.TEXTO` sin llamar al modelo.
- **Ajustes nuevos** (`config.py`, `.env.example` y `.env.produccion.example`): `HORMA_WORKERS` (solo Compose),
  `DB_CONEXIONES`.

## Parte 1 · Rama `despliegue-servidor` (S; RF-18.11 a 18.15)
Carpeta nueva `deploy/`, con `README.md` (qué hace cada guion y en qué orden). Los guiones, en `bash` y con
`shellcheck` en la CI.
- **`preparar-servidor.sh`** (se puede repetir): usuario `horma` con la clave SSH de Mar; `sshd` sin contraseña ni
  `root`; `ufw` con 22, 80 y 443; `unattended-upgrades` solo de seguridad; Docker y su plugin de Compose desde el
  repositorio oficial; carpeta `/srv/horma` con el Compose; `.env.produccion` con permisos 600; temporizador de
  `systemd` para la copia diaria. Los secretos internos (contraseñas de los roles de la base, `SESSION_SECRET`) se
  generan en el servidor y no se imprimen.
- **Imágenes en la CI** (`.github/workflows/desplegar.yml`): al entrar en `main` y con `calidad` en verde, construye
  `horma` (la de la API, que usan también `worker` e `ingestor`) y `horma-navegador` (`docker/navegador.Dockerfile`)
  y las sube a GHCR etiquetadas con `github.sha`. Las imágenes son privadas (D-269): el servidor las baja con un token de solo lectura; no llevan secretos (`.dockerignore` lo vigila y un
  test lo comprueba). Después, SSH al servidor con la clave de publicar.
- **Clave de publicar:** en `authorized_keys`, con `command="/srv/horma/deploy/publicar.sh"` y `restrict`: solo puede
  lanzar ese guion con un SHA. La privada vive solo en el entorno `produccion` de GitHub.
- **`publicar.sh <sha>`:** comprueba que el SHA es de `main`; descarga las imágenes; copia local de la base
  (`pg_dump`, guarda la última); `alembic upgrade head` con el rol migrador en un contenedor de un solo uso; si falla,
  para sin publicar. `HORMA_VERSION=<sha> docker compose … up -d`; espera a `/salud` hasta 2 min; si no responde,
  vuelve a `up -d` con el SHA anterior (anotado en `/srv/horma/version`) y da un latido de fallo al servicio de
  aviso, que escribe a Mar.
  Vuelta atrás a mano: `publicar.sh <sha anterior>`. El Compose de producción usa `image: …:${HORMA_VERSION}` en vez
  de `build`.
- **`copia.sh`** (cada día a las 04:00): `pg_dump -Fc` de la base y `tar` del volumen `horma_archivos`; cifrado con
  `age` para las dos claves públicas de Mar (`-r` dos veces: cualquiera de las dos privadas la abre; ninguna entra en el
  servidor); subida con `rclone` al almacén de objetos de
  OVH, en la UE y en otra empresa que el servidor; borra lo de más de 14 días; latido al servicio de aviso solo si todo sale bien; si el disco pasa
  del 80 %, latido de fallo.
- **`restaurar.sh <copia> <base destino>`:** descarga, descifra con cualquiera de las dos claves privadas de Mar, restaura en la base que se le diga y compara filas por tabla y huellas de los documentos con el manifiesto de
  la copia. Se niega con la base de producción salvo con `--encima-de-produccion` y confirmación escrita.
- **Pruebas en local** (en el worktree, con Docker): un Compose de prueba con MinIO en vez del almacén de OVH y una
  clave `age` de usar y tirar; publicar A, después una B rota y ver que vuelve A.

## Parte 2 · Rama `despliegue-produccion` y cuentas (RF-18.16 a 18.23)
- **Cuentas, en este orden (cada una con 🛑):** servidor de Netcup (VPS 1000 G12.5, en Núremberg, a 1 mes); almacén de
  objetos de OVH en la UE; servicio de aviso (Healthchecks.io, D-380); Sentry. Después, dominio (el del paso 7, D-180) apuntando al servidor,
  Google con su dirección de vuelta y límite de gasto en la cuenta del modelo.
- **WireGuard (D-328):** `deploy/cerrar-22.sh` (se puede repetir): instala WireGuard en el servidor, da de alta las claves
  públicas del PC de Mar y de la CI, abre su puerto UDP, comprueba que se entra por SSH por la red privada con la clave de
  siempre y, solo entonces, cambia `ufw` a 80, 443 y el UDP abiertos y 22 solo por `wg0`. La CI queda limitada al 22.
  Caddy sirve las pantallas de administración (`/costes`, `/envios`, `/ingesta`, `/catalogo` y sus `/api` (las rutas con `exigir_admin`)) solo a la red de WireGuard y devuelve 404 al resto. `desplegar.yml` levanta el túnel con
  `WG_CI_CONF` (secreto del entorno `produccion`) antes del paso SSH. Respaldo: la consola de Netcup (acceso por navegador, en su panel SCP)
  para volver a abrir el 22. Primera vez: el 22 sigue abierto hasta que T16 prueba el acceso por WireGuard.
- **Secretos:** Mar rellena `.env.produccion` en su PC (ignorado por git, nunca por el chat) con las claves de fuera
  (modelo, Google, correo, almacén, Sentry). El agente lo copia al servidor con `scp` sin leerlo; los internos se
  generan allí (`preparar-servidor.sh`).
- **Primera vez:** `preparar-servidor.sh`, primera publicación, comprobaciones con datos inventados (T16) y copia
  restaurada (T17). La ingesta del servidor, apagada hasta la mudanza (sin los perfiles `ingesta` y `navegador` del
  Compose): lo que entrara antes se perdería al restaurar la base de Mar.
- **Mudanza (tras T50):** `pg_dump` de la base de Mar y `tar` de sus documentos, restaurados en el servidor (que se
  vacía de lo inventado); se apagan el `worker` del PC y la tarea programada de Windows (`scripts/ingesta-diaria.ps1`)
  y se enciende la ingesta del servidor.
- **Cambiar la clave de ingesta:** crear la nueva, ponerla en el servidor y retirar la vieja (la API admite varias).
- **Navegador del envío (D-256):** cuando exista (spec 011, parte 2), un servicio más del Compose, con su clave y sin
  `DATABASE_URL` ni la clave del modelo.

## Costes
| Concepto | Coste |
|---|---|
| Parte 1 | 0 USD: sin modelo (tests simulados) y sin cuentas |
| Servidor Netcup VPS 1000 G12.5, en Núremberg, a 1 mes y sin alta | 19,50 € al mes con IVA [L, 13-dic; D-365] |
| Almacén de objetos (copias de 14 días) | Céntimos al mes: unos pocos GB [E] |
| Servicio de aviso, Sentry, WireGuard y GHCR | 0 (planes gratuitos; imágenes privadas con token de solo lectura, D-269) |
| Comprobaciones en producción (T16) | Sobre de 1 USD de modelo [E]: unas candidaturas y una recomendación con datos inventados |
| **Total desde que se contrate** | **19,50 € al mes con IVA, más los céntimos del almacén** (con Vercel, ~40-55 USD) |
| Entorno de pruebas, en el paso 9 | 0 (otro proyecto en el mismo servidor) o un servidor pequeño aparte (precio, el de entonces); se elige entonces |

El dominio y el correo de SES son del paso 7 (D-180) y no cambian.

## Orden
Parte 1, ya, en el carril B (D-260), a la vez que el paso 3: `despliegue-tareas` → `despliegue-servidor`, un PR cada
una. Primero las tareas, que tocan la cola y el gasto; después los guiones, que no tocan `horma/`. Parte 2, cuando
el servidor, ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365): las cuentas y `despliegue-produccion` (solo los retoques que salgan); la mudanza, tras
cerrar T50 (15-dic). Estimación: 1 día la parte 1 y 1-1,5 la parte 2 [E]; con Vercel eran 3 y 2.
