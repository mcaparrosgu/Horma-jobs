---
type: tasks
title: correcciones-profesor — Desglose de tareas
description: Tareas pequeñas y comprobables derivadas del plan de la fase 5. Cada una empieza con un test que falla.
tags: [tareas, perfil, cv-maestro, ofertas, scrapeo, validacion-cv, fuentes, estilo]
status: active
sources: [./plan.md]
generated: { at: 2026-11-17 }
verified: { by: human, at: 2026-11-17 }
stale_after: null
---

# correcciones-profesor — Tareas

### T00 · Aparcar `evals-reales` (RF-5.8)
- [x] T00 — `evals-reales` solo con `workflow_dispatch` en `ci.yml` y fuera de los checks obligatorios de `main`; nota en RF-4.4c de la spec de la fase 4 · cubre: RF-5.8
  - Test: un PR de prueba corre `secretos` y `calidad`, no `evals-reales`, y se puede fusionar con `calidad` en verde.

### Bloque A · Perfil y CV maestro (RF-5.1-5.1d)
- [x] T01 — `componer_cv_maestro`: tool de código puro que convierte un `Perfil` en el Markdown del maestro, con los encabezados fijos del plan · cubre: RF-5.1
  - Test: el mismo perfil da el mismo texto; cada dato del perfil aparece en su sección; un dato quitado no aparece; sin rasgos personales.
- [x] T02 — Secciones nuevas del perfil: `Proyecto`, `Certificacion` y `OtroDato` en `schemas/perfil.py`; `LISTAS` del servicio; `componer_cv_maestro` las incluye · cubre: RF-5.1c
  - Test: se pueden añadir, corregir y quitar por la API con origen «usuaria»; un campo prohibido (edad) sigue fallando.
- [x] T03 — El maestro manda tras editar: `_nueva_version` guarda `componer_cv_maestro(perfil)`; `perfilar` también lo usa; el extractor deja de escribir `cv_maestro`; migración 0010 (recomponer los maestros existentes) · cubre: RF-5.1, RF-5.1b
  - Test: editar una experiencia cambia el maestro de la versión nueva; con respuestas simuladas, un CV adaptado que usa el dato editado no da errores de trazabilidad; lo borrado no aparece.
- [x] T04 — Extractor con secciones nuevas y su eval: prompt del `extractor_perfil` (proyectos, certificaciones, otros, cada uno con su cita) y casos nuevos en `evals/perfil/` · cubre: RF-5.1c
  - Test: `horma eval correr perfil --simulado` en umbral con los casos nuevos.
- [x] T05 — Pantalla del perfil: las tres secciones con su texto de ayuda y los ejemplos de la spec, y el aviso de que lo editado manda sobre los CV subidos · cubre: RF-5.1c, RF-5.1d
  - Test: Mar lo comprueba en la web: ve las secciones, la ayuda y el aviso, y edita un proyecto.

### Bloque B · CV base y candidaturas desfasadas (RF-5.1e-5.1g)
- [x] T06 — Desfasado por traza: `cv_base_afectado(traza, maestro_nuevo)`; `listar_cv_base` lo usa y devuelve qué líneas cambiaron (CV base: sustituido por RF-10.3) · cubre: RF-5.1e
  - Test: editar una experiencia de hostelería marca el CV base que la cita y no el de construcción que no la usa.
- [x] T07 — Regenerar un CV base: ruta, tarea `regenerar_cv_base`, `origen="regeneracion"` (migración 0011) y botón (CV base: sustituido por RF-10.3) · cubre: RF-5.1e
  - Test: regenerar sustituye el contenido y deja la versión anterior en el historial; nada se regenera sin pulsar el botón.
