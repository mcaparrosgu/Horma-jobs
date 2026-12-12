---
type: tasks
title: despliegue — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 018 (paso 11 del PRD), con Horma entera en un servidor de OVH (D-264). Parte 1, ya, en el carril B, en dos ramas en local a 0 USD, cada tarea con su test, sin cambiar lo que hace Horma y con un solo lote de pruebas de Mar. Parte 2, cuando Mar contrate el VPS (D-357), las cuentas y una rama de producción, cada gasto y cada cuenta con 🛑.
tags: [tareas, ovh, despliegue, cola, copias]
status: active
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas. Rehechas el 7-dic al cambiar Vercel por
OVH (D-264): los números no siguen los del borrador para Vercel.

## Forma de trabajo
- **Cuándo:** parte 1, ya, en el carril B (D-260), a la vez que el paso 3, en su worktree con su `.env`, su `.venv`,
  su base y su puerto; la Horma de Mar (`main`, puerto 8000) no se toca. Parte 2, cuando Mar contrate el VPS
  (D-357), con la parte 1 fusionada.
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
- [x] T12 — Copias: `deploy/copia.sh`, `deploy/restaurar.sh` y su temporizador.
  - **Test:** en local, con MinIO y dos claves `age` de usar y tirar: la copia se abre con cualquiera de las dos y no
    sin ellas; se
    restaura en una base aparte con las mismas filas y las mismas huellas de los documentos; las de más de 14 días se
    borran; con el disco simulado al 85 %, latido de fallo; contra la base de producción se niega sin
    `--encima-de-produccion`.
- [x] T13 — Puerta de la parte 1: suite en verde y 🛑 el único lote de Mar de la parte 1: su recorrido completo en
  local, sin cambios a la vista. `specs/index.md`, PRD y `system.md` al día; PR.
  *(8-dic, 13:45: Mar pasó el lote: «T13 hecho y todo correcto». Parte 1 cerrada. 8-dic: «Desplegar» falla sin `SERVIDOR_HOST`; el paso SSH se salta hasta la parte 2.)*

### Parte 2 · Cuentas y `despliegue-produccion` (RF-18.16 a 18.23) — cuando Mar contrate el VPS (D-357)
- [ ] T14 — 🛑 Gasto (~10 € al mes con IVA): Mar contrata en OVH el VPS-2 en la UE y su copia automática. Antes de
  pagar se confirman la permanencia que exige el precio y el centro de datos (Alemania, Limburgo; sin compromiso, D-327). Mar lee y acepta su
  contrato de encargo del RGPD; OVH, al registro (spec 015). El agente corre `preparar-servidor.sh` y apunta aquí una
  línea por cada casilla de RF-18.17.
- [ ] T15 — 🛑 Cuentas sin gasto o de céntimos: almacén de objetos de OVH en otra región, aviso (UptimeRobot y
  Healthchecks.io, gratuitos), Sentry (región de la UE) y WireGuard en el PC de Mar (D-328; sin cuenta; su clave privada
  no pasa por el chat). Dominio del paso 7
  (D-180) apuntando al servidor, Google con su dirección de vuelta y límite de gasto mensual en la cuenta del modelo.
  Mar rellena su `.env.produccion` y el agente lo copia al servidor sin leerlo. Mar crea sus dos claves de las copias
  (el agente le da los comandos) y guarda cada privada en un sitio distinto; al servidor solo van las públicas. Guarda
  también aparte, fuera del servidor, la `HORMA_CLAVE_DATOS` de producción (D-336): una nueva, no la de su PC (D-344).
  Antes, `.env.produccion.example` gana `HORMA_CLAVE_DATOS`, vacía y con su aviso (hoy falta; test en
  `tests/test_f4_t18_perfil_produccion.py`).
- [ ] T16 — Primera publicación y comprobaciones en producción con datos inventados (D-261), antes de mudar los de
  Mar: migraciones, HTTPS, entrada con Google, salida por el 587, cabeceras de `/static`, puertos abiertos vistos
  desde fuera, cinco tareas a la vez de usuarias distintas, una parada ordenada al publicar, una vuelta atrás, el
  aviso del servicio externo (los `worker` parados 15 min), la clave de ingesta cambiada sin parar, y el acceso por WireGuard
  (D-328): `deploy/cerrar-22.sh`, SSH y `/admin` por la red privada, el 22 y `/admin` cerrados desde fuera, publicar
  desde GitHub Actions entrando por WireGuard y reabrir el 22 desde la consola de OVH. Dentro del sobre
  de 1 USD. Una línea aquí por resultado.
- [ ] T17 — 🛑 Copias probadas con solo datos inventados: una de la otra región, restaurada en una base aparte del
  Postgres local (nunca en la de la Horma de Mar) y comprobada, una vez con cada clave de Mar; y una restauración de la copia automática de OVH en el
  propio servidor. Una línea aquí con lo que tarda cada una.
- [ ] T18 — 🛑 Tras cerrar T50 de la 014 (15-dic): mudanza de los datos de Mar (base y documentos; producción vaciada
  de lo inventado); los originales de sus CV se mudan tal cual y se purgan al desplegar el bloque O de la 015, con su
  OK (RF-15.42, T36); lo cifrado con la clave del PC (`datos_envio` y, si los hubiera, originales guardados con su
  consentimiento) se borra, y Mar vuelve a escribir sus datos del envío cuando un formulario los pida (D-344); `worker` del PC y tarea programada de Windows apagados; la ingesta del servidor, encendida.
- [ ] T19 — Puerta de la parte 2: 🛑 recorrido completo de Mar en producción. `specs/index.md`, PRD y `system.md` al
  día; PR.

### Después
- [ ] T20 — 🔒 Puerta del paso 9 (D-261). 🛑 Mar elige el entorno de pruebas: otro proyecto de Compose en el mismo
  servidor, con su base y su subdominio (0 €), o un VPS-1 aparte (~4,6 € al mes con IVA). Solo datos inventados. Y,
  antes de la primera usuaria, otra restauración de prueba (RF-18.19).

- [x] T21 — Construir las imágenes tras un antivirus que intercepta el TLS (8-dic, D-216; `docker/con-ca-local.sh`, `docker-compose.override.example.yml`): el certificado raíz del antivirus entra como secreto de BuildKit `ca_local`, solo en los `uv sync`, `apt` y `playwright install`, y no queda en la imagen. Sin el secreto (CI, OVH) todo se construye igual que antes.