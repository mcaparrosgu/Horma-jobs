---
type: clarifications
title: aplicacion-autonoma — Aclaraciones
description: Decisiones que sostienen la parte 2 de la spec 011 (paso 7 del PRD, envío y correo en modo prueba) — las ya tomadas en F3, F9, F4 y el PRD, las que Mar cierra al especificarla (desde D-178) y los supuestos. La parte 1 no tiene aclaraciones propias.
tags: [clarify, envio, correo, formularios, rgpd, despliegue]
status: active
sources: [../prd.md, ../constitution.md, ../system.md, ../012-matcher-puestos/spec.md, ../013-calidad-cv-carta/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-12-01 }
verified: { by: human, at: 2026-12-01 }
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

## Fuera de esta parte (parte 3 o más adelante)
Modo real, primer portal y sus condiciones (DEP-07); escribir a empresas por correo (RES-05); confirmar las primeras
tandas, si lo pide la asesoría; canal con contraseñas (F9-D5); Greenhouse y API de
Recruitee (F9-D4); «Conectar Outlook» y «Conectar Gmail»; extensión de navegador; marca de «generado con IA» (F9-D7).