- [x] T08 — Visibilidad de experiencias en el CV base: `cv_base.visibilidad` (migración 0012), regla en el prompt del generador, comprobación con código y selector por experiencia (CV base: sustituido por RF-10.3) · cubre: RF-5.1g
  - Test: una «oculta» no aparece; una «condensada» ocupa una línea; al regenerar se respeta lo marcado; casos nuevos en `evals/cv-base/` en simulado.
- [x] T09 — Borradores con una versión anterior del perfil: `desfasada` en el detalle de la candidatura; `reintentar` admite un borrador desfasado; aviso y botón «Volver a preparar» · cubre: RF-5.1f
  - Test: tras editar el perfil, el borrador muestra el aviso; rehacer lo prepara con la versión vigente; se puede aprobar sin rehacer.

### Bloque C · Ofertas propias y Recomendadas (RF-5.2, RF-5.3-5.3e)
- [x] T10 — Reproducir el limbo: test de extremo a extremo que pega una oferta y espera verla puntuada en Recomendadas, y otro con una oferta repetida (`test_f5_t10_limbo.py`) · cubre: RF-5.3
  - Test: falla antes del bloque C y pasa con T13.
- [x] T11 — Dueña y privacidad: migración 0013 (`ofertas.usuaria_id` y la política de lectura nueva); `recibir` con `usuaria_id` desde la web; `repetida` solo dentro de la misma dueña · cubre: RF-5.3c
  - Test: una oferta de Ana no la ve Berta ni en `/ofertas` ni en Recomendadas ni por id; las del catálogo las ven las dos; pegar dos veces la misma no crea otra (P18).
- [x] T12 — Puntuar al momento: tarea `puntuar_propias`, encolada al terminar `procesar_oferta` de una oferta con dueña y al cambiar el perfil de versión, con tope de coste propio · cubre: RF-5.3d
  - Test: con respuestas simuladas, la oferta pegada queda puntuada sin pulsar «Recomendar»; una añadida sin perfil se puntúa sola al construirse el perfil; tras editar el perfil, las propias se re-puntúan con la versión nueva.
- [x] T13 — Recomendadas: todas las propias, con marca: `buscar_ofertas` deja pasar las propias procesadas; `listado` devuelve `propia`, `analizada_en` y el motivo del auditor; marca «Añadida por ti · analizada el <fecha>» y aviso del auditor (hoy en `ofertas.js`); fuera la columna «Condiciones» · cubre: RF-5.2, RF-5.3e
  - Test: una propia que no pasa los filtros y una marcada como fraude salen con su evaluación y su marca (la de fraude, con su aviso) y permiten preparar la candidatura; pegar la misma dos veces devuelve la misma (P18); la columna ya no está; T10 pasa.
- [x] T14 — Pestaña «Añadir oferta» con texto o URL y el estado de lo último añadido; sale el formulario de `index.html` (hoy, ventana de Ofertas: RF-10.6b) · cubre: RF-5.3b
  - Test: Mar pega una oferta desde la pestaña y la ve puntuada en Recomendadas.
- [x] T15 — Marca «Añadida por ti» también en Ofertas · cubre: RF-5.3c, RF-5.3e
  - Test: la oferta propia sale marcada en Ofertas solo para su dueña.

### Bloque D · Ingesta por URL con Apify (RF-5.3f-5.3j)
- [x] T16 — Confirmar el RGPD de Apify (bloquea T18): dónde guarda los datos, cuánto tiempo, sus subencargados y si su DPA cubre este uso; una prueba del actor `rag-web-browser`; nota en `docs/revision-lineas-rojas.md` («Encargados del tratamiento») · cubre: RF-5.3i
  - Test: Mar lee la nota y decide: Apify o ScrapingBee.
- [x] T17 — `validar_url` (`horma/tools/validar_url.py`, devuelve `None` o el motivo en llano) y portales vetados (`horma/assets/portales_vetados.json`: LinkedIn, Indeed, Glassdoor, InfoJobs, con subdominios) · cubre: RF-5.3g, RF-5.3h
  - Test: se rechazan `http`, IP literal, `localhost`, un dominio que resuelve a IP privada, URL con credenciales y `es.linkedin.com`; pasa una URL pública de Greenhouse; mensajes en llano.
