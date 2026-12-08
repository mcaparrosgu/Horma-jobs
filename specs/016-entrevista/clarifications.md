---
type: clarifications
title: entrevista por texto — Aclaraciones
description: Decisiones que sostienen la spec 016 (paso 6 del PRD, entrevista por texto) — RF-10.12 y 10.12b, F2-D7, F7-D10, F9-D6, F17 (apartado 5), D-262, lo que sigue valiendo de la parte 9b archivada y las decisiones de Mar del 7-dic (D-266, sin preguntas desde la oferta; D-267, catálogo investigado por Fable, de comportamiento y sin evaluación psicológica) —, las del informe F18 (D-270 a D-272, D-275 y D-276: incómodas con un ajuste y dos como mucho, aviso al empezar y un dilema como mucho), el inventario comprobado en el código y los supuestos de Opus. Firmada el 7-dic.
tags: [clarify, entrevista, dictado, respuestas, estilo]
status: active
sources: [../prd.md, ../constitution.md, ../system.md, ../010-simplificacion/spec.md, ../011-aplicacion-autonoma/spec.md, ../013-calidad-cv-carta/spec.md, ../015-privacidad-cuenta/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# entrevista por texto — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md`, en los informes F2, F7 y F9 (`docs/investigacion/`, documentos de trabajo fuera del
repo) y en specs firmadas. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| PRD, paso 6 (US-008, RF-014) | Texto, dictado y un agente (`entrevistador`). Tras el CV completo: resuelve huecos, guarda respuestas con origen y capta el estilo. Una sola tabla de respuestas, compartida con el paso 7 |
| RF-10.12 y 10.12b (spec 010, P8 y P9) | Solo texto: sin audio en Horma (RF-9.8 y 9.8b) ni `valorador_entrevista` (RF-9.9 a 9.9d). Entrevista de 20-30 minutos en su bloque «Tu entrevista» de Perfil |
| F2-D7 | Se preguntan alcance y resultado; pedir siempre una cifra invita a inventar |
| D-266, D-267, D-270 a D-272, D-275 y D-276 | Las de Mar del 7-dic, abajo |
| F7-D10 | Preguntas escritas desde la oferta y el CV; nunca copiloto en vivo. Respuestas dictadas con un botón que usa el dictado del navegador |
| F9-D6 | Dictado: en el dispositivo primero; si el navegador no puede, en la nube con aviso previo la primera vez; siempre se puede escribir. Textos del aviso: F9, apartado 11 |
| PRD 7.2.7 | No es copiloto en vivo, ni entrevista por voz, ni valora las respuestas |
| F17, apartado 5 | Reutiliza los huecos de la 9a y el catálogo archivado. Dictado del navegador; donde no exista, el micrófono del teclado del móvil. Sin servicio de transcripción ni proveedor nuevo. Borrar y descargar, por el registro de la 015, sin tarea propia |
| D-221 | Todo vale con usuarias reales y cobrando |
| D-261 y D-264 | Se prueba en el servidor de OVH, con la cuenta de Mar |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado; un sobre de gasto por paso |
| Spec 015 | Filtro de datos delicados antes del modelo para los textos que ella escribe (RF-15.5); consentimientos con versión y «Retirar» (RF-15.18), y el dictado en la nube como uno de ellos (su «Fuera de alcance»); registro de tablas con dueña (RF-15.15, RT-22); política con versión (RF-15.21, 15.22) |
| Spec 011, parte 2 | La tabla de respuestas lleva como mínimo usuaria, pregunta, pregunta normalizada, respuesta, origen y fecha de confirmación; el envío añade el origen `formulario` (RF-11.5, 11.7, 11.8b) |

**De la parte 9b archivada** (`Horma-archivo\specs-25nov\009-spec-con-9b.md`; respuestas P4, P8, P14, P15 y P18 de
Mar, 21-nov) sigue valiendo, y se cita como RF-9.x en la spec: catálogo de 100-150 preguntas que Mar aprueba
(RF-9.6 a 9.6c), 10-12 preguntas en tres partes (RF-9.7), huecos neutros con «Prefiero no contarlo» (RF-9.7c), no
repetir (RF-9.7f), seguimiento solo de lo nuevo (RF-9.7e), sin tandas a petición (RF-9.7g), tope de 5.000
caracteres y su guía (RF-9.8, 9.8h), respuestas aparte del perfil (RF-9.8c), «Contar algo más» (RF-9.8d), quitar lo
delicado (RF-9.8e) y las respuestas como fuente de CV, carta y estilo (RF-9.10 a 9.10e).

