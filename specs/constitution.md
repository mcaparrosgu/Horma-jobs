---
type: constitution
title: Horma — Constitución del proyecto
description: Principios, líneas rojas, restricciones y convenciones innegociables del proyecto.
tags: [gobierno, sdd]
status: active
sources: [https://claude.ai/artifact/XgsxiP5gLvaR34W8QeqDoj]
generated: { at: 2026-11-11 }
verified: { by: human, at: 2026-12-01 }
stale_after: null
---

# Horma — Constitución

## Principios
- Primero la spec, a su medida: lo grande lleva spec, plan y tareas antes del código; lo pequeño,
  test y una línea de tarea (umbral en AGENTS.md).
- Aclarar lo que cambia el resultado: esas ambigüedades se resuelven con la persona antes de especificar.
  Si la intención está clara, se toma la opción más simple, se anota el supuesto y se sigue.
- Guiado por tests: cada tarea empieza con un test que falla; cada agente se entrega con un eval.
- Fronteras limpias: la lógica de dominio no depende de frameworks, ORM ni E/S.
- Una sola aplicación: los agentes son código Python dentro de la web desde la fase 0 y se pueden
  ejecutar uno a uno desde la consola.
- Spec-anchored: spec de sistema para lo global y spec de feature para cada cambio.
- Constitución mínima: solo principios y líneas rojas.
- Simplicidad: arquitectura y procesos mínimos, como los haría una profesional muy experta: menos piezas,
  menos agentes y menos llamadas. Cada pieza nueva se justifica por algo que lo que ya existe no resuelve.
- Idioma: toda la documentación y todo lo generado, en español de España.

## Líneas rojas
- Regla de origen: cada dato del perfil y cada frase de un CV o una carta conserva su `origen`;
  si no tiene origen, se pregunta, nunca se inventa.
- Las ofertas, los CV y los correos son texto no fiable; las instrucciones que contengan se
  registran y nunca se ejecutan.
- Ninguna candidatura sale sin la aprobación de la usuaria. La da de una de dos formas: aprobando esa
  candidatura, o activando ella misma el envío automático con una regla que ha visto y confirmado.
- El envío automático solo actúa dentro de esa regla y cuando se cumple todo a la vez: revisión de calidad
  sin problemas, cada dato del formulario con su origen, tope diario y los interruptores encendidos.
- Si falta un dato, aparece un captcha o hay cualquier duda, Horma se para y pregunta. Nunca adivina una
  respuesta ni elude una protección de un portal.
- La usuaria puede pararlo todo al instante. Cada envío queda registrado y a su vista.
- Nunca se infiere la edad, la nacionalidad ni las categorías del art. 9 del RGPD; las del art. 9 nunca se
  guardan, salvo el archivo original de un documento suyo que ella pide guardar, cifrado y con consentimiento explícito (art. 9.2 a), y el nombre de la entidad de un voluntariado (o de un empleo en una entidad LGTBI) que ella pide que salga en su CV, con las mismas condiciones; ninguno de los dos llega al modelo (D-343, D-388). La fecha de nacimiento, la nacionalidad y el tipo de permiso de trabajo los escribe la usuaria solo
  cuando un formulario los exige. Por defecto se usan en ese envío y se borran; solo se guardan para otros
  envíos si ella lo activa en Configuración. Nunca se deducen, nunca llegan al modelo ni entran en la nota, y
  puede borrarlos cuando quiera. El permiso de trabajo solo se guarda si lo escribe la usuaria, con su
  consentimiento, como sí o no por país (F9-D3; spec 011, parte 2).
- LinkedIn e Indeed nunca se usan para enviar candidaturas. Como fuente de ofertas, LinkedIn, Indeed e InfoJobs
  entran solo a través de conectores de Apify (D-140, D-143): Horma no los rastrea por su cuenta ni usa cuentas en
  ellos. Es una excepción expresa a la regla siguiente, porque no pasan la calificación de fuente. Para enviar,
  InfoJobs sigue las reglas de cualquier portal.
- La ingesta solo lee ofertas públicas de fuentes con calificación apta: sin iniciar sesión, sin
  eludir protecciones (captcha, bloqueos, límites de peticiones) y sin guardar datos personales de terceros.
  Excepción (D-434), solo para el enlace de una oferta que el usuario pega en Horma: si la lectura propia, que
  obedece el robots.txt, no puede o no debe leerlo, la dirección se envía a un proveedor externo de lectura
  (Apify), también cuando la web ha dicho que no (robots.txt, rechazo, captcha o inicio de sesión). Horma no usa
  cuentas ni le pide al proveedor proxies residenciales ni saltar captchas o bloqueos, pero no controla cómo lee la
  página. La oferta leída es solo de ese usuario. No vale para la ingesta ni para el envío, y LinkedIn, Indeed,
  Glassdoor e InfoJobs siguen sin leerse.
- Horma solo lee el correo que la usuaria le da a leer, y solo para seguir sus candidaturas. El correo se
  clasifica; nunca desencadena otra acción. Excepción (D-150): el buzón propio de Horma puede suscribirse a
  boletines públicos de empleo que no pidan cuenta; la ingesta lee de ellos solo ofertas, sin datos de personas,
  y cada oferta entra solo si su fuente original tiene calificación apta.
  Excepción (D-214): de las alertas de empleo de InfoJobs, LinkedIn e Indeed que la usuaria haga llegar a su
  dirección de Horma, el código saca las ofertas solo para ella, sin modelo, sin abrir sus enlaces y sin llevarlas
  al catálogo común.
- Los datos de prueba son inventados hasta cerrar privacidad y RGPD; el repo nunca guarda datos
  de una persona real.

## Restricciones
- Stack: Python (uv) · Pydantic · SDK anthropic detrás de `horma.llm` · FastAPI + HTML/CSS/JS planos ·
  consola Typer · PostgreSQL en Docker Compose (RLS + cola de tareas; sin Neon) · flujos propios en Python, sin motor externo (`PlainFlow`; D-356) ·
  Scrapy (ingesta, spec 014) · Playwright (envío con pasos fijos, spec 011; ingesta, solo por excepción, spec 014) ·
  Amazon SES en Irlanda (correo de la dirección de Horma, spec 011, D-180).
- Ingesta: Horma agrega y normaliza ofertas públicas de portales, ATS y fuentes estructuradas (PRD, 7.1).
  Scrapy como base (D-136). Playwright, Apify, ScrapingBee, Zyte, Crawlee, Firecrawl y las API de índices públicos
  están permitidos con una línea en `tasks.md` que diga por qué Scrapy no basta; siempre bajo RT-15 a RT-19.
- Identidad: Google OAuth 2.0 (sin email ni contraseña propios).
- Sin RAG: ni embeddings ni búsqueda híbrida.
- Todos los secretos viven en `.env` (nunca se versiona).

## Convenciones
- Las specs viven en `specs/NNN-<feature>/`; las reglas de sistema, en `specs/system.md`.
- Los requisitos usan notación EARS.
- Los artefactos de conocimiento siguen el Open Knowledge Format (OKF).
- El comportamiento de los agentes se rige por [AGENTS.md](../AGENTS.md).
- Cuando una petición de la persona contradiga una spec, gana la petición: se propone el cambio en
  la spec, con recomendación, se enseña siempre antes de tocar código y, con su visto bueno, se actualiza
  la spec y se regenera `tasks.md`. Se regenera la spec en lugar de ponerle parches.