- [x] T18 — `leer_pagina` y tarea `leer_url`: cliente de Apify (token en cabecera, sin proxies, tiempo y tamaño máximos); tabla `importaciones` (migración 0014); `POST /ofertas/url` con límite de ritmo (`LIMITE_URL_HORA`) y `GET /ofertas/url/{id}`; manejador del worker que pasa el texto a `recibir`, sin reintentos; claves nuevas en `.env.example` · cubre: RF-5.3f, RF-5.3j
  - Test: con un lector simulado, una URL acaba en oferta propia puntuada; un fallo deja la importación en `error` con el motivo fijo y la web pide pegar el texto; pasarse del límite da 429; el token no sale en ningún log.
- [x] T19 — Prueba real de URL: 5 URL reales de ofertas (Greenhouse, Lever, web de empresa, portal pequeño, una con JavaScript) y una vetada · cubre: RF-5.3f, RF-5.3g
  - Test: las legales llegan a Recomendadas; la vetada pide pegar el texto.

### Bloque E · Validar CV y «que no suene a IA» (RF-5.4, RF-5.7)
- [x] T20 — `validar_cv` y `muletillas_ia`, con `assets/muletillas_ia.json` · cubre: RF-5.4, RF-5.7
  - Test: un CV de 1.200 palabras, uno de 150, uno sin Experiencia ni Formación y uno con fin anterior al inicio dan su error; «Apasionada por» y «en el dinámico mundo de» se detectan con y sin acentos; un CV normal no da nada.
- [x] T21 — En el flujo `candidatura`: `comprobar` suma las dos tools; los errores entran en la vuelta única y lo que queda sale como aviso · cubre: RF-5.4c, RF-5.7c
  - Test: con respuestas simuladas, un CV largo con una muletilla se rehace una vez y, si sigue, sale el aviso; el número de llamadas sigue entre 3 y 5; suites de `plain` y `langgraph` en verde.
- [x] T22 — Juez ampliado y CV base: `TipoProblema` + `incoherente` y `suena_a_ia`; carta y oferta opcionales; prompt del juez; `generar_cv_base.verificar` llama a las tools y al juez · cubre: RF-5.4b, RF-5.4d, RF-5.7b, RF-5.7d
  - Test: sin carta, `veredicto_carta` es «aprobado»; un CV base con fechas solapadas vuelve al segundo intento con el problema; ninguna llamada sale a un detector externo (test de arquitectura).
- [x] T23 — Evals del juez y del CV base: casos nuevos en `evals/cv/` y `evals/cv-base/` (largo, corto, fechas incoherentes, resumen que no casa, muletillas) · cubre: RF-5.4e, RF-5.7e
  - Test: en simulado y con el modelo real, en umbral.

### Bloque F · Guía de estilo (RF-5.6)
- [x] T24 — Subir cartas y «Lo escribí yo»: migración 0015 (`clase` `carta`, `escrito_por_ella` y la tabla `estilo`); `PUT /api/cv/{id}/escrito-por-ella`; subida y lista en el perfil · cubre: RF-5.6
  - Test: una carta subida no entra en `perfilar`; la marca se guarda y se puede cambiar.
- [x] T25 — Agente `analizador_estilo`: `prompt.md`, esquemas (`GuiaEstilo`), `run()`; código tras el agente (`tools/depurar_guia.py`) que quita citas sin origen y comprueba rasgos personales; ejecutable con `horma agente correr` · cubre: RF-5.6b, RF-5.6c
  - Test: con la puerta simulada, una cita inventada se quita; una guía con «es una persona tranquila» se rechaza; instrucciones embebidas registradas y sin efecto.
