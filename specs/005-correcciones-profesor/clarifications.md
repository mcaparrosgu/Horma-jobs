---
type: clarifications
title: correcciones-profesor — Aclaraciones
description: Preguntas abiertas de la fase 5 (correcciones del profesor del 17-nov) resueltas con la persona antes de escribir la spec.
tags: [clarify, perfil, cv-maestro, ofertas, ingesta, condiciones, validacion-cv]
status: active
sources: [../system.md, ../constitution.md, ../002-perfil-recomendacion/spec.md, ../004-langgraph-salida/spec.md]
generated: { at: 2026-11-17 }
verified: { by: human, at: 2026-11-17 }
stale_after: null
---

# correcciones-profesor — Aclaraciones

## Punto de partida
Seis áreas, en este orden: perfil como fuente de verdad, «Condiciones» en Recomendadas, ofertas privadas
e ingesta por URL, validar los CV generados y nuevas fuentes; después, estilo de redacción y «que no suene a IA».

## Preguntas y respuestas

### Perfil
- P1: ¿Cómo manda lo editado en la web? → R: **se regenera el `cv_maestro` con código a partir del perfil** en cada edición; lo borrado desaparece y la trazabilidad sigue funcionando.
- P2: ¿Y lo que el maestro tiene fuera del perfil? → R: **se amplía el perfil** con proyectos, certificaciones y otros, que rellena el extractor y la usuaria puede editar.
- P3: ¿Qué CV se modifica al editar? → R: los CV subidos, nunca; el maestro se regenera. *(Lo de los CV base desfasados y «Regenerar», sustituido por RF-10.3 de la spec 010.)*
- P4: ¿Y las candidaturas en borrador preparadas con la versión anterior? → R: **aviso «preparada con una versión anterior de tu perfil» y botón para rehacerla**; se puede aprobar igualmente.
- P14: ¿Cuántos CV maestros hay? → R: **uno por usuaria**, con todo lo suyo. *(Lo del CV base por sector y la visibilidad de cada experiencia, sustituido por RF-10.3 de la spec 010.)*

### Estilo de redacción de la usuaria
- P12: ¿Cómo escribe Horma como la usuaria? → R: **un agente nuevo, `analizador_estilo`**, saca una guía de estilo breve y editable (registro, persona, longitud de frase, viñetas, expresiones que usa y que evita, cada rasgo con su cita, RT-08, y sin rasgos personales, RT-09) de sus documentos, sobre todo de los marcados «Lo escribí yo»; se pueden subir cartas suyas solo como muestra; los redactores la siguen sin añadir hechos; se analiza una sola vez y después solo si ella lo pide.
- P13: ¿Cómo se evita que los CV y las cartas «suenen a IA»? → R: **lo hace el mismo `juez_candidatura`** (tipo `suena_a_ia`, también frente a la guía de estilo) más una lista de muletillas buscada con código; sin agente nuevo ni detectores externos (no son fiables); se corrige en la vuelta única.

### Recomendadas: «Condiciones»
- P5: ¿Cómo se explica la columna «Condiciones»? → R: **se quita de la pantalla**; integrar las condiciones en la nota queda fuera (mejoras futuras, documento de trabajo). *(La spec 012 las muestra como una línea junto a la nota: RF-12.25.)*

### Ofertas propias (pegadas o por URL)
- P6: ¿Dónde se ve una oferta que añade la usuaria? → R: **es privada**, se **analiza y puntúa al momento** y sale en Recomendadas con la marca «Añadida por ti · analizada el <fecha>» y en Ofertas; si dos usuarias añaden la misma, cada una tiene su copia; el formulario va en su propia pestaña. *(Si se ven aunque no pasen los filtros: RF-10.6g; la pestaña: RF-10.6b.)*
- P17: ¿Cuáles de las propias pasan a Recomendadas? → R: **todas**, con la evaluación hecha, también las que el auditor marque como fantasma o fraude; sin perfil, se puntúan en cuanto lo haya. *(Matizada por P18 y P19.)*
- P18: Pegar la misma oferta otra vez la duplicaba → R: **no se duplica**: misma usuaria y misma huella (y la previa no falló) devuelve la existente, sin reprocesar ni repuntuar.
- P19: ¿Avisar de «fantasma» en una oferta que pegó ella? → R: **no**; el aviso de fraude se mantiene. Matiza P17 y RF-5.3e.

### CI
- P16: ¿Aparcar `evals-reales`? → R: **sí, hasta lanzar al público**: solo a mano y con el OK de Mar; los evals en simulado siguen en cada push y bloqueando. Deja en pausa parte de RF-4.4c.
- P7: ¿Con qué se lee la URL? → R: **Apify, actor *RAG Web Browser*** (0 $ a nuestro volumen; el cliente es intercambiable con ScrapingBee). Portales vetados: LinkedIn, Indeed, Glassdoor e InfoJobs; sin proxies residenciales ni «Unblocker»; si la página no se puede leer, se pide pegar el texto. Apify figura como encargado del tratamiento en `docs/revision-lineas-rojas.md`.
- P15: ¿Un agente con Playwright por usuaria para los portales vetados? → R: **no**: lo ejecutaría el servidor de Horma contra las condiciones de esos portales; para los vetados, pegar el texto. El botón del navegador «Enviar a Horma» queda fuera (mejoras futuras, documento de trabajo).

### Validar los CV generados
- P8: ¿Cómo se validan longitud y coherencia? → R: **longitud, secciones y fechas con código; coherencia ampliando `juez_candidatura`**; sin agente nuevo. *(En los CV base, sustituido por RF-10.3.)*
- P10: ¿Qué longitud es válida? → R: **1-2 páginas**, medidas por código en palabras (unas 250-1.000); si se pasa, el redactor recorta en la vuelta única.

### Nuevas fuentes
- P9: ¿Qué fuentes se añaden? → R: se propone una lista (cobertura en España, condiciones de uso, coste, esfuerzo) y Mar elige (P11).
- P11: ¿Cuáles entran? → R: **todas las propuestas**: Adzuna, Himalayas, Jobicy y Remotive (solo configuración); InfoJobs, configurada pero sin activar hasta tener sus condiciones por escrito; Greenhouse y Lever, empresa a empresa. Fuera: Jooble, Careerjet, EURES, SEPE, Tecnoempleo, Manfred y Welcome to the Jungle. Condiciones: enlazar a la oferta original y citar la fuente; no exponer el catálogo ni publicarlo como `JobPosting`; borrar las caducadas (Himalayas); respetar los límites de peticiones (Remotive: unas 4 al día).
