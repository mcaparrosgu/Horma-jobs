---
type: spec
title: despliegue — Spec funcional
description: Requisitos en notación EARS de la spec 018 (paso 11 del PRD). Horma entera en un servidor propio, en Netcup, con el Docker Compose de producción de hoy (D-264 y D-365). Parte 1, preparar en local sin cuenta y a 0 USD, en el carril B (varios worker, gasto, publicar, copias). Parte 2, desplegar en el servidor ya entregado (15-dic), con copia fuera, aviso externo y vuelta atrás. Firmada el 7-dic; el proveedor, cambiado el 13-dic.
tags: [spec, servidor, despliegue, cola, copias, seguridad]
status: active
sources: [./clarifications.md, ../prd.md, ../system.md, ../011-aplicacion-autonoma/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue — Especificación

**PRD:** paso 11 · NFR-07 · RES-07 · DEP-09. Decisiones: D-256, D-260 a D-262, D-264, D-299, D-328 y D-365.

## Contexto
Hoy Horma corre en Docker en el PC: Caddy, API, `worker` (un bucle sin fin que hace las tareas una a una y las
periódicas), Postgres, `ingestor` e `ingestor-navegador`. El perfil de producción (`docker-compose.prod.yml`, con
HTTPS) ya se probó en la spec 004. **D-264 y D-365:** Horma entera va a un servidor propio en la UE, de Netcup, con
ese mismo Compose. No hay que adaptar el código a funciones ni a una base externa. Lo nuevo es lo que pide un servidor con usuarias:
varias tareas a la vez, publicar sin romper, copias fuera y aviso si algo se para.

Dos partes, en el carril B (D-260). **Parte 1, preparar:** en local, sin cuenta y a 0 USD; empieza ya, a la vez que
el paso 3; cada cambio con su test y sin cambiar lo que hace Horma hoy. **Parte 2, desplegar:** cuando Mar
el servidor, ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365), solo con la cuenta de Mar; los pasos 4, 6 y 7 se prueban ya allí. Las decisiones, los supuestos y el
inventario comprobado están en [clarifications.md](./clarifications.md).

## Requisitos (EARS)

### Parte 1 · Preparar (local, sin cuenta, 0 USD)

#### T · Varias tareas a la vez (NFR-07)
- **RF-18.1** Producción DEBERÁ poder correr varios `worker` a la vez (ajuste; 5 en producción por NFR-07, 1 en local
  como hoy). Cada uno hace una tarea cada vez.
- **RF-18.2** Una dueña NUNCA DEBERÁ tener dos tareas en curso a la vez, también con dos reclamaciones simultáneas. La
  dueña es la usuaria de la tarea o, en una oferta propia, su dueña. Las tareas sin dueña (las del sistema) DEBERÁN
  poder reclamarse igual. Se sigue el orden de llegada dentro de cada grupo; el orden entre grupos es el de RF-10.21.
- **RF-18.3** Mientras hace una tarea, el `worker` DEBERÁ anotar cada minuto que sigue vivo (latido). SI una tarea en
  curso lleva más de 5 minutos sin latido, ENTONCES DEBERÁ volver a «pendiente» al reclamar; el intento cuenta. Un
  `worker` que arranca ya no devuelve a la cola las tareas de los demás.
- **RF-18.4** CUANDO el `worker` reciba la orden de parar (al publicar una versión), DEBERÁ dejar de reclamar,
  terminar la tarea en curso (10 minutos como máximo) y salir.
- **RF-18.5** Las tareas periódicas (programador de la ingesta, cierre y borrado de caducadas, alertas, aplazadas por
  presupuesto y analizador por lotes) NUNCA DEBERÁN correr dos veces a la vez, aunque haya varios `worker`. SI otro
  `worker` tiene una, la salta.
- **RF-18.6** La suma de conexiones a Postgres de la API y de todos los `worker` DEBERÁ quedar por debajo del máximo
  de la base.
- **RF-18.7** `GET /salud/cola` DEBERÁ responder 503 SI hay una tarea pendiente desde hace más de 10 minutos y
  ninguna en curso con latido reciente (cola parada); si no, 200. Sin datos personales ni detalles de las tareas.

#### G · Gasto (`mejoras-futuras.md`, 2b; insumo de la spec 017)
- **RF-18.8** Toda llamada al proveedor del modelo DEBERÁ quedar en `llm_llamadas`, también si falla, con los tokens
  que se conozcan (RT-06).