## Inventario comprobado en el código
Sobre `main` del 7-dic (`008cba0`). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| **El catálogo no existe en el código.** F18 (Fable, entregado el 7-dic) propone 130 preguntas en su apartado 5; Mar las recortó a 100 el 8-dic (D-282) | `docs/investigacion/f18-preguntas-entrevista.md` (fuera del repo) | Sonnet la pasa a fichero con el recorte de D-282 (T02) |
| Huecos por código, ≥ 6 meses, clave `hueco:AAAA-MM:AAAA-MM` | `tools/detectar_huecos.py` | Las preguntas de huecos las escribe el código desde aquí |
| Avisos con `clave` y `huella`; «Sin cifras» con clave `sin_cifras:{puesto}\|{empresa}` | `tools/avisos_perfil.py` | El agente sabe qué experiencias no tienen alcance ni resultado |
| «Dar por visto» guardado por usuaria | Tabla `avisos_vistos`; `web/services/perfil.py` (`dar_por_visto`) | Responder la pregunta de un hueco lo da por visto, sin código nuevo |
| Lo que ella añade para una oferta va como sección al final del CV maestro; redactores, juez y trazabilidad lo tratan como fuente | `flows/candidatura.py:90` (`maestro_con_informacion`, RF-10.15b) | Las respuestas entran igual: sin tocar `verificar_trazabilidad` ni los prompts de los redactores |
| `DocumentoEstilo.tipo` admite `cv` y `carta`, con `escrito_por_ella` | `agents/analizador_estilo/schemas.py` | Se añade `entrevista` |
| «Volver a preparar» solo con error o con un borrador de un perfil anterior | `web/services/candidaturas.py:246` (`reintentar`) | Se amplía: también con respuestas nuevas o cambiadas desde que se preparó |
| `/api/perfil/respuestas` responde las preguntas pendientes del perfil (RF-2.3) | `web/routers/perfil.py:53` | Es otra cosa y no cambia (RF-9.8g). Las rutas nuevas van bajo `/api/entrevista` |
| La candidatura tiene un estado `entrevista` (la de la empresa) | `specs/system.md`, contrato `Candidatura` | En pantalla, «Tu entrevista» (la de Horma) y «Entrevista» (el estado) no se mezclan |
| No hay tablas `entrevistas` ni `respuestas`; última migración en `main`, 0046 | `web/migrations/versions/` | Migración `s16_entrevista`; su número lo da la coordinadora al fusionar |
| Modelo pequeño: Haiku 5.5 (0,10 / 0,50 USD por millón); mayor: Sonnet 5.5 (2 / 10) | `config.py:14-20` | Coste por entrevista: ~0,001 USD con el pequeño; ~0,03 con el mayor |
| Ficheros de datos del producto | `horma/assets/` | El catálogo va en `assets/catalogo_entrevista.json` |
| Ajustes por usuaria: tabla `ajustes_perfil` (`usuaria_id`, `longitud_cv`), con RLS | Migración 0021; `web/repositories/perfiles.py:314` | El ajuste de D-270 es una columna más: sin tabla nueva |
| El `analizador_estilo` no describe el carácter ni la personalidad, y `depurar_guia.py` rechaza entera la guía que habla de «personalidad» | `agents/analizador_estilo/prompt.md:23`; `tools/depurar_guia.py:17` | De la entrevista salen «la voz y las expresiones» (RF-16.27), no la personalidad (F18, apartado 9) |

## Decisiones de Mar del 7-dic (por la coordinadora, 18:30 y 18:33)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-266 | Preguntas desde la oferta (F7-D10): el PRD las incluía sin decir cómo | **C · nada de la oferta ahora** («C: nada de la oferta ahora», Mar). Lo que la oferta pide y no consta sigue por «Corregir explicación» (RF-10.15); las preguntas salen solo del CV | A · «Cuéntalo» junto a cada requisito que no consta, con una pregunta escrita por código (0 USD; recomendación de Opus); B · además, 3-5 preguntas de recruiter por oferta escritas por el agente (~0,001-0,03 USD por oferta; ~1 día más) |
| D-267 | Quién escribe el catálogo y con qué enfoque. Al firmar (18:30): «la 1 pero que sea Opus quien investigue las preguntas más útiles, sútiles y más usadas para recruiters en 2026 que indiquen la personalidad y psicología del candidato. De hecho, creo que podríamos mandar a fable a investigar» | **Lo investiga Fable** («Fable (Recomendado)», 18:33), en el encargo F18: informe con las preguntas y su porqué y propuesta de 100-150; Sonnet la pasa a fichero y Mar la aprueba. **Enfoque: «Comportamiento, sin psicología (Recomendado)»**: preguntas de comportamiento y situacionales que dejan ver cómo trabaja, qué la motiva y sus valores, sin test ni evaluación psicológica; el informe marca los límites del RGPD (art. 9) y del Reglamento de IA | Opus; Sonnet con el criterio de RF-9.6d (supuesto inicial de Opus); preguntas que midan la personalidad o la psicología |

