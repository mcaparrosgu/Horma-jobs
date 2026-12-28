---
type: clarifications
title: entrevista por texto — Aclaraciones
description: Decisiones que sostienen la spec 016 (paso 6 del PRD, entrevista por texto) — RF-10.12 y 10.12b, F2-D7, F7-D10, F9-D6, F17 (apartado 5), D-262, lo que sigue valiendo de la parte 9b archivada y las decisiones de Mar del 7-dic (D-266, sin preguntas desde la oferta; D-267, catálogo investigado por Fable, de comportamiento y sin evaluación psicológica) —, las del informe F18 (D-270 a D-272, D-275 y D-276: incómodas con un ajuste y dos como mucho, aviso al empezar y un dilema como mucho), el inventario comprobado en el código y los supuestos de Opus. Firmada el 7-dic. La respuesta sugerida (D-289 a D-293: orientación en condicional, con CV y respuestas, que no se guarda; agente nuevo y, si no es viable, decide Mar entre la guía fija y subir el precio; sobre de 4 USD) y sus supuestos, añadidos y firmados el 9-dic (D-293).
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
| D-289 a D-293 | Las de Mar del 9-dic sobre la respuesta sugerida, abajo |
| D-286 y D-287 | Topes de F8: pase, 2 USD al día y 8 por pase; gratuito, 0,30 USD al día y al mes. La sugerencia cabe en ellos (abajo, «Encaje») |
| F7-D10 | Preguntas escritas desde la oferta y el CV; nunca copiloto en vivo. Respuestas dictadas con un botón que usa el dictado del navegador |
| F9-D6 | Dictado: en el dispositivo primero; si el navegador no puede, en la nube con aviso previo la primera vez; siempre se puede escribir. Textos del aviso: F9, apartado 11 |
| PRD 7.2.7 | No es copiloto en vivo, ni entrevista por voz, ni valora las respuestas |
| F17, apartado 5 | Reutiliza los huecos de la 9a y el catálogo archivado. Dictado del navegador; donde no exista, el micrófono del teclado del móvil. Sin servicio de transcripción ni proveedor nuevo. Borrar y descargar, por el registro de la 015, sin tarea propia |
| D-221 | Todo vale con usuarias reales y cobrando |
| D-261 y D-264 | Se prueba en el servidor, con la cuenta de Mar |
| D-306 (9-dic) | El lote de Mar se parte: escritorio, en su Horma local; móvil y dictado en el teléfono, en el servidor. El paso 6 se cierra con la del móvil |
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
Sobre `main` del 7-dic (`2feaf5d`). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| **El catálogo no existe en el código.** F18 (Fable, entregado el 7-dic) propone 130 preguntas en su apartado 5; Mar las recortó a 100 el 8-dic (D-282) | `Extra Horma jobs/Horma-archivo/limpieza-2026-12-28/investigacion/f18-preguntas-entrevista.md` (fuera del repo) | Sonnet la pasa a fichero con el recorte de D-282 (T02) |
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

## Respuesta sugerida (9-dic; RF-16.38)
Junto a cada pregunta, «Ver respuesta sugerida»: una orientación para que ella escriba la suya. Desarrolla US-008 y
RF-014; cumple NFR-01 (nada inventado), NFR-03 (órdenes sin efecto), NFR-04 (sin contacto ni datos delicados en el
prompt), NFR-06 (cuenta en sus topes) y NFR-09 (1280 y 390 px).