- **RF-18.9** El gasto de cada llamada DEBERÁ guardarse al terminar esa llamada, no al final de la tarea. SI el
  proceso muere a mitad, ENTONCES lo ya pagado consta y cuenta para el coste de la tarea y para el presupuesto del
  día. Un fallo al guardar el resultado deja la tarea en «error» o «pendiente» y NO DEBERÁ parar el `worker`.
- **RF-18.10** El presupuesto diario de una usuaria (RF-10.9) NO DEBERÁ pasarse con varias tareas. Cada tarea, al
  empezar, DEBERÁ tomar como tope lo que quede del día, sin pasar del de su tipo. SI al empezar no queda presupuesto,
  ENTONCES no llama al modelo y termina con el texto de RF-10.9c.

#### S · Servidor, publicación y copias (ficheros del repo; se prueban en local)
- **RF-18.11** Un guion que se puede repetir DEBERÁ dejar un servidor nuevo listo y endurecido (casillas de RF-18.17).
- **RF-18.12** CUANDO un commit entre en `main`, la CI DEBERÁ construir las imágenes con su identificador (el SHA del
  commit) y el servidor DEBERÁ publicar exactamente esa versión. Antes, una copia local de la base y la migración con
  el rol migrador. SI la migración falla, ENTONCES no se publica. Antes de reiniciar DEBERÁ esperar, 30 minutos como
  mucho, a que no haya una fuente en marcha; SI no acaba, ENTONCES no reinicia y avisa con su nombre (D-418). SI `/salud` no responde a los 2 minutos de
  arrancar, ENTONCES vuelve sola a la versión anterior y avisa a la administradora. Ninguna otra rama DEBERÁ
  publicarse.
- **RF-18.13** Una migración solo añade: lo que se quita va en una versión posterior. La versión anterior DEBERÁ
  funcionar con el esquema nuevo. Volver atrás a mano es publicar el identificador anterior, sin reconstruir ni tocar
  la base.
- **RF-18.14** *(D-336: la clave maestra de los datos cifrados, `HORMA_CLAVE_DATOS`, NO DEBERÁ ir en la copia; Mar
  la guarda aparte, fuera del servidor.)* Cada día DEBERÁ hacerse una copia de la base y de los documentos subidos, cifrada para dos claves de
  Mar (cualquiera de las dos la abre) cuyo secreto no está en el servidor, y guardarse 14 días en un almacén de
  la UE, de otra empresa que la del servidor (D-365: el de OVH). Cada copia buena DEBERÁ
  dar un latido al servicio de aviso (RF-18.20). SI el disco pasa del 80 %, ENTONCES la copia avisa.
- **RF-18.15** Un comando DEBERÁ restaurar una copia en una base aparte y comprobarla: filas por tabla y huella de
  cada documento. NUNCA DEBERÁ restaurar encima de la base de producción sin el OK de Mar.

### Parte 2 · Desplegar (con el servidor ya entregado (contratado el 14-dic y entregado el 15-dic a las 11:54, D-365); cuentas y gasto, cada uno con el OK de Mar)
- **RF-18.16** Producción DEBERÁ correr en un servidor de Netcup en Núremberg, Alemania (VPS 1000 G12.5: 4 núcleos, 8 GB,
  128 GB; D-365), con el Compose de producción: Caddy, API, los `worker`, Postgres, `ingestor` e `ingestor-navegador`. Solo Caddy DEBERÁ
  abrir puertos al público (80 y 443, con HTTPS automático); Postgres, nunca.
- **RF-18.17** El servidor DEBERÁ tener: acceso solo por clave SSH y sin entrar como `root`; cortafuegos con solo 80 y 443
  abiertos al público, más el UDP de WireGuard (D-328: el 22 solo responde por la red privada); actualizaciones de seguridad automáticas; el `.env.produccion` legible solo por su dueño; y una clave de
  publicar que solo puede publicar.
- **RF-18.17b** *(D-299, D-328)* SSH y las páginas de administración DEBERÁN poder usarse solo desde una red privada
  WireGuard propia: el puerto 22 se cierra al público y Caddy no sirve fuera de ella las pantallas de administración (`/costes`, `/envios`, `/ingesta`, `/catalogo` y sus `/api`). GitHub Actions DEBERÁ
  entrar en esa red, con una clave fija limitada a publicar. La consola del proveedor (en Netcup, la de su panel SCP) DEBERÁ quedar de respaldo: SI WireGuard
  falla, ENTONCES esa consola DEBERÁ bastar para volver a abrir el 22.