## Decisiones de Mar del 7-dic sobre el informe F18 (por la coordinadora, 19:27 y 20:15)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-270 | F18-D1. Preguntas incómodas (un error, un conflicto, una crítica, algo que salió mal) | **«C: las elige ella»**: ajuste «Incluir preguntas difíciles» en Configuración, apagado de fábrica (RF-16.7 y 16.7b) | A · dentro, una como mucho y con «Prefiero no contarlo» (recomendación de Fable); B · dentro, sin freno; D · fuera |
| D-271 | F18-D2. Aviso de datos delicados en la entrevista escrita | **«A: solo al empezar»**: «Cuenta solo lo profesional. No hace falta que hables de salud, familia, creencias ni de nada personal: Horma no lo guarda.» (RF-16.5; texto cambiado por D-276) | B · además, bajo cada pregunta de hueco (recomendación de Fable); C · nada, basta el filtro |
| D-272 | F18-D3. Dilemas de trabajo («Te das cuenta de un error que nadie ha visto. ¿Qué haces?») | **«A: dentro, acotados (Recomendado)»**: solo de trabajo y como mucho uno por entrevista (RF-16.7) | B · fuera |
| D-275 | Con «Incluir preguntas difíciles» encendido, cuántas incómodas por entrevista y si llevan «Prefiero no contarlo» (20:15) | **«Dos, con «Prefiero no contarlo»»**: hasta dos, con la misma salida que los huecos (RF-16.7, 16.8 y 16.29) | Una y con «Prefiero no contarlo» (recomendación de Opus); sin tope |
| D-276 | El aviso de D-271 decía «Horma no lo guarda» también de «nada personal», y el filtro (RF-15.5) solo quita lo delicado (20:15) | **«Texto exacto (Recomendado)»**: «Cuenta solo lo profesional. No hace falta que hables de salud, familia, creencias ni de nada personal: Horma no guarda los datos delicados.» (RF-16.5) | Dejar el texto de D-271 |

## Supuestos de Opus (sin pregunta; corrígelos al firmar)
Consecuencias técnicas con una sola salida razonable (D-262). Todas valen con usuarias y cobrando (D-221).
- **La entrevista se prepara cuando ella pulsa «Empezar»,** no sola al subir el CV: no gasta en quien no la hace.
  El seguimiento, igual: se ofrece y se prepara al pulsarlo.
- **Las preguntas de huecos las escribe el código,** desde una pregunta neutra del catálogo con las fechas del hueco:
  así nunca piden el motivo. Como mucho tres por entrevista, los más recientes; los demás siguen en «Por resolver».
- **El agente elige las demás y puede adaptarlas;** el código comprueba cada una (número del catálogo, sin repetir,
  sin palabras del art. 9, sin cifras ni nombres que no estén en el CV o en la pregunta original) y, si falla, usa
  el texto literal del catálogo. Así el agente nunca mete un dato que ella no ha dado.
- **Sin ejemplos de logros en las preguntas** (RF-9.7h archivado): los da «Ideas para medirlo» de la 013
  (RF-13.4b), que se abre desde la pregunta de una experiencia sin cifras. Un solo sitio para las ideas.
- **Sin avisos de recruiter del agente** (RF-9.7d archivado): ya los da el lector «persona» de la 013 en cada
  candidatura.
- **Sin la skill temporal `asesor-recruiter`** (RF-9.6d archivado): el catálogo sale del informe F18 (D-267) y Mar
  marca en su tabla qué quitar o cambiar.
- **Una tabla `respuestas` para todo** (entrevista, «Contar algo más» y, en el paso 7, formulario) y otra,
  `entrevistas`, con las preguntas preparadas de cada tanda. Guardar es confirmar: la fecha de confirmación es la de
  guardar (la pide la 011).