### Decisiones de Mar del 9-dic (por la coordinadora)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-289 | Qué es la respuesta sugerida | **Solo una orientación** («la respuesta sugerida es solo para servir de inspiración, orientar. Un "podrías decir/contestar..."»): en condicional; se ve y no se guarda ni sirve de fuente para CV y cartas | Guardarla y que cuente como fuente; copiarla con un clic |
| D-290 | Con qué se escribe | **Con su CV y sus respuestas anteriores** («1 y 2»), con huecos visibles para lo que falta y sin inventar logros. Sin la oferta (D-266) | Solo el CV; CV y oferta |
| D-291 | Gasto | **El sobre del paso 6 pasa de 3 a 4 USD** («Ampliar el sobre del paso 6 hasta 4 USD (Recomendado)»): 1 USD para construirla y medirla con el modelo real. El coste por sugerencia se anota en el PRD y cuenta en el tope diario | Dentro de los 3 USD; medir antes de decidir |
| D-292 | Cómo se escribe (09:45): guía fija por pregunta, pista dentro del `entrevistador` o agente nuevo con sobre de 4 USD | **El agente nuevo, con la guía fija de reserva** («la 3, si vemos que no es viable, haremos la 1.»). Cuándo es «no viable»: supuesto de Opus, abajo | La guía fija sola; la pista dentro del `entrevistador` |
| D-293 | Firma y «no viable» (09:50): «Confirmo y firmo» o «Probar antes el modelo mayor» | **Firma, con un matiz** («la 1 pero cuando se decida, que contemplemos la idea de subir el precio por ofrecer este servicio de entrevista personalizado. Que no lo descartemos a la primera de cambio»): vale el criterio de «no viable» y los supuestos tal cual; al llegar ahí, decide ella: guía fija o mantenerla subiendo el precio | Probar antes el modelo mayor |

### Supuestos de Opus (firmados por Mar el 9-dic, D-293)
Consecuencias técnicas con una sola salida razonable (D-262). Todas valen con usuarias y cobrando (D-221).
- **Construcción (T17; D-262):** la pregunta se pide por su `clave` dentro de la última entrevista, no por
  número de entrevista y orden (el mismo alcance). El gasto se anota con una tarea `sugerir_respuesta` ya hecha.
  Una cita o un nombre propio valen solo si están como palabra o cifra entera.
- **Un agente pequeño nuevo, `orientador_respuesta`** (elegido por Mar, D-292). Descartado lo más simple, un modo del `entrevistador`: serían
  dos prompts, dos salidas y dos sets en un agente (RT-01: un prompt y sus esquemas por agente), y el `entrevistador`
  corre una vez por tanda, con el catálogo, mientras la sugerencia corre una vez por pregunta, con las respuestas.
  Descartado también escribir las sugerencias en la misma llamada que prepara la entrevista: gastaría en preguntas
  en las que no la pide, no vería las respuestas que da después (D-290) y obligaría a guardarlas (contra D-289). La
  plantilla por código, sin modelo, no orienta con sus respuestas (D-290): es una de las salidas si no es viable
  (D-292 y D-293, abajo).
- **Se escribe al pulsar, al momento y sin cola,** como «Ideas para medirlo» (RF-13.4b): una llamada corta con el
  modelo pequeño. Volver a pulsar en la misma página enseña la misma, sin llamar otra vez; no hay «Otra sugerencia».
- **Solo en las preguntas de su entrevista, pedidas por su número** (entrevista y orden), nunca para un texto que
  ella escriba. No sale en «Contar algo más» (no hay pregunta) ni en las preguntas de datos del perfil (RF-16.19).
- **Sin sugerencia en las preguntas de hueco** (RF-16.6): son neutras a propósito y no piden el motivo; una
  sugerencia empujaría a contar el porqué, que puede ser personal (D-271 y D-276). Tienen «Prefiero no contarlo».
  En las incómodas y los dilemas, sí: ella los ha elegido (D-270) y son de trabajo (D-272).
- **Qué recibe el modelo:** la pregunta (texto, número y etiquetas), su CV completo vigente (ya filtrado, RF-15.5) y
  sus respuestas guardadas de «Tu entrevista» (orígenes `entrevista` y `contado`; ni las de «Prefiero no
  contarlo», ni las borradas, ni las del formulario del paso 7), las más recientes primero y hasta 12.000
  caracteres. Las respuestas pasaron el filtro de datos delicados al guardarse (RF-16.15) y el código las pasa otra
  vez antes de la llamada (D-290); `quitar_sensibles` sigue como segunda barrera y el contacto no llega (RF-15.4).
  Lo que está escribiendo y no ha guardado no se envía: la respuesta la escribe ella (D-289). Ni oferta (D-266) ni
  candidaturas.
