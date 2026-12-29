# deploy/ — guiones del servidor (spec 018, RF-18.11 a 18.15)

Horma entera en un servidor propio con el Compose de producción (spec 018; D-264 y D-365). Los guiones son `bash`, se revisan con
`shellcheck` en la CI y se prueban en [tests/test_s18_publicar.py](../tests/test_s18_publicar.py) y
[tests/test_s18_servidor_docker.py](../tests/test_s18_servidor_docker.py).

| Guion | Qué hace | Quién lo lanza |
|---|---|---|
| `preparar-servidor.sh` | Deja un Debian/Ubuntu nuevo listo: usuaria `horma` con tu clave SSH y `sudo` sin contraseña (D-372), `sshd` sin contraseña ni `root`, `ufw` con 22, 80 y 443, actualizaciones de seguridad, Docker, `/srv/horma` (repositorio público), `.env.produccion` con permisos 600 y los secretos internos generados allí, temporizador de la copia. Se puede repetir. | Tú, una vez, como `root` |
| `publicar.sh <sha>` | Publica ese SHA de `main`: copia local de la base, migración con el rol migrador, espera (30 min como mucho) a que no haya una fuente en marcha, `up -d` y espera a `/salud` (2 min); si no responde, vuelve a la versión anterior y da el latido de fallo. Si la fuente no acaba a tiempo, no reinicia: avisa igual y se relanza. Un SHA ya publicado es una vuelta atrás: sin copia ni migración. Si publica, borra las imágenes sin uso de más de 48 h (una vuelta atrás las vuelve a bajar; si falla el borrado, la publicación vale igual). | La CI por SSH (clave restringida) o tú a mano |
| `copia.sh` | Cada día a las 04:00: `pg_dump` + documentos + manifiesto (filas por tabla y `sha256` de cada documento), cifrado con `age` para las claves de `claves-copia.pub` (mínimo dos), subida con `rclone`, borrado de lo de más de 14 días y latido. Disco por encima del 80 %: latido de fallo. | El temporizador `horma-copia.timer` |
| `restaurar.sh` | Restaura una copia en una base aparte y comprueba filas y huellas. Se niega con la base de producción salvo `--encima-de-produccion` y confirmación escrita. | Tú |
| `latido-web.sh` | Cada 5 min: pide `/salud` y `/salud/cola` por el dominio público y da el latido al check `horma-web` (o `/fail`). | El temporizador `horma-latido.timer` |
| `cerrar-22.sh` | Cierra el 22 al público: SSH solo por `wg0`. Se niega si la sesión no viene de la red privada o el túnel no tiene un apretón de manos reciente. Respaldo: la consola de Netcup, donde se entra como `root` con su contraseña (`horma` no tiene), y `ufw allow 22/tcp`. | Tú, por el túnel, en T16 |
| `pruebas.sh` | Entorno de pruebas en este mismo servidor (T20; D-435): `subir [sha]`, `parar`, `borrar`. Otro proyecto, otra base y sus secretos en `.env.pruebas`; solo datos inventados. No arranca con el disco al 85 %. | Tú, por el túnel |
| `lib.sh` | Funciones comunes (no se ejecuta). | — |

## Orden de la primera vez
1. En el servidor, como `root`: `HORMA_CLAVE_SSH='ssh-ed25519 …' HORMA_CLAVE_PUBLICAR='ssh-ed25519 …' ./preparar-servidor.sh`
   (la clave de publicar es la pública de la privada que guardas solo en el entorno `produccion` de GitHub).
2. Copia tu `.env.produccion` completo a `/srv/horma/.env.produccion` (por `scp`, nunca por el chat) y pon en
   `/srv/horma/claves-copia.pub` las dos claves públicas de `age` (poscuánticas, `age1pq…`; el guion instala `age` 1.4.0 oficial,
   fijado con su SHA-256, porque el de Ubuntu 24.04 no las entiende; D-371).
3. Las imágenes de GHCR son privadas (D-269). Crea un token clásico de GitHub solo con `read:packages` y ponlo en
   `/srv/horma/.env.produccion` como `GHCR_USUARIA` (tu usuario) y `GHCR_TOKEN`. Es un secreto: nunca por el chat ni
   en el repositorio. `publicar.sh` hace `docker login ghcr.io` con él antes de bajar cada versión.
4. Cada PR fusionado en `main`: `desplegar.yml` construye `horma` y `horma-navegador` con el SHA y lanza `publicar.sh`.

**Si la base está caída**, la espera no deja publicar. En el servidor: `cd /srv/horma && . deploy/lib.sh && dc up -d --wait postgres`
y repite `deploy/publicar.sh <sha>`. Si Postgres no arranca, no hay fuente que cortar:
`git checkout --force --detach <sha> && HORMA_VERSION=<sha> dc up -d`.

## Entorno de pruebas
1. DNS: un registro A de `pruebas.hormajobs.com` a la IP del servidor.
2. En `/srv/horma/.env.produccion`: `HORMA_DOMINIO_PRUEBAS=pruebas.hormajobs.com`, y publicar (recrea Caddy).
3. En la consola de Google Cloud, añadir la URI `https://pruebas.hormajobs.com/auth/google/callback`.
4. `deploy/pruebas.sh subir`: la primera vez crea `.env.pruebas`; completa Google y las cuentas que entran, y repite.

Usa la misma imagen que la real y como mucho ~2,3 GB de memoria; cuando no se use, `parar`. No tiene ingesta,
envío, correo ni clave del modelo, así que no gasta: lo que llame al modelo falla hasta que se ponga una.

## Variables
`.env.produccion`: `GHCR_USUARIA` y `GHCR_TOKEN` (token de solo lectura, ver arriba), `HORMA_LATIDO_URL` (check `copia-horma`; el de fallo es la misma URL con `/fail`), `HORMA_LATIDO_WEB_URL` (check `horma-web`: `latido-web.sh`, cada 5 min por `horma-latido.timer`, pide `/salud` y `/salud/cola`),
`HORMA_ALMACEN` (remoto de `rclone`, p. ej. `almacen:horma-copias`) y las `RCLONE_CONFIG_ALMACEN_*` de su
almacén, `COMPOSE_PROFILES` (`ingesta,navegador` cuando toque, tras la mudanza; `envio` para el navegador del envío,
con `HORMA_CLAVE_ENVIO`: sin el contenedor en marcha, una clave puesta deja los envíos sin salir).
Solo para pruebas: `HORMA_DIR`, `HORMA_PG_CMD`, `HORMA_ARCHIVOS_CMD`, `HORMA_CURL`, `HORMA_URL_WEB`, `HORMA_SALUD_ESPERA`, `HORMA_SALUD_INTENTOS`.
