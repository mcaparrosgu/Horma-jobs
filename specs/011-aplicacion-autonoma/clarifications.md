---
type: clarifications
title: aplicacion-autonoma — Aclaraciones
description: Decisiones que sostienen la parte 2 y el bloque J de la parte 3 (canal de Teamtailor sobre una copia, D-429) de la spec 011 (paso 7 del PRD, envío y correo en modo prueba) — las ya tomadas en F3, F9, F4 y el PRD, las que Mar cierra al especificarla (desde D-178) y los supuestos. La parte 1 no tiene aclaraciones propias.
tags: [clarify, envio, correo, formularios, rgpd, despliegue]
status: active
sources: [../prd.md, ../constitution.md, ../system.md, ../012-matcher-puestos/spec.md, ../013-calidad-cv-carta/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-01 }
verified: { by: human, at: 2026-12-09 }
stale_after: null
---

# aplicacion-autonoma — Aclaraciones (parte 2)

La parte 2 se especifica por adelantado (D-178), mientras se construye el paso 5, y se construye después de los
pasos 3, 4 y 6 (D-095). Todo corre en modo prueba: ninguna tarea toca a una empresa real. Insumos: el informe F3, F9
y la spec del 23-nov, archivada en `Horma-archivo\specs-25nov\011-aplicacion-autonoma-23nov\`.

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en los informes F3, F9 y F4 (documentos de trabajo, fuera del repo). Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| F3-D1 (P1) | «Envíala por mí» en cada oferta e interruptor «Enviar candidaturas por mí» en «Qué buscas», con confirmación y copia de los filtros |
| F3-D2 (P2) | Tanda diaria con aviso la víspera; 8:30, de lunes a viernes, hora de la usuaria, editable. Si no hace nada, sale |
| F3-D3 → F9-D4 (P3) | Sin portal fijo: canal intercambiable y portal de mentira; el primer portal real se elige tras medir (parte 3) |
| F3-D4 (P4) | Ante un captcha, parar siempre; nunca resolverlo, rotar IP ni disfrazar el navegador |
| F3-D5 → F7-D8 y F9-D5 (P5) | Sin cuentas ni contraseñas de portales: lo que las exige queda «Envíala tú» |
| F3-D6 (P6) | Dirección de Horma por usuaria, con copia inmediata a su correo; nada manual. Riesgos aceptados en F3, apartado 6 |
| F3-D7 → F9-D3 (P7, P8) | Permiso de trabajo escrito por ella, sí o no por país. Nacionalidad, fecha de nacimiento y tipo de permiso: se usan en ese envío y se borran; «guardar», solo si ella lo activa. El modelo nunca los ve |
| F3-D8 → F9-D2 (P9) | La casilla de privacidad de la empresa se marca solo si es un acuse («he leído»); si consiente algo más, pausa |
| F3-D9 (P10) | Compatibilidad mínima 75 y tope de 3 al día, editables (máximo 10) |
| F3-D10 | Texto de la constitución del envío, ya en `main` (PR #38) |
| F4-D8 (P11) | El envío usa solo puestos de nivel 1 o marcados por ella (spec 012, RF-12.10) |
| P12 | Reutilizar respuestas lo elige ella: «misma pregunta» y «pregunta parecida», combinables, o «nunca reutilizar» |
| P13 → D-019 | LinkedIn e Indeed, nunca. InfoJobs y Welcome to the Jungle, como cualquier portal (exigen cuenta: «Envíala tú») |
| P14 | Palabras: «Envíala por mí», «Enviar candidaturas por mí», «Horma envía por ti», «Envíala tú», «Pendientes de ti»; nunca «aplicar» ni «automatizar» |
| D-004 | El envío guarda su estado en un solo sitio; lo confirma el plan |
| D-028 | Medición del 25-nov: 0 ofertas con canal automático; se repite tras el paso 5 |
| D-058 | Los eliminatorios avisan y no frenan cuando ella aprueba o elige la oferta |
| D-140 | LinkedIn, Indeed e InfoJobs solo como fuente; nunca para enviar |

## Preguntas a Mar (1-dic)
- **Especificar ya.** → **D-178:** se adelanta la especificación de la parte 2; lo que depende de los pasos 3, 4 y 6 va
  marcado 🔒 y no se construye antes de su orden.
- **Eliminatorios en el envío por regla.** Dato traído: D-058 cubre lo que ella elige, no lo que sale solo; AIApply y
  JobCopilot no publican cómo lo tratan, y las quejas del sector son por envíos a puestos que no encajan (F3). →
  **D-179:** con «Enviar candidaturas por mí», una oferta con un eliminatorio que no consta en el perfil no sale sola:
  va a «Pendientes de ti» con «Envíala igual» o «Descártala».
- **Buzón de la dirección de Horma.** Dato traído (1-dic): Horma iba a vivir en Vercel, que no recibe
  correo ni tiene un proceso siempre encendido; el correo tiene que llegar como aviso web. Amazon SES en Irlanda, 0,10
  USD por 1.000 correos y aviso inmediato [L]; Migadu, 19 USD al año [T], sin aviso web conocido [?]; Mailgun, copias
  por usuaria solo en planes de pago [T]; Cloudflare, sin lugar de proceso publicado (F9). → **D-180: Amazon SES en Irlanda**, que
  además envía desde el dominio los correos de Horma a la usuaria.
- **Constitución y `system.md`.** → **D-181:** se aplican ya, en el PR de la spec y antes de firmarla; las palabras
  nuevas de RF-10.2, al construir la pantalla.

## Bloque I · alertas de empleo (9-dic)
RF-11.36 a 11.36i, firmados el 4-dic (D-214, D-215). Insumos: F13, 12.4, y la prueba D-194. **Plan, tareas y
supuestos del bloque, firmados por Mar el 9-dic a las 18:42**, por la coordinadora: «Firmo (Recomendado)».

**Pregunta a Mar.** ¿Las ofertas de las alertas pasan por `analizador-oferta`? Dato traído: una alerta trae título,
empresa, lugar y, a veces, salario y extracto, que el lector ya saca por código. Unas 20 ofertas por correo de Indeed
y 7 de InfoJobs (D-194); con tres alertas al día, ~30 nuevas [E]. Analizarlas cuesta ~0,0014 USD por oferta al
momento o la mitad por lotes (medido: 0,00069) [E]. Eso son unos 1,2 USD o 0,6 USD por pase, del tope de 8 USD
(D-286), y en el gratuito (0,30 USD al mes, D-287) el tope se acaba en una semana. → **D-307:** no pasan al llegar
(0 USD), y si la misma oferta está en el catálogo común se le enseña la del catálogo, con su texto y su análisis
(cruce por el id en Indeed y LinkedIn y por la huella blanda de D-247 en las demás). Descartadas: analizarlas al
llegar, por lotes o leer cada alerta con Apify. Comprobado que el cruce casa: el `id` de las muestras de Apify de
Indeed y LinkedIn es el mismo `jk` y el mismo número de `jobs/view` que traen las alertas.

**Preguntas a Mar al revisar el bloque (9-dic, ~18:35).**
- **Copia de las alertas.** Con reenvío, cada alerta le llegaba dos veces (la original y la copia de RF-11.18b). →
  **D-308:** las alertas reconocidas no se copian; todo lo demás sí, también el código de Gmail para confirmar el
  reenvío. Cambia RF-11.18b y RF-11.36.
- **Método.** Mar pidió algo «más profesional y menos rudimentario» que el reenvío a secas. Opciones: reenvío guiado;
  «Conectar mi correo» con Gmail u Outlook (entra en su buzón y Google pide una evaluación de seguridad anual de
  pago); sin alertas, solo el catálogo. → **D-309:** reenvío guiado, con pasos por portal y capturas y un aviso
  cuando llega la primera alerta de cada portal (RF-11.36j). «Conectar mi correo», aparcado hasta que haya usuarias.

**Supuestos** (una sola salida razonable; los que cambian lo que ve Mar, marcados con ◆):
- Reconocer una alerta: `From` de `indeed.com`, `infojobs.net` o `linkedin.com` (o un subdominio) con DMARC «pass»
  en SES, es decir, DKIM o SPF alineados con ese dominio. Los tres lo publican y pasan; InfoJobs firma también con
  un tercero (`sendgrid.info`), así que no basta un DKIM cualquiera.
- ◆ Cómo llegan (D-309): Indeed deja poner la dirección de Horma en la alerta; LinkedIn e InfoJobs escriben al correo
  de la cuenta, así que se reenvían con un filtro de Gmail o una regla de Outlook. Gmail confirma el destino con un
  código, que le llega por la copia.
- ◆ Una alerta reconocida de la que no sale ninguna oferta sí se copia, para que no se pierda si el portal cambia su
  correo (D-308 y RF-11.36h).
- ◆ Reenvío guiado (D-309): en Configuración, «Trae tus alertas», una pestaña por portal con sus pasos y capturas y
  su estado («Esperando tu primera alerta» o «Llega: última, el DD/MM»). El aviso «Ya llega tu alerta de <portal>»
  sale una vez, en pantalla, al abrir Horma; no por correo. Las capturas las saca Mar de sus cuentas (T54a) y se
  tapa todo dato personal antes de subirlas; si un portal cambia su pantalla, la captura se rehace.
- ◆ Dónde se ven: en Ofertas, con «De tu alerta de <portal>» y «Mostrar: De mis alertas (N)»; no en «Añadidas por
  mí» (RF-11.31). Sin enlace, el detalle dice «Sin enlace: búscala en <portal> por su título».
- ◆ Filtros: los de «Qué buscas», como las del catálogo; «Incluir las ofertas que añado» no les afecta. Su puesto no
  entra en «Qué buscas» (RF-10.6h es para las que ella añade).
- ◆ Puntuar: como «lo que Horma puntúa sola» (RF-17.11 y 17.12): con pase, dentro de su tope del día; en el
  gratuito, «Sin puntuar».
- ◆ Cruce (D-307): al llegar y cada día tras la pasada, para las de los últimos 30 días que aún no casan, porque el
  catálogo suele traerla después que la alerta. Si la del catálogo se cierra, vuelve a ver la suya. Con Indeed y
  LinkedIn el cruce exacto llega cuando el 5b los abra; antes, solo por huella con las demás fuentes.
- ◆ Vigencia: se cierran a los 30 días sin volver a llegar y se borran 30 días después si no tienen candidatura
  (D-249).
- ◆ Política de privacidad: versión nueva con un párrafo de la dirección de Horma y las alertas.
- La dirección vive en su tabla (`direcciones_horma`), creada en el bloque G: así se crea sin activar el envío y el
  carril B no espera a la migración del bloque B, del carril A.
- Tope de 200 ofertas de alertas al día por usuaria; lo que pase se descarta y avisa a la administradora.
- LinkedIn entra solo si su lector pasa la medida (T49); si no, su correo sigue RF-11.19.
- La poda de los tres agentes antiguos de oferta (`docs/mejoras-futuras.md`, 2b) sigue aparcada: no la pide este
  bloque y hay tests que simulan sus tres llamadas.

## Supuestos (opción más simple; se dicen al firmar)
- **Sin nada marcado en «Reutilizar respuestas»**, Horma se comporta como «nunca reutilizar» (se para y pregunta). Con
  solo «pregunta parecida», también reutiliza la idéntica.
- **Dirección de Horma:** su nombre y un sufijo corto al azar (`lucia.ramos.k7f2@<dominio>`), para que parezca de una
  persona y no se pueda adivinar. No cambia nunca.
- **Correo de la usuaria** para copias y avisos: el de «Tu nombre y contacto» de Perfil (spec 013, RF-13.24), que se
  confirma al activar.
- **Todo lo que llega a su dirección se le copia**; Horma solo guarda y clasifica lo que casa con una candidatura suya.
- **Una respuesta de empresa cambia sola el estado**, con «Deshacer» (PRD RF-005).
- **Un envío en modo prueba no cambia el estado de la candidatura:** lleva la marca «Prueba». Una respuesta a un envío
  de prueba cambia el resultado de ese envío, no la candidatura.
- **La línea roja del correo no cambia:** la dirección de Horma es el correo que ella da a leer al activarla.
- **Puestos de envío:** los de nivel 1 (spec 012, RF-12.10) entran activos; los demás, solo si ella los marca para el
  envío (en la ventana de activación o en Configuración). Los que llegan marcados en «Qué buscas» sin experiencia
  (RF-12.7) no cuentan como marcados por ella.
- **Permiso de trabajo** («puedo trabajar» y «necesito patrocinio», sí o no por país): en Configuración, en la sección
  del envío. Nunca se deduce ni entra en la nota.
- **Una sola regla por usuaria:** hay un solo «Qué buscas», así que hay una sola copia de filtros.
- **Confirmar las primeras tandas** (F9, apartado 4: la AEPD pide confirmación previa en lo de mayor impacto): no se
  construye ahora. Lo decide la asesoría (DEP-04) antes de la parte 3; si hace falta, es un ajuste pequeño de la tanda.
- **Tanda con el PC apagado:** sale una sola vez al encenderse ese día (como el programador de la 014, RF-14.8); el
  script de la tarea programada (014, T14) despierta también el PC a la hora de la tanda.
- **Correo saliente en modo prueba:** solo a las direcciones de una lista de pruebas (RT-20). SES empieza en su modo de
  pruebas, que solo envía a direcciones verificadas; pedir el modo normal es de la parte 3.
- **Preparada para producción** (`system.md`, Despliegue): tareas programadas idempotentes, en el programador del
  worker y sin repetirse aunque haya varios; documentos y capturas en Postgres, no en disco; correo por aviso web;
  navegador en su propio contenedor, que pide el trabajo a la API. **D-256 (6-dic, spec 018):** cambia RF-11.35d («al
  que llama el worker»). **D-264 (7-dic):** Horma va a un servidor de OVH y no a Vercel; ese contenedor va en el
  mismo servidor, y el aviso web de SES sigue valiendo.
- **Tabla de respuestas:** la crea la spec 016 (paso 6), compartida con el envío. Esta parte necesita, como mínimo,
  usuaria, pregunta, pregunta normalizada, respuesta, origen y fecha de confirmación; si la 016 lo cambia, se regenera
  esta parte.
- **Consentimientos y Configuración:** los crea la spec 015 (paso 4). Esta parte añade dos tipos (`envio` y
  `guardar_datos_envio`) y una sección de Configuración; sus tablas nuevas llevan su `usuaria_id`, y el borrado y la descarga de la 015 recorren todas las tablas con dueña (F17).

## Bloque B (9-dic)
- **D-310:** aceptar el consentimiento desde «Envíala por mí» envía solo esa oferta; el automático se enciende con su interruptor.
- **En modo prueba** entra por la regla cualquier canal automático sin cuenta que no esté en pausa; en modo real, solo los portales admitidos (RF-11.16b, que hoy no admite ninguno).
- **«Empresa excluida»:** un término excluido de «Qué buscas» que aparece en el nombre de la empresa.
- **Las ofertas que ella añade** no salen por la regla (RF-10.6g las enseña sin filtros): solo con «Envíala por mí».
- **Permiso de trabajo:** consentimiento propio (`permiso_trabajo`); vaciarlo lo borra y lo retira.
- **Dirección de Horma:** se guarda la parte local; el dominio sale de `HORMA_DOMINIO_CORREO` (`hormajobs.com`).
- **Respuestas guardadas:** se ven, editan y borran en Perfil; Configuración enlaza allí.
- **`envios` y `datos_envio`** nacen en la migración 0058 con lo mínimo; los bloques C y D las completan.

## Cuándo (D-422, 28-dic)
Las alertas (bloque I, T50 a T56, con T54a), seguir las respuestas (T37, T38 y T39b) y la traza por candidatura
(D-298; PRD, paso 9) se construyen antes del 6-ene. Supuestos (D-262):
- **T39 se parte:** la limpieza a los 30 días se queda (T39); la confirmación y el aviso de 24 h van juntos a T39b: sin
  leer la confirmación, el aviso saltaría siempre.
- **Sin encender la lectura de respuestas** (`HORMA_LEER_RESPUESTAS`), un correo que casa se guarda sin etiqueta (T36) y
  no cambia nada: ningún modelo lee correos.
- **La política de privacidad** es una sola versión nueva (D-311, D-321): la sube el PR de las alertas, con todos los
  textos juntos.
- **Las ofertas de alertas** no entran en el envío solo (RF-11.36f) ni en el correo de ofertas nuevas (spec 015): ya las
  conoce por su portal (30-dic).
- **T54 (30-dic; D-262):**
  - «Tu dirección de Horma» y «Trae tus alertas» van en su página, «Alertas de empleo», enlazada en una línea de
    «Tu Horma», en Cuenta (como «Envío automático»).
  - La dirección se crea con el correo de contacto puesto: sin él no habría adónde copiar el código de Gmail.
  - «Ya llega tu alerta de <portal>» sale una vez por correo y una vez al abrir la página, con la primera alerta que
    trae ofertas. La fecha de la última queda en `avisos_vistos`, sin tabla nueva.
  - En Outlook la regla es «Redirigir a»: «Reenviar a» cambia el remitente y la alerta no se reconocería.
  - Las capturas de T54a se añaden a la guía cuando lleguen, cada una con su texto alternativo.

## Fuera de esta parte (parte 3 o más adelante)
Modo real (el primer portal y sus condiciones, en el bloque J); escribir a empresas por correo (RES-05); confirmar las primeras
tandas, si lo pide la asesoría; canal con contraseñas (F9-D5); Greenhouse y API de
Recruitee (F9-D4); «Conectar Outlook» y «Conectar Gmail» (aparcados para cuando haya usuarias, D-309); extensión de navegador; marca de «generado con IA» (F9-D7).

## Bloque C (9-dic): supuestos (D-262)

- **Nombre y apellidos por separado:** con dos palabras se parten; con más no se sabe dónde acaba el nombre y se
  pregunta.
- **Dato del art. 9 obligatorio y sin «Prefiero no contestar»:** Horma no lo contesta; queda en «Pendientes de ti».
- **Casilla dudosa:** es un consentimiento y para el envío. Solo se marca sola el acuse de privacidad obligatorio.
- **Respuestas del agente:** valen si traen una cita literal de su CV o de una respuesta guardada; lo comprueba el
  código. Sin cita, es «sin respuesta».
- **«Pendientes de ti»:** las pausas se guardan en la fila de `envios` (migración 0059). Además de «Envíala igual» y
  «Descártala», está «La envío yo». Quien produce las pausas (el flujo del envío) llega en el bloque D.
- **Datos de RF-11.9:** en «Descargar mis datos» van descifrados, porque son suyos. Sin `HORMA_CLAVE_DATOS` no se
  guardan.
- **Adaptador del portal (RF-11.6):** llega con el portal de mentira, en el bloque D; aquí está el `Formulario` común.

## Bloque D (9-dic): supuestos (D-262)
Los que cambian lo que ve Mar, con ◆.

- ◆ **Hasta el bloque H no hay tanda:** lo que pasa la puerta sale en un minuto, no a las 8:30.
- ◆ **Todo envío de prueba va al portal de mentira,** sea cual sea la oferta; la variante se elige con
  `HORMA_PORTAL_PRUEBA` en el `.env`.
- ◆ **El registro vive en Candidaturas,** en «Envíos», con lo enviado, lo que está por salir y lo que envía ella. El
  bloque H lo reparte en «Para mañana» y «Enviadas».
- ◆ **Oferta cerrada, portal en pausa o captcha:** «Envíala tú» (RF-11.14b y 11.23). **Tope del día o envío apagado:**
  espera en la tanda, no va a «Pendientes de ti».
- ◆ **Si ella cambia el CV o la carta después de prepararse el envío,** se vuelve a preparar antes de salir.
- **«Envíala por mí» es su aprobación** en modo prueba; la candidatura no cambia de estado (RF-11.16).
- **Captura:** en el bloque D, la página de «gracias» con los nombres de los campos, sin valores; la imagen llega con
  el navegador (bloque F).
- **Fallo antes de pulsar:** un reintento y, si no, «Pendientes de ti», con «La envío yo» o «Descártala».
- **Los datos de RF-11.9** no se copian en la fila del envío: se descifran al enviar y se borran después.

## Bloque H (10-dic): supuestos (D-262)
Los que cambian lo que ve Mar, con ◆.

- ◆ **Horario de la víspera:** desde las 15:00 se prepara lo que entra por la regla y desde las 18:00 se avisa. Si el
  equipo está apagado toda la víspera, no hay aviso ese día.
- ◆ **Lo de la regla no sale sin aviso:** si no se avisó, espera a la víspera siguiente. Lo que ella pide con «Envíala
  por mí» sale en la tanda aunque no haya aviso.
- ◆ **La regla solo prepara ofertas con el texto completo:** las de extracto las prepara ella (leer la original cuesta).
- ◆ **El aviso por correo** va a su correo de Perfil, en modo prueba solo si está en `HORMA_CORREOS_PRUEBA` y hay SMTP;
  «Parar» se pulsa en Horma, no desde el correo. Con el bloque G sale por SES.
- ◆ **Proponer pausar:** con 5 o más de la regla, si ha parado más de una de cada cinco de las últimas 20.
- **El porqué al parar** es una lista cerrada: la empresa, la oferta, los textos u otro.
- **Una tanda por usuaria y día:** lo que queda listo después espera a la siguiente; con el apagado general no se da
  por lanzada.
- **Fallo de un portal:** no responde, o se corta al enviar (queda «sin confirmar»). Dos seguidos lo pausan.
- **Forma que se vigila:** nombre, correo y CV con su tipo; una pregunta nueva no es un cambio de forma.
- **El buzón callado** (RF-11.23b) se avisa en el bloque G, que es quien lo construye.

## Bloque F (10-dic): supuestos (D-262)
Los que cambian lo que ve Mar, con ◆.

- ◆ **El navegador se enciende con su clave:** con `HORMA_CLAVE_ENVIO`, el portal de mentira se rellena en Chromium
  (contenedor `navegador-envio`, perfil `envio`); sin ella, se lee sin red ni navegador, como hasta ahora.
- ◆ **La clave** se crea en /ingesta, con el alcance nuevo «envío (navegador)».
- ◆ **Si el navegador no contesta** (90 s por paso, con un reintento), no se envía y va a «Pendientes de ti».
- **Imagen:** la del `ingestor-navegador` (014, T37), sin cambios; servicio aparte, sin base ni clave del modelo.
- **Permiso para pulsar:** lo da el `worker` cuando ya ha pasado el envío a `enviando`; si ella lo para antes, no se
  pulsa. `confirmar` no es un paso aparte: la captura (PNG) vuelve con el de enviar.

## Bloque G (12-dic): supuestos (D-262)
Los que cambian lo que ve Mar, con ◆. Los siete, dados por buenos por Mar el 13-dic (~11:56): «si», a «¿Das por buenos
los 8 supuestos del 12-dic, o cambio alguno?» (el octavo, en la 015: frases partidas, T37).

- ◆ **Casar un correo:** la empresa tiene que salir en el remitente, el asunto o el dominio (o en el texto, si además
  nombra el puesto). Con dos envíos posibles y sin puesto, no se guarda: la copia le llega igual.
- ◆ **La copia** sale como «Nombre (vía Horma)» desde su dirección de Horma, con «Responder a» quien escribió y los
  adjuntos tal cual. No se copia lo que SES marque con virus.
- ◆ **Tope de copias:** 30 por dirección y hora (`LIMITE_COPIAS_HORA`); se cuenta en la base, no en `web/limites.py`,
  porque lo tratan la API y el `worker`.
- ◆ **Con la baja pedida** (015), se le sigue copiando, pero no se guarda nada.
- ◆ **En el historial** de la candidatura, el correo sale como «Ha llegado un correo de la empresa», sin cambiar el
  estado.
- ◆ **Buzón callado:** con SES, 7 días sin ningún correo (`BUZON_CALLADO_DIAS`); como mucho un aviso al día.
- ◆ **La dirección** usa su nombre sin recortar plurales: antes, «Ramos» quedaba «ramo». Las ya creadas no cambian.
- **La dirección** pasa de `envio_usuaria` a `direcciones_horma` (migración 0065).
- **SES:** dependencia nueva `boto3`. La ruta `/api/correo/entrante` solo existe con `HORMA_BUZON=ses` y
  `HORMA_SNS_TEMA`, y solo acepta avisos de ese tema, firmados por Amazon.
- **Rebotes y quejas** (compromiso al pedir el acceso de producción de SES): la lista de supresión de SES corta el
  envío; Horma solo avisa a la administradora.
- **Sin verificar, con un correo real** (T47): que SES ponga el destinatario en la cabecera `Received` del objeto de
  S3 (el aviso web ya lo trae) y que las copias lleguen a Gmail y Outlook.

## Bloque J · canal de Teamtailor sobre una copia (parte 3; 28-dic)
Ya decidido: se construye antes del 6-ene (D-422), en el carril A (D-424), sin tocar el portal real (F17). El resto de la
parte 3 (envío real) no se especifica aquí: espera a DEP-03, DEP-04 y el paso 9.

### Decisión de Mar (por la coordinadora)
**D-429:** el primer portal es Teamtailor, probado solo contra una copia de su formulario. Para hacerla se abre **una vez**
un formulario público, sin rellenarlo ni enviarlo, y se guarda solo su estructura (campos, tipos y orden), con textos,
marca y empresa inventados.

**D-430:** bloque J firmado, con los supuestos de abajo. Si pasa de 2 días, lo primero que sale son los dominios propios.

### Condiciones leídas el 28-dic (DEP-07; no es dictamen legal)
| | Teamtailor | Personio |
|---|---|---|
| Condiciones | [Del 2-may-2026](https://www.teamtailor.com/en/terms-and-conditions/): obligan a la empresa cliente y a sus empleados («The Customer and its representatives, such as employees (“Users”)»), no a candidatos ni visitantes. No hablan de robots ni de envío automático. El final del anexo de datos, solo resumido | [Generales](https://www.personio.com/terms/): sin leer; responden 429 a la lectura automática y no se rodeó |
| Prohíben | A esos «Users»: «copy, reproduce, alter, modify…» el servicio y «work around, bypass or circumvent any of the technical limitations of the Service» | Sin leer |
| Señales | [`robots.txt`](https://career.teamtailor.com/robots.txt) abierto a las ofertas, `ai-input=yes`; [nota del 28-may-2026](https://www.teamtailor.com/en/productnews/agent-ready-career-sites/): los agentes pueden «guide candidates straight to your application form», no enviarlo | Su [política de API](https://developer.personio.de/page/api-security-policy-and-api-use-policy) es para socios |
| Ofertas de España (prueba de ingesta, 28 y 29-nov) | 2.311, de 50 empresas | 66, de 19 empresas |

**Que callen no es un permiso.** Lo resuelve el abogado (DEP-04; dosier de F25, pregunta 12), y cada empresa puede tener
además sus propias condiciones. D-237 (leer sus ofertas «sin copiar») no cambia.

### Comprobado en el código (28-dic, `0786850b`)
| Qué | Dónde | Qué implica |
|---|---|---|
| El envío va siempre al portal de mentira, escrito a mano | `services/aplicar.py` (3 sitios), `services/portales.py`, `canales/navegador.py` | Hay que elegir canal por oferta |
| Con `HORMA_ENVIO_MODO=real`, el guardia de la API deja pasar cualquier dirección; hoy lo frenan el contenedor y que el destino está escrito a mano | `canales/guardia.py`, `navegador_envio/__init__.py` | Hace falta un cierre que no dependa de la configuración (RF-11.42) |
| El lector común no entiende botones de opción (`radio`) ni etiquetas que envuelven su campo | `tools/leer_formulario.py` | Se amplía si la copia los trae |
| `envios.portal` y `portales_envio` ya existen, y el paso es un `jsonb` | Migraciones 0058 a 0062 | **Sin migración** (la 0078 queda libre) |
| De las 2.311 ofertas, solo 729 tienen dirección de teamtailor.com; las demás, el dominio de la empresa | `resolver_destino`; prueba de noviembre | Se reconocen por su fuente (RF-11.41b) |
| Las pruebas con Chromium se saltan en la CI: no instala Playwright | `ci.yml`; `test_s11_envio_f_pasos.py` | Un paso nuevo en la CI, sin Docker en el PC de Mar |

### Supuestos de Opus del bloque J (D-262)
Los que cambian lo que ve Mar, con ◆.

- ◆ **En modo prueba, una oferta de Teamtailor va contra la copia** y las demás siguen contra el portal de mentira. El
  registro lo dice: «Canal: Teamtailor (copia de prueba)».
- ◆ **Dominios propios de empresa, dentro:** la oferta que la ingesta leyó de la fuente Teamtailor es de Teamtailor, sea
  cual sea su dirección. Cuesta ~2 h. Con el envío automático encendido entran más ofertas en la regla, con el mismo
  tope diario. Una oferta pegada a mano con dominio propio no se reconoce. Si el bloque se alarga, es lo primero que sale.
- ◆ **Lo que se abre** es una vacante de la propia Teamtailor (`career.teamtailor.com`), no de una empresa cliente. Antes se
  leen su `robots.txt` y su lista pública de vacantes, para elegirla; el formulario, una sola vez.
- **La página de «gracias» no se puede copiar:** solo sale al enviar. La de la copia es inventada, y la real se verá en el
  ensayo con Mar. Hasta entonces, lo que no se reconozca queda «sin confirmar» y no se repite (RF-11.14).
- **Los campos fijos se reconocen por su nombre interno,** no por el texto que se ve: así valen en cualquier idioma.
- **Sin agente nuevo:** las preguntas propias de la empresa siguen yendo a `rellenador-formulario`.

### Sin comprobar (se sabe al hacer la copia)
Si hay captcha, si el formulario tiene varios pasos o pide cuenta o código por correo, cómo sube los archivos y si su
`robots.txt` deja abrir la página del formulario.

## Bloque G2 · supuestos al construir (28-dic; D-262)
- **Apagado de fábrica** (`HORMA_LEER_RESPUESTAS`): encenderlo pide la política nueva y probarlo con un envío real.
- **Un correo con órdenes** queda como «otro»: ni estado, ni nota, ni «sin confirmar» cerrado.
- **Sin margen de gasto**, el correo queda sin etiqueta; su copia ya le ha llegado. Tope por correo: 0,02 USD.
- **Al modelo** van el asunto y el cuerpo, con un máximo de 20.000 caracteres; nunca enlaces abiertos ni adjuntos.
- **«Deshacer»** no pisa lo que se cambió a mano después.
- **El aviso es la etiqueta** de la fila del envío (D-441: sin correo aparte).
- **29-dic (D-443):** «piden información» sale de «Te toca» con «Ya he contestado» (la etiqueta se queda), al pasar la
  candidatura a entrevista o cerrada, al llegar otra respuesta o con «Deshacer».
- **Texto para la política (D-440 y D-367; entra en la versión única de D-311, que sube otro PR):** «El modelo de IA
  lee el correo de una empresa a la que has enviado solo para decir si es una confirmación, una entrevista, un rechazo
  o te piden información. Se le envía sin tu nombre completo ni tu contacto; lee el resto del mensaje, que puede llevar
  el nombre de quien lo firma.»

## Bloque J · supuestos al construir (29-dic; D-262)
- **Nombre, apellidos, correo y privacidad** cuentan como obligatorios aunque la página no lo marque: sin ellos no hay
  candidatura. Con más de dos palabras en el nombre no se parte: se pregunta. Salen solo del contacto, así que la
  pregunta **vuelve en cada envío** (también a quien tiene dos apellidos).
- **La privacidad** se marca solo si su texto es un acuse (RF-11.8); si consiente algo más, decide el usuario. Las casillas
  de futuras vacantes y SMS quedan sin marcar.
- **Una pregunta de varias casillas** se contesta con una sola opción.