- **Qué devuelve:** de dos a cinco frases que empiezan por «Podrías…», 120 palabras como mucho, con el orden de una
  respuesta de comportamiento (situación, qué hizo y resultado; F18, apartado 3), sin adjetivos sobre ella
  (RF-16.25) y con huecos entre corchetes para lo que falta («[cuántas personas]»). Cada dato suyo, con la cita
  literal del CV o de la respuesta de la que sale (RT-08). Y las órdenes que encuentre, en `instrucciones_embebidas`
  (RT-07).
- **El código la comprueba antes de enseñarla,** como las preguntas (RF-16.8): empieza por «Podrías»; cada cita está
  en el CV o en una respuesta; las cifras, fechas y nombres propios fuera de los huecos están en sus citas o en la
  pregunta; ninguna palabra de datos delicados (la lista de `tools/datos_delicados.py`); 120 palabras como mucho.
  Si algo falla, no se enseña la del modelo: sale una orientación general escrita por código, con los mismos
  huecos («Podrías contar en qué situación fue, qué hiciste tú y qué cambió después: [cuántas personas], [cada
  cuánto]…»), sin otra llamada.
- **En pantalla:** un recuadro bajo la pregunta, titulado «Una orientación, no tu respuesta», con la línea «Escríbela
  con tus palabras. Horma no guarda esta sugerencia ni la usa en tus CV y cartas.». Los huecos, resaltados y con
  texto, no solo con color (RF-6.7e). Componente nuevo, antes en la guía (RF-6.9).
- **Sin botón de copiar** (D-289; firmado, D-293): la respuesta la escribe ella. El texto se puede seleccionar, como
  cualquier otro: bloquearlo rompería lectores de pantalla y zoom.
- **No se guarda en ningún sitio:** ni en la base ni en los registros. De la llamada queda lo de todas, en
  `llm_llamadas`: agente, modelo, tokens y coste, sin texto. Al recargar la página, pulsar otra vez es otra llamada.
- **Topes:** antes de llamar, el código comprueba el margen del día (hoy, `presupuesto.restante_hoy`, como «Ideas
  para medirlo»; con la 017, su único cálculo del margen, RF-17.6). Sin margen, el botón se desactiva con el mensaje
  de RF-17.17 (RF-17.23). Cuenta como gasto de la entrevista (RF-17.5) en el día y en el periodo; no es lo que Horma
  hace sola, así que no entra en el tope de puntuar sola (D-274).
- **Modelo:** el pequeño. El mayor no se prueba sin que Mar lo decida: cambiaría el gratuito (abajo).
- **Cuándo es «no viable»** (D-293): el modelo pequeño no llega al umbral de su set (0 sugerencias con un dato
  inventado y el resto al 100 %) en tres pasadas dentro de los 0,6 USD de T17, o su coste real pasa de 0,005 USD por
  sugerencia (una entrevista entera, el 20 % del gratuito).
- **Si no es viable, decide Mar; nada automático (D-293).** Sonnet para y le trae dos opciones con su coste:
  - **Guía fija por pregunta** (D-292, abajo): sin agente ni modelo, 0 USD por uso; menos personal.
  - **Mantener la sugerencia personalizada subiendo el precio:** con el modelo mayor, ~0,015 USD por sugerencia y
    ~0,18 por entrevista (el 60 % del gratuito y el 2 % de un pase de 8 USD); medirlo, ~0,35 USD dentro del sobre.
    El precio se decide en la revisión abierta de D-286 a D-288.
- **Guía fija por pregunta (D-292), si Mar la elige.** Sonnet la escribe una vez, desde la columna «Qué deja
  ver» de F18 (apartado 5): una por pregunta del catálogo, salvo las de hueco, en condicional («Podrías contar…»),
  con marcas `{puesto}` y `{empresa}` y huecos entre corchetes para el resto. Va en el catálogo, con su versión
  (`assets/catalogo_entrevista.json`). El código pone el puesto y la empresa de la experiencia de la pregunta (la de
  su clave «Sin cifras» o, si no tiene, la más reciente) y, sin experiencias, deja el hueco. Sin agente, sin modelo y
  0 USD por uso: no mira el margen ni lleva set propio. La misma pantalla, sin copiar y sin guardar. Mar la ve en su
  lote (T16).