- **Saltar no guarda nada:** la pregunta sigue pendiente. «Prefiero no contarlo» se guarda sin texto, para no
  volver a preguntarla; nunca se usa.
- **Lo delicado no se guarda:** el filtro de la 015 (RF-15.5) quita esas líneas antes de guardar y se las enseña en
  ese momento para que reescriba sin el dato. A diferencia del CV, aquí no hay archivo original que conservar.
- **Las respuestas entran en la candidatura como una sección más de las fuentes**, como la información de
  RF-10.15b. Los prompts de los redactores no cambian: los casos del eval `cv` sin respuestas reciben la misma
  entrada que hoy y no hace falta repetir el eval entero.
- **La compatibilidad no usa las respuestas:** el `matcher` (012) no cambia en este paso.
- **«Volver a preparar»** se habilita en un borrador si hay respuestas nuevas o cambiadas desde que se preparó.
  Las candidaturas hechas no se tocan al borrar una respuesta (como con un CV, RF-10.14).
- **Estilo:** las respuestas van al `analizador_estilo` como un documento «entrevista» escrito por ella. Se reanaliza
  al terminar la entrevista inicial si la guía no está editada; si lo está, se le ofrece (RF-9.10e).
- **Dictado:** reconocimiento de voz del navegador, en `es-ES`. Si puede en el dispositivo, se usa y se dice; si
  necesita bajar el paquete de idioma, se le ofrece una vez con su tamaño. Si solo puede en la nube, el aviso de F9 se
  registra como consentimiento `dictado_nube` (mecanismo de la 015), que se retira desde Configuración. Sin
  reconocimiento, no sale el botón y la ayuda remite al micrófono del teclado.
- **El fabricante del navegador no es encargado de Horma** (lo elige ella y Horma nunca recibe el audio): sale en la
  política y en la página de proveedores como «tu navegador, solo si dicta en la nube», no en el contrato. Va al
  paquete de la asesoría (F9, apartado 7).
- **Modelo del `entrevistador`:** el pequeño; si no llega al umbral del set `entrevista`, el mayor (~0,03 USD por
  entrevista). Lo decide el eval (T10).
- **«Tu entrevista» va en Perfil, tras «Por resolver»** (RF-10.12b), no en una pantalla nueva.
- **Del informe F18 (7-dic):**
  - El ajuste de D-270 va en Configuración de la 015, en un apartado «Tu entrevista»: sin pantalla nueva. Se guarda
    en `ajustes_perfil`. Apagarlo quita también las incómodas ya preparadas y sin responder: si dice que no las
    quiere, no se le enseñan.
  - La línea de D-271 y D-276 sale junto a «Empezar mi entrevista», una vez, antes de escribir nada.
  - Los topes (un dilema; dos incómodas con el ajuste encendido y ninguna con él apagado) los asegura el código, no
    solo el prompt; el set `entrevista` mide que el agente ya los cumple.
  - El prompt del `entrevistador` sigue el apartado 4 de F18: reparto por partes, una situacional (dos con «primer
    empleo») y las de personas a cargo, clientes o cuenta propia solo si el CV lo muestra. Sin código propio.
  - Las respuestas situacionales llegan a los redactores con una marca, por la etiqueta de su número en el catálogo
    (RF-16.25): sin columna nueva ni cambio de prompts. Si los dos casos nuevos del eval `cv` fallan, se para (T08).
  - Las preguntas de hueco llevan `{desde}` y `{hasta}` en el catálogo y las rellena el código; con dos o tres
    huecos, cada uno usa una distinta.

**Para la 015 (DEP-03):** la evaluación de impacto suma la entrevista como tratamiento (texto libre escrito o
dictado; filtro de datos delicados antes de guardar; sin puntuar), en el borrador de F9, apartado 10 (F18, apartado
9, nota 5).

## Sin comprobar
- Los nombres exactos de la API de reconocimiento en el dispositivo de Chrome 139+ y si el paquete `es-ES` existe
  (F9 lo marca sin confirmar). Si no existe, en Chrome se dicta en la nube, con aviso.
- La calidad del dictado en español en Safari y en el teclado del móvil.
- Si el modelo pequeño elige y adapta bien las preguntas (T10).
- El coste real por entrevista y lo que alargan las respuestas cada candidatura (se miden en T10 y T16).