- **RF-18.18** *(D-336: `HORMA_CLAVE_DATOS` la guarda además Mar aparte, fuera del servidor, como las privadas de las
  copias: sin ella, los originales de una copia restaurada no se abren. D-344: en la mudanza, producción estrena la
  suya y lo cifrado con la del PC se borra.)* Los secretos de producción DEBERÁN ser
  distintos de los de local y vivir solo en el servidor; en GitHub,
  solo los de publicar. Ninguno DEBERÁ pasar por el chat. La clave de ingesta DEBERÁ poder cambiarse sin parar la
  ingesta. La cuenta del proveedor del modelo DEBERÁ tener un límite de gasto mensual.
- **RF-18.19** *(D-365: Netcup no hace copia automática del servidor.)* La copia es una sola, la de RF-18.14. Volver de
  una avería DEBERÁ poder hacerse con ella, el guion de RF-18.11 y los secretos que guarda Mar (RF-18.18), en un servidor
  nuevo: unas horas (estimado) y hasta un día de datos perdidos. La restauración DEBERÁ probarse antes de cerrar la parte 2 y antes de la primera usuaria,
  cada vez con las dos claves de Mar.
- **RF-18.20** Cada 5 minutos, el servidor DEBERÁ pedir `/salud` y `/salud/cola` y dar un latido al servicio de aviso
  (Healthchecks.io, gratuito y con uso comercial; D-380), o su `/fail` si alguno falla. El servicio DEBERÁ esperar ese
  latido y el de la copia diaria. SI falta alguno o llega un `/fail`, ENTONCES avisa a Mar por correo. Los errores
  DEBERÁN ir a Sentry, en su región de la UE y sin datos personales.
- **RF-18.21** Desde la parte 2 DEBERÁ haber dos entornos: producción y local con Docker, como hoy. El de pruebas, con
  su propia base y solo datos inventados, se monta en la puerta del paso 9 (D-261) y entonces se elige dónde (D-264).
  Hasta entonces, lo que se comprueba antes de mudar los datos de Mar se hace en producción con datos inventados, que
  se borran al mudar.
- **RF-18.22** *(D-256)* Cuando exista, el navegador del envío (spec 011, parte 2) DEBERÁ correr en su contenedor del
  mismo servidor y pedir el trabajo a la API con su clave, sin contraseña de la base ni clave del modelo.
- **RF-18.23** Antes de cerrar la parte 2 DEBERÁN estar hechas: una copia de producción restaurada en una base aparte,
  las alertas saliendo desde el servidor, los errores en Sentry, la mudanza de los datos de Mar (tras la puerta del
  paso 5, T50), el `worker` del PC y su tarea programada apagados y la ingesta del servidor encendida.

## Criterios de aceptación
**Parte 1 (puerta: la suite en verde y Horma igual en local, con un solo lote de pruebas de Mar):**
- Mar repite su recorrido en local (subir varios CV, perfil, Recomendadas, candidatura, aprobar y descargar, una
  pasada de ingesta) y nada cambia a la vista.
- Con 5 `worker` y 8 tareas de 3 usuarias, nunca hay dos de la misma dueña en curso; una tarea sin dueña sale; dos
  reclamaciones a la vez no rompen la regla.
- Un `worker` parado con la orden de parar termina su tarea y no coge otra. Uno muerto de golpe deja su tarea, que
  vuelve a la cola a los 5 minutos sin latido. Una llamada larga con latido no vuelve a la cola.
- Con dos `worker`, cada tarea periódica corre una sola vez por turno.
- La suma de conexiones con 5 `worker` queda por debajo del máximo de Postgres.
- `/salud/cola` da 503 con una pendiente de hace 11 minutos y ninguna en curso; 200 con una en curso o la cola vacía.
- Un fallo del proveedor queda en `llm_llamadas`. Un proceso que muere tras dos llamadas deja las dos registradas. Un
  fallo al guardar no para el `worker` ni pierde el gasto.
- Dos tareas seguidas de la misma usuaria: la segunda ve lo que gastó la primera. Dos usuarias a la vez, cada una con
  su tope. El gasto del día nunca pasa del presupuesto más una sola llamada (como hoy).
- En local: publicar la versión A y después una B que no arranca devuelve sola la A; la base no se toca.
- Ida y vuelta de una copia en local: la copia cifrada no se lee sin la clave, se restaura en una base aparte con las
  mismas filas y los mismos documentos, y las de más de 14 días se borran.