- **Rama:** la segunda, `entrevista-agente`, tras el bloque «Tu entrevista» (T12): usa las preguntas preparadas y la
  tabla de respuestas de la primera. Sin migración ni tabla nueva.

### Encaje
- **Nunca copiloto en vivo (F7-D10; PRD, 7.2.7).** Un copiloto en vivo recibe las preguntas de una entrevista real
  mientras ocurre y le sopla la respuesta. Aquí la sugerencia solo existe para las preguntas que Horma ya le ha hecho
  en su práctica, pedidas por su número: Horma no recibe nunca una pregunta escrita por ella, ni audio, ni texto de
  otra aplicación (el dictado solo escribe la respuesta de ella). Y es una orientación con huecos, no una respuesta para leer en voz alta.
- **Topes del gratuito y del pase (D-286 y D-287).** Estimado: ~0,001 USD por sugerencia con el modelo pequeño
  (entrada de unos 5.000 tokens y salida de unos 400; ~0,015 con el mayor). Una entrevista entera con sugerencia en
  sus 12 preguntas: ~0,012 USD, el 4 % del gratuito (0,30 USD al día y al mes) y el 0,6 % del día del pase (2 USD).
  Con el mayor serían ~0,18 USD, el 60 % del gratuito: por eso el mayor solo entra si Mar lo decide, con el precio
  (D-293). El coste real se
  mide en T15 y se anota en el PRD, paso 6.

## Sin comprobar
- Si el modelo pequeño escribe sugerencias útiles sin inventar (T17). La comprobación por código coge cifras, fechas
  y nombres; un logro inventado sin cifras («mejoraste el servicio») solo lo mide el set, con la lista de cada caso.
- Cuánto tarda una sugerencia con el modelo pequeño (estimado: unos segundos).
- Los nombres exactos de la API de reconocimiento en el dispositivo de Chrome 139+ y si el paquete `es-ES` existe
  (F9 lo marca sin confirmar). Si no existe, en Chrome se dicta en la nube, con aviso.
- La calidad del dictado en español en Safari y en el teclado del móvil.
- Si el modelo pequeño elige y adapta bien las preguntas (T10).
- El coste real por entrevista y lo que alargan las respuestas cada candidatura (se miden en T10 y T16).

## Del 10-dic, al probar la puerta (T18)

- **Micrófono (Mar, 17:17):** «en vez de dictar, un icono de microfono similar a como funciona el de whatsapp, que se ve
  si estás hablando y luego enviar». Las barras se mueven con los avisos de voz del navegador, sin abrir el audio (Horma
  sigue sin recibirlo). «Enviar» para el dictado y guarda la respuesta; «Descartar» deja el texto como estaba.
- **Supuesto (D-262):** la regla nueva de «baja por…» solo se aplica a las respuestas de la entrevista. En los CV no
  cambia nada: ahí la baja explica un periodo sin trabajar y el set `perfil` la espera.
- **D-319 (Mar, 10-dic, 17:29), puntuación al dictar:** «Modelo pequeño (Recomendado)». ~0,001 USD por respuesta, dentro
  del gasto del día; el código comprueba que no cambia ninguna palabra; prompt nuevo y eval pequeño (~0,05 USD).
- **Supuestos de D-319 (D-262):** se puntúa solo lo dictado, no lo que ya había escrito; si tarda más de 15 s, se
  queda sin signos; «palabra» es lo que va entre espacios sin los signos de los extremos, sin distinguir mayúsculas
  (las tildes y «3,5» sí cuentan).
- **D-321 (Mar, 10-dic, 18:40), la política:** «Juntarla con la del paso 7 (Recomendado)». Hoy no sube la versión; la
  frase de los signos va en la versión única de D-311 (`specs/011-aplicacion-autonoma/plan.md`).
