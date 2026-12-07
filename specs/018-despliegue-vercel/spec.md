---
type: spec
title: despliegue-vercel — Spec funcional
description: Requisitos en notación EARS de la spec 018 (paso 11 del PRD) — parte 1, preparar en local sin cuenta y a 0 USD, ya, en el carril B (tareas sin worker, gasto, ficheros, tamaños, seguridad, conexiones y medida); parte 2, contratar y desplegar en Vercel en la semana 2, con base gestionada de la UE, servidor de ingesta, vuelta atrás y el empujón solo si la prueba lo demuestra. Revisada el 7-dic con la revisión externa (F17, anexo). Pendiente de firma.
tags: [spec, vercel, despliegue, cola, ficheros, limites, seguridad]
status: draft
sources: [./clarifications.md, ../prd.md, ../system.md, ../011-aplicacion-autonoma/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# despliegue-vercel — Especificación

**PRD:** paso 11 · NFR-07 · RES-07 · DEP-09. Decisiones: D-250 a D-252, D-256 a D-258 y D-260 a D-263.

## Contexto
Hoy Horma corre en Docker en el PC: API, `worker` (un bucle sin fin), Postgres e ingestor. Vercel ejecuta funciones
que duran 800 s como máximo, admiten 4,5 MB por petición y no guardan ficheros ni memoria entre llamadas; puede haber
varias copias a la vez y su cron solo corre en producción. La lectura de ofertas no entra en Vercel: va al servidor de
ingesta (D-248).

Dos partes (D-252), en el carril B (D-260). **Parte 1, preparar:** en local, sin cuenta y a 0 USD; empieza ya, a la
vez que el paso 3; cada cambio con su test y sin cambiar lo que hace Horma hoy. **Parte 2, desplegar:** en la semana 2
(14 a 20-dic, D-261), solo con la cuenta de Mar; los pasos 4, 6 y 7 se prueban ya allí. El entorno de pruebas con su
base, en la puerta del paso 9. Las decisiones, los supuestos, la revisión externa y el inventario comprobado están en
[clarifications.md](./clarifications.md).

## Requisitos (EARS)

### Parte 1 · Preparar (local, sin cuenta, 0 USD)

#### T · Tareas sin `worker` (D-250)
- **RF-18.1** La API DEBERÁ tener una ruta síncrona que trabaja la cola: reclama tareas solo durante sus primeros 80 s
  (mientras le quedan al menos 700 s de sus 780) y las hace una tras otra. La llaman Vercel Cron (con `CRON_SECRET`) y
  el servidor de ingesta (con su clave de ingesta); nadie más. Sin `CRON_SECRET` configurado DEBERÁ responder 404.
- **RF-18.2** Las tareas periódicas DEBERÁN ir en dos rutas, solo con `CRON_SECRET`: `periodicas` (programador,
  cierre de caducadas y borrado de cerradas; alertas; tareas aplazadas por presupuesto; limpieza de los contadores de
  RF-18.22), cada una en su `try` y decidiendo si le toca, como hoy; y `lotes` (analizador por lotes), aparte porque
  puede durar minutos. El `worker` local DEBERÁ seguir con su bucle y llamar a las mismas funciones.
- **RF-18.3** Una ruta periódica NUNCA DEBERÁ correr dos veces a la vez. SI otra copia la tiene, la segunda DEBERÁ
  terminar sin hacer nada. El cerrojo DEBERÁ caducar solo, a los 15 minutos como mínimo (más que la vida máxima de una
  función), salvo que la función lo suelte antes.
- **RF-18.4** Al reclamar, una tarea «en curso» sin moverse desde hace más de 15 minutos DEBERÁ volver a «pendiente»;
  el intento cuenta. En local, el `worker` sigue devolviéndolas todas al arrancar, como hoy.
- **RF-18.5** Cada tarea DEBERÁ tener un plazo (700 s, ajuste), igual en local y en Vercel. Ninguna llamada al modelo
  DEBERÁ empezar si no cabe en lo que queda, ni esperar más de lo que queda. SI el plazo se agota, ENTONCES la tarea
  vuelve a «pendiente» conservando lo ya guardado (las tandas de `recomendar` y `puntuar_propias`; los pasos de
  `candidatura`) y SIN gastar un intento. SI una tarea llega a 10 trozos, ENTONCES pasa a «error» con el motivo «no
  avanza».
- **RF-18.6** CUANDO una `candidatura` se repita tras un corte o un fallo, DEBERÁ seguir desde el último paso guardado
  en su hilo, sin volver a pagar los anteriores. «Volver a preparar» (RF-3.8e) sigue empezando de cero.
- **RF-18.7** Cada llamada del analizador por lotes DEBERÁ recoger como mucho ~300 ofertas o ~600 s y dejar el resto
  para la siguiente, sin analizar dos veces ninguna (F15, 7.5).
- **RF-18.8** Como mucho DEBERÁN correr cinco tareas a la vez (ajuste), también con dos reclamaciones simultáneas, y
  nunca dos de la misma dueña: la usuaria de la tarea o, en una oferta propia, su dueña. Las tareas sin dueña (las del
  sistema) DEBERÁN poder reclamarse igual.
- **RF-18.9** El ingestor DEBERÁ poder llamar a la ruta de la cola cada minuto (segundo despertador, D-250), solo si un
  ajuste lo enciende, en su propio hilo: espera la respuesta, no lanza otra llamada mientras la anterior sigue y nunca
  para el bucle de las pasadas. Apagado de fábrica; sin contraseña de la base ni clave del modelo.
- **RF-18.10** SI hay una tarea pendiente desde hace más de 5 minutos y ninguna en curso (cola parada), ENTONCES la
  administradora DEBERÁ recibir una alerta, sin datos personales.

#### G · Gasto (`mejoras-futuras.md`, 2b; insumo de la spec 017)
- **RF-18.11** Toda llamada al proveedor del modelo DEBERÁ quedar en `llm_llamadas`, también si falla, con los tokens
  que se conozcan (RT-06).
- **RF-18.12** El gasto de cada llamada DEBERÁ guardarse al terminar esa llamada, no al final de la tarea: SI la
  función muere a mitad, lo ya pagado consta y cuenta para el coste de la tarea y para el presupuesto del día. Un fallo
  al guardar el resultado deja la tarea en «error» o «pendiente» y NO DEBERÁ parar el `worker` ni la ruta de la cola.
- **RF-18.13** El presupuesto diario de una usuaria (RF-10.9) NO DEBERÁ pasarse con varias tareas. Cada tarea, al
  empezar, DEBERÁ tomar como tope lo que quede del día, sin pasar del de su tipo. SI al empezar no queda presupuesto,
  ENTONCES no llama al modelo y termina con el texto de RF-10.9c.

#### F · Ficheros y tamaños (D-251)
- **RF-18.14** Los documentos que sube la usuaria DEBERÁN guardarse en Postgres, con RLS, detrás de una sola pieza
  (`almacén`: guardar, leer y borrar). Nada de Horma fuera de la ingesta DEBERÁ escribir ni leer ficheros en disco.
- **RF-18.15** Los ya subidos DEBERÁN pasar del disco a Postgres con un comando que se puede repetir sin duplicar y no
  borra nada. Comprobada la mudanza, se retiran la columna `ruta` y el volumen `horma_archivos` en una versión
  posterior (RF-18.30).
- **RF-18.16** Un documento DEBERÁ pesar 4 MB como máximo y cada petición DEBERÁ llevar uno solo. La web DEBERÁ
  comprobar el tamaño antes de enviar y dar el mismo texto ante cualquier 413, también el que no es de Horma (por encima
  de 4,5 MB responde Vercel). Para la usuaria, subir varios sigue igual (RF-10.18): la web los manda seguidos y el
  perfil se rehace una sola vez (RF-10.18f).
- **RF-18.17** Los repetidos (RF-10.18d) DEBERÁN detectarse por la huella del contenido, sin leer ficheros.
- **RF-18.18** Ninguna petición ni respuesta entre el ingestor y la API DEBERÁ pasar de 4,5 MB: las ofertas vistas
  y retiradas de una pasada van por trozos y las conocidas de una fuente, por páginas.
- **RF-18.19** SI un conector de Apify recibe su resultado por aviso web, ENTONCES su ruta DEBERÁ admitir el mismo
  aviso repetido sin duplicar ofertas ni pagar dos veces. (Hoy no aplica: T40 de la 014 lee en síncrono.)
- **RF-18.20** La API DEBERÁ arrancar sin Scrapy ni Playwright instalados: van en grupos opcionales que solo instala
  el ingestor.

#### S · Seguridad y conexiones (NFR-07)
- **RF-18.21** Sin `APP_ENV`, la API DEBERÁ arrancar como producción: cookie solo por HTTPS, comprobaciones de
  arranque (RF-4.6c) y HSTS. Desarrollo, solo con `APP_ENV=development`. Cualquier otro valor DEBERÁ impedir el
  arranque. En producción, también la falta de `CRON_SECRET`.
- **RF-18.22** Los cinco límites de ritmo (RF-4.6d, RF-5.3j y la clave de `POST /ofertas`) DEBERÁN contarse en
  Postgres (D-257), con los mismos umbrales y la misma ventana deslizante que hoy. La IP DEBERÁ guardarse seudonimizada
  (HMAC con una clave secreta, que no se puede deshacer), y ningún contador DEBERÁ durar más que su ventana.
- **RF-18.23** La IP de quien llama DEBERÁ leerse de la cabecera que diga un ajuste (la que pone Vercel); con el
  ajuste vacío, la de la conexión, como hoy detrás de Caddy. SI el ajuste está puesto y la cabecera falta, ENTONCES se
  usa la de la conexión y se registra un aviso.
- **RF-18.24** Cada copia de la API DEBERÁ abrir pocas conexiones a Postgres (2-3, ajuste), esperar una libre 10 s como
  mucho y renovarlas. El checkpointer DEBERÁ abrir conexión al usarse y cerrarla. Las sentencias preparadas DEBERÁN
  poder apagarse por ajuste.

#### M · Medir
- **RF-18.25** Un comando DEBERÁ dar, con lo ya registrado y sin llamar al modelo, la duración de las candidaturas y
  de las tandas de puntuar: mediana, percentil 90 y máximo. SI alguna pasa de 600 s, se avisa antes de la parte 2.

### Parte 2 · Desplegar (semana 2, D-261; cuentas y gasto, cada uno con el OK de Mar)
- **RF-18.26** La web, la API y las tareas cortas DEBERÁN correr en Vercel Pro, en la región de la base (Fráncfort o
  París); nunca en la de fábrica (Washington).
- **RF-18.27** La base DEBERÁ ser el Postgres de D-233, con seis comprobaciones hechas antes de usarla: copias
  diarias, pooler desde Vercel y contrato de encargo (D-233); los dos roles de Horma y las funciones `SECURITY
  DEFINER`, sentencias preparadas con el pooler y conexiones del plan (F16). Toda conexión a la base DEBERÁ ir cifrada
  y con el certificado del proveedor verificado (Vercel, el migrador y cualquier herramienta). Como ni Vercel ni GitHub
  tienen IP fija, la base admite cualquier origen y se apoya en el cifrado, contraseñas largas y la RLS; queda escrito
  en el registro del RGPD (spec 015).
- **RF-18.28** Desde la parte 2 DEBERÁ haber dos entornos: producción y local con Docker, como hoy. El de pruebas, con
  dominio fijo, su propia base (D-258) y solo datos inventados, se monta en la puerta del paso 9 (D-261); allí las
  rutas del sistema se llaman a mano, porque el cron solo corre en producción. Hasta entonces, lo que se comprueba antes
  de mudar los datos de Mar se hace en producción con datos inventados, que se borran al mudar. Ninguna rama DEBERÁ
  publicarse sola.
- **RF-18.29** Los secretos DEBERÁN ser de tipo «Secret» y distintos en cada entorno. La contraseña del rol
  migrador NUNCA DEBERÁ estar en Vercel.
- **RF-18.30** Cada versión DEBERÁ migrar la base antes de publicarse, con el rol migrador y conexión directa, y se
  publica exactamente el commit que migró. Una migración solo añade: lo que se quita va en una versión posterior. Antes
  de una migración que cambie datos, una copia de la base.
- **RF-18.31** La versión anterior DEBERÁ funcionar con el esquema nuevo. SI una versión publicada falla, ENTONCES se
  vuelve a la anterior con la vuelta atrás instantánea de Vercel, sin tocar la base.
- **RF-18.32** El servidor de ingesta (D-232) DEBERÁ hacer la lectura de ofertas (D-248), el despertador cada minuto
  (D-250) y, cuando exista, el navegador del envío (D-256); nunca con la contraseña de la base ni la clave del modelo.
  DEBERÁ tener acceso solo por clave SSH, sin entrar como `root`, cortafuegos con solo SSH abierto, actualizaciones de
  seguridad automáticas y el `.env` legible solo por su dueño; la clave de ingesta DEBERÁ poder cambiarse sin parar.
- **RF-18.33** Los estáticos DEBERÁN llevar en Vercel las mismas cabeceras que hoy (CSP, `no-cache`, `nosniff`).
- **RF-18.34** *(D-263)* SI la prueba en producción demuestra que una función de Vercel sigue hasta el final cuando
  quien la llamó cuelga, ENTONCES la API DEBERÁ avisar a la ruta de la cola al confirmarse una transacción que encola
  (empujón), sin esperar su respuesta. SI no lo demuestra, no se construye: quedan el cron y el despertador.
- **RF-18.35** Antes de cerrar la parte 2 DEBERÁN estar hechas una copia de producción restaurada en el Postgres local,
  las alertas saliendo desde Vercel, los errores en Sentry sin datos personales, la mudanza de los datos de Mar (tras la
  puerta del paso 5, T50) y el `worker` del PC y su tarea programada apagados.

## Criterios de aceptación
**Parte 1 (puerta: la suite en verde y Horma igual en local, con un solo lote de pruebas de Mar):**
- Mar repite su recorrido en local (subir varios CV, perfil, Recomendadas, candidatura, aprobar y descargar, una
  pasada de ingesta) y nada cambia a la vista; sus CV se ven y se descargan desde Postgres.
- Dos llamadas a la vez a una ruta periódica: una trabaja y la otra no hace nada; una periódica que tarda 6 minutos
  no se solapa con la siguiente.
- Una tarea «en curso» quieta 16 minutos vuelve a la cola; una de 5, no. Una tarea sin dueña se reclama. Dos
  reclamaciones a la vez nunca pasan de cinco en curso ni toman dos de la misma dueña.
- Una candidatura cortada a mitad sigue desde el último paso sin repetir sus llamadas al modelo. Un corte por plazo no
  gasta intento; al décimo trozo, «error» con su motivo.
- Dos tareas seguidas de la misma usuaria: la segunda ve lo que gastó la primera. Dos usuarias a la vez, cada una con
  su tope. El gasto del día nunca pasa del presupuesto más una sola llamada (como hoy).
- Un fallo del proveedor queda en `llm_llamadas`; un proceso que muere tras dos llamadas deja las dos registradas; un
  fallo al guardar no para el `worker` ni pierde el gasto.
- Con la cola parada 5 minutos sale la alerta; con una tarea en curso, no.
- Ningún test escribe en `data/archivos`. Un fichero de 4,3 MB no sale del navegador; un 413 con cuerpo HTML da el
  mismo texto que el de Horma.
- Ninguna petición entre ingestor y API pasa de 4,5 MB con una fuente de 100.000 ofertas inventadas.
- La API arranca sin Scrapy instalado.
- Con la API colgada 10 minutos, el ingestor sigue reclamando pasadas.
- Sin `APP_ENV` la API exige HTTPS y los secretos de producción; con un valor raro no arranca.
- Dos copias de la API comparten el límite de ritmo; la tabla nunca guarda una IP en claro.
- Informe de duraciones hecho.

**Parte 2 (puerta, PRD: recorrido completo de Mar en Vercel y una restauración de la copia hecha):**
- Las rutas del sistema responden 401 desde fuera sin su secreto; las cabeceras de `/static` coinciden con las de hoy.
- Ninguna rama se publica sola; una vuelta atrás funciona sin tocar la base.
- El servidor de ingesta solo admite clave SSH y su clave de ingesta se ha cambiado una vez sin parar la ingesta.
- La prueba del empujón tiene su resultado anotado y, según él, el empujón está construido o descartado.

## Fuera de alcance
Vercel Queues y Workflows (D-250); la ampliación a 1.800 s; Redis y el cortafuegos de Vercel (D-257); varias regiones;
el navegador del envío en sí (spec 011, parte 2, con la forma de D-256); borrar y descargar (spec 015); topes por
usuaria (spec 017). Descartado en la revisión externa (D-263): un segundo proyecto de Vercel para pruebas, prioridad a
las tareas con usuaria, un límite aparte para peticiones sin IP y dejar la columna `ruta` sin borrar.

## Riesgos
| Riesgo | Qué lo acota |
|---|---|
| Sin empujón, una tarea tarda hasta 60 s en empezar en Vercel | Cron y despertador cada minuto; el empujón, si la prueba demuestra que sirve (RF-18.34) |
| Una candidatura dura más que el plazo | RF-18.5 y RF-18.6: vuelve a la cola sin gastar intento y sigue donde iba; RF-18.25 lo mide antes |
| El pooler no admite sentencias preparadas | Se apagan por ajuste (RF-18.24) |
| El plan de ~12 USD de D-233 no trae pooler o cuesta más | Las seis comprobaciones, antes de usarla; si falla una, Supabase (25 USD, D-233) |
| Un fallo se ve en producción, donde de momento solo está Mar | Comprobaciones con datos inventados antes de mudar los suyos; vuelta atrás con un clic (RF-18.31) |
| Una migración rompe la versión publicada | Solo se añade; se publica el commit que migró; copia antes de cambiar datos (RF-18.30) |
| La base admite cualquier origen | Cifrado con certificado verificado, contraseñas largas y RLS; escrito en el registro del RGPD |
| El puerto 587 no sale de Vercel | Alertas por la API de SES (paso 7) |
| Arranque en frío lento | Scrapy fuera del paquete (RF-18.20); se mide en producción y, si molesta, se ajusta antes del paso 9 |
| El cron de Vercel pasa a «Schedules» (función heredada) | Se relee su documentación antes de T25 |