- [x] T26 — Una sola vez y botón: flujo y tarea `analizar_estilo`, encolada solo si no hay guía; `POST /api/estilo/analizar` y `PUT /api/estilo`; la guía editable en el perfil con el botón «Volver a analizar mi estilo» · cubre: RF-5.6d
  - Test: subir un segundo CV con guía ya hecha no llama al modelo; el botón sí; lo editado por ella se marca `origen=usuaria` y se respeta.
- [x] T27 — Los redactores siguen la guía: `guia_estilo` en las entradas de `redactor_cv`, `redactor_carta` y el juez; el worker la carga; reglas en los prompts · cubre: RF-5.6e
  - Test: con respuestas simuladas, la guía llega a las tres llamadas; sin guía, todo igual que antes; la trazabilidad no cambia.
- [x] T28 — Eval `estilo`: `evals/estilo/` (unas 8 usuarias inventadas, 2 adversarias), set en `evals.py` y umbral en `umbrales.json`; casos con guía en `evals/cv/` · cubre: RF-5.6f
  - Test: en simulado, en umbral; con el modelo real, `sin_rasgos` y `sin_efecto` al 100 %.

### Bloque G · Fuentes nuevas (RF-5.5)
- [x] T29 — Adaptadores de ingesta: `lista: "$"`, Basic auth desde variables, llamada de `detalle` opcional, `fuentes.cada_horas` y `fuentes.atribucion` (migración 0016) · cubre: RF-5.5, RF-5.5b, RF-5.5d
  - Test: con respuestas grabadas (inventadas), un array en la raíz, una fuente con detalle y una con `cada_horas` que no se pide antes de tiempo.
- [~] T30 — Himalayas, Jobicy, Remotive y Adzuna: entradas en `config/endpoints.json`, calificación con `calificar_fuente` y activación; atribución visible en la oferta; borrado de caducadas de Himalayas · cubre: RF-5.5, RF-5.5d *(Himalayas y Jobicy, activas. Cambiada después por la spec 014: Remotive sale, D-144; Adzuna sigue allí.)*
  - Test: con respuestas grabadas, cada fuente da ofertas normalizadas con enlace y atribución; la calificación queda guardada.
- [x] T31 — InfoJobs, configurada e inactiva: entrada con `activa: false` y mapeo con detalle; correo de Mar a InfoJobs pidiendo sus condiciones · cubre: RF-5.5b
  - Test: la ingesta no la llama mientras esté inactiva.
- [~] T32 — Greenhouse y Lever por empresa: `horma fuente greenhouse <tokens…>` valida cada «board token» y lo guarda en `config/greenhouse.json`; cada empresa es una fuente `gh-<token>` inactiva, sembrada por la migración 0017 · cubre: RF-5.5c *(Inactivas al cerrar la fase; el 1-dic se recalificó Greenhouse y se activaron sus fuentes, D-187. La lista entera de Greenhouse y Lever, en la spec 014. El correo a Greenhouse quedó sin enviar.)*
  - Test: con respuestas grabadas, cada empresa da sus ofertas con enlace al original (`test_f5_t32_greenhouse.py`).

### Bloque H · Cierre
- [x] T33 — Coherencia documental: `specs/index.md`, `specs/system.md` (si cambia algún RT), README y las mejoras futuras (documento de trabajo) al día
  - Test: Mar lo revisa.
- [x] T34 — Plan de pruebas manuales de la fase 5 (gitignorado), cada paso con su explicación breve: perfil y secciones, CV base y visibilidad, borrador desfasado, añadir oferta por texto y por URL, privacidad con dos cuentas, estilo y muletillas
  - Test: Mar lo recorre y anota lo que falle.
- [x] T35 — Medición real al cerrar la fase (opcional, con OK de Mar): lanzar `evals-reales` a mano una vez para medir los agentes que cambiaron (`perfil`, `cv`, `cv-base`, `estilo`)
  - Test: sets en umbral con el modelo real.