**Parte 2 (puerta, PRD: recorrido completo de Mar en producción y una restauración de la copia hecha):**
- Desde fuera solo responden los puertos 80 y 443 y el UDP de WireGuard (el 22, no); SSH con contraseña o como `root` se rechaza, y por la red
  privada de WireGuard se entra solo con clave (D-328).
- Las pantallas de administración responden por la red privada y no por el dominio público; GitHub Actions publica entrando por WireGuard.
- Ninguna rama que no sea `main` se publica; una vuelta atrás funciona sin tocar la base.
- La clave de ingesta se ha cambiado una vez sin parar la ingesta.
- Con los `worker` parados 15 minutos y una tarea pendiente, a Mar le llega el aviso del servicio externo.

## Fuera de alcance
Vercel, una base gestionada y un servidor de ingesta aparte (D-264); varios servidores o regiones; varios procesos de
la API y, con ellos, los límites de ritmo en Postgres (D-257, en espera: con un solo proceso valen en memoria);
el navegador del envío en sí (spec 011, parte 2, con la forma de D-256); borrar y descargar (spec 015); topes por
usuaria (spec 017).

## Riesgos
| Riesgo | Qué lo acota |
|---|---|
| Una sola máquina: si se estropea, Horma se para hasta rehacer el servidor (unas horas, estimado) y se pierde lo hecho desde la última copia (hasta un día) | Copia diaria en otra empresa y guion de RF-18.11 para rehacer el servidor (RF-18.19); aviso externo (RF-18.20). Aceptado: sin copia automática del proveedor no hay vuelta rápida (D-365) |
| Se pierde un centro de datos entero (le pasó a OVH en Estrasburgo, 2021) | La copia de RF-18.14 vive en otra empresa y otro centro de datos |
| La copia diaria es la única: si falla sin que se note, no hay otra | Latido de cada copia buena y aviso si falta (RF-18.14 y 18.20); restauración probada con las dos claves (RF-18.19) |
| Netcup tarda en entregar el servidor («leve retraso», sin plazo) | Contabo, de suplente (D-365) |
| La base con los CV de las usuarias queda a nuestro cargo (lo que D-233 evitaba) | Postgres sin puerto abierto, servidor endurecido, copias cifradas y restauración probada (RF-18.15 y 18.19) |
| Todos los secretos están en la misma máquina | Solo Caddy abre puertos web (80 y 443); SSH y administración, solo por WireGuard (D-328); acceso solo por clave; límite de gasto en la cuenta del modelo; el navegador del envío, sin secretos (D-256) |
| WireGuard falla y nadie entra por SSH | La consola del proveedor, de respaldo, reabre el 22 (RF-18.17b) |
| Una publicación rompe producción | Migraciones que solo añaden, vuelta atrás sola si `/salud` no responde y a mano al identificador anterior (RF-18.12 y 18.13) |
| Unos segundos sin servicio al publicar | Se publica cuando Mar fusiona; los `worker` terminan su tarea antes de parar (RF-18.4) |
| Con muchas usuarias, las tareas esperan turno | 5 `worker` (NFR-07); después, un servidor mayor (VPS 2000 G12.5: 8 núcleos, 16 GB; sin reinstalar, pero sin vuelta al pequeño) o más `worker`, sin tocar código |
| El disco se llena (imágenes, base) | Las imágenes se construyen en la CI; aviso al 80 % (RF-18.14) |
| El puerto 587 no sale del servidor | Comprobado el 19-dic: no sale (ni 25 ni 465). Las alertas van por el 2587 de SES (STARTTLS); solo sale correo por SES |
| Si se pierde `HORMA_CLAVE_DATOS`, se pierden los CV originales guardados (no el texto leído) y los datos cifrados del envío (D-336) | Mar la guarda aparte, fuera del servidor y de las copias (T15) |
| Quien entre en la cuenta de Netcup llega al servidor en marcha, con la clave y los CV cifrados | Doble factor en esa cuenta (T14). Las copias, en otra empresa, no llevan la clave |
| Los datos borrados siguen en las copias | 14 días como máximo; escrito en el registro del RGPD (spec 015) |
| Mar pierde la clave que abre las copias | Dos claves en dos sitios distintos (basta una) y probadas en cada restauración. Con el servidor vivo, se crea otra y solo las copias viejas quedan sin abrir; sin servidor y sin ninguna de las dos claves, los datos se pierden: no hay otra copia (D-365) |
