---
type: prd
title: Horma — Product Requirements Document (PRD)
description: Guía de producto de la ampliación de Horma, por pasos de construcción — problema, objetivos medibles, alcance por pasos (historia, qué incluye, puerta de salida y dependencias), requisitos, restricciones, fuera de alcance, riesgos y dependencias. Cada spec cita la parte que desarrolla.
tags: [prd, producto, sdd]
status: active
sources: [./constitution.md, ./system.md, ./index.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-11-25 }
stale_after: null
---

# Horma — Product Requirements Document (PRD)

Documento: `specs/prd.md`
Módulo / Asignatura: PRD Ampliaciones Horma
Caso: Horma — proyecto propio del bootcamp de AI Engineering
Estado: en [`index.md`](./index.md). Los `[pendiente]` se cierran en el paso que los cita
Autores: Mar

**Cómo se usa.** Dice el qué, el porqué y el orden. El cómo está en la [constitución](./constitution.md), la
[spec de sistema](./system.md) y cada `specs/NNN-<feature>/`; el estado, en [`index.md`](./index.md). Cada spec
nueva cita en su cabecera los RF, NFR y US de este documento que desarrolla («PRD RF-003»). Lo que falta va
como `[pendiente]`; no se inventa.

## 1. Contexto y Problema de Negocio

**Para quién.** Personas que buscan empleo en España, en español y en cualquier sector. Una sola persona
(Mar) construye y administra Horma.

**Situación actual.** Quien busca empleo adapta el CV y la carta a mano para cada oferta, o usa una
herramienta de IA que escribe por ella. Horma ya hace (fases 0 a 10, en `main`): perfil desde el CV con el
origen de cada dato, ofertas con compatibilidad 0-100 explicada, y CV y carta adaptados que la usuaria aprueba
y descarga. Corre en local, con datos inventados y 12 agentes en uso.

**Dolor medido.**
- La IA genérica penaliza: el 51 % de 200 personas de RR. HH. en España descartaría un CV sospechoso de IA
  (encuesta de un vendedor, jun-2026; orientativa).
- El descarte automático real son las preguntas eliminatorias, no el formato del CV.
- Los que envían candidaturas sin revisar concentran las quejas del sector: respuestas erróneas en formularios
  y cuentas restringidas.
- Tiempo y candidaturas por usuaria: [pendiente: no hay medición propia; sale de la prueba con cinco personas].

**Qué falla hoy en Horma.**
- La compatibilidad no es fiable: 0,67-0,71 de los casos dentro de ±10 puntos (21 casos) al decidir este PRD. Tras la
  spec 012 llega a 0,907-0,926 (60 casos), pero con rechazos graves y sin aprobar la revisión a ciegas (D-127; examen del 20-dic: 14 de 20, pide 17).
- Pocas ofertas de España: dos fuentes activas (Jobicy y Himalayas) más las que pega la usuaria.
- Nadie comprueba el PDF final, que es lo que lee la empresa.
- No hay textos legales, ni borrar la cuenta, ni descargar los datos: no puede entrar ninguna usuaria real.
- La usuaria envía cada candidatura a mano y anota a mano la respuesta.

**Si nadie hace nada:** Horma se queda en una demo con datos inventados, sin usuarias y sin lo que la
distingue de sus rivales directos (cita visible por línea, carta en español, cualquier sector).

## 2. Objetivos y Métricas de Éxito

Horma prepara, envía y sigue candidaturas veraces para quien busca empleo en España, sin inventar nada y sin
actuar fuera de lo que ella ha aprobado.

Sin fecha: cada paso se cierra al cumplir su puerta de salida, y cada meta se cumple antes de la primera
usuaria real.

| Objetivo de Negocio | Métrica (SLI / KPI) | Línea Base (Actual) | Meta de Éxito (SLO) |
|---|---|---|---|
| Compatibilidad fiable | Casos del eval `recomendacion` con la nota dentro de ±10 | 0,67-0,71 (21 casos) | ≥ 0,90, estable en 3 ejecuciones |
| Puestos sugeridos con evidencia | Precisión y cobertura sobre un set de 30 CV | N/A: nunca medido (solo se midió casar ofertas: 1,00 y 0,945) | 0 ajenos marcados; precisión ≥ 0,95 marcados y ≥ 0,85 sin marcar; cobertura ≥ 0,80 (F4-D5; spec 012, RF-12.3) |
| CV y carta sin inventar | Frases sin origen en el eval `cv` | 0 (33/33, 22-nov) | 0, y además el PDF final comprobado en el 100 % de las candidaturas |
| Más ofertas de España | Ofertas vigentes de España en el catálogo | 30 de 179 (29-nov); 2 fuentes activas | 5.000 (D-024) |
| Envío dentro de una regla | Envíos con una respuesta inventada o fuera de la regla | N/A: no existe | 0; porcentaje que sale sin intervención: [pendiente: tras la medición de destinos] |
| Gasto acotado | USD por usuaria y día; USD por candidatura | Tope de 1 USD al día; 0,12-0,18 por candidatura (22-nov) | Pase de 30 días: 8 USD por pase y 2 USD al día; gratuito: 0,30 USD al mes y al día; cambiables en Admin (spec 017; F8, D-286 a D-288). Se revisan con el coste medido y dos semanas de uso real (F1-E5) |
| Privacidad lista para usuarias | Hallazgos abiertos de la revisión de RGPD | 9 | 0, con la evaluación de impacto hecha |

## 3. Personas y Usuarios

- **Primaria — «la candidata»:** busca empleo en España, de cualquier sector y sin perfil técnico. Usa Horma
  en el móvil o el ordenador unos minutos al día. Necesita candidaturas veraces y no perder el control: ver y
  poder parar todo lo que sale en su nombre.
- **Gestión — «la administradora» (Mar):** vigila el gasto, las fuentes, los fallos de portales y las alertas.
  No puede empeorar: el coste por usuaria, la veracidad y el cumplimiento legal.
- **Stakeholder — el profesor:** evalúa el método (specs, evals, arquitectura) y revisa el RGPD.
- **Terceros — la empresa que recibe la candidatura:** no usa Horma. Le importa que lo recibido sea cierto y
  que sepa cuándo le escribe una IA.

## 4. Alcance del Producto y User Stories Principales

**v1.0:** Horma web, en español y para España, abierta a las primeras usuarias reales.

**Cómo se lee.** El alcance va por **pasos de construcción**, en el orden en que se construyen. Se llaman
«paso» y no «fase» para no chocar con las fases 0 a 10, ya hechas. El número de spec y el de paso son nombres
fijos, no el orden: tras el paso 2 va el 5 (D-095), que se parte en 5 y 5b (D-253). Se construye en dos carriles a la vez (D-260): A, producto (pasos 3, 4, 6, 7, 8, 12, 13 y 8b); B, plataforma e ingesta (cierre del 5, paso 11 en sus dos partes, 5b y lo técnico del 9). Cada paso dice: por qué va ahí, historia, qué incluye, puerta de salida y de qué depende. Quién hace
qué y cuándo: la hoja de ruta (documento de trabajo). Prioridad MoSCoW: D-011.

| Paso | Qué | Spec | Historia | Carril |
|---|---|---|---|---|
| 1 | Medición de destinos y mejoras pequeñas | 011 (parte 1) | US-001 (solo medir) | — |
| 2 | `matcher` y puestos afines | 012 | US-002 | B (la vuelta, D-362) |
| 5 | Ingesta y vigilancia | 014 | US-005 | B (cierre) |
| 3 | Calidad de CV y carta, con PDF comprobado | 013 | US-004 | A |
| 11 (parte 1) | Despliegue en un servidor propio: preparar, en local | 018 | — | B |
| 4 | Privacidad y cuenta | 015 | US-003 | A |
| 11 (parte 2) | Despliegue en un servidor propio: desplegar, en Netcup (D-365) | 018 | — | B |
| 6 | Entrevista por texto | 016 | US-008 | A |
| 5b | Ingesta: grandes de pago y fuentes nuevas | 014 | US-005 | B |
| 7 | Envío y correo, en modo prueba | 011 (parte 2); 015, bloque N | US-001, US-009 | A; el B hace G (buzón y copia) y el bloque N (D-362) |
| 8 | Gasto por usuaria | 017 | US-006 | A |
| 12 | Perfil por vistas, la entrevista y «Cuenta» (auditoría F23) | 020 | — | A |
| 13 | Rediseño «Calma», «Avísame» y demo pública (auditoría F31) | 021 | — | A; el B, la demo y el servidor de «Avísame» |
| 8b | Cobro y condiciones de uso: se construye apagado y se enciende con el «sí» legal | 019 | — | A |
| 9 | Salida a usuarias | sin spec propia | — | B, lo técnico; después, las personas |
| 10 | Envío real y seguir las respuestas | 011 (parte 3 y, de la 2, lo que D-355 deja para después) | US-001, US-007 | — |

### Paso 1 · Medición de destinos y mejoras pequeñas (spec 011, parte 1)

- **Por qué va ahí:** medir cuesta 0 USD y dice cuántas candidaturas podrán salir solas (R-02) antes de
  invertir en el envío. Las mejoras pequeñas limpian lo que ya se ve, sin riesgo.
- **Historia:** la parte de medir de US-001 (paso 7). El bloque M no tiene historia: corrige lo construido.
- **Qué incluye:**
  - RF-001: `portales.json`, `resolver_destino` y la medición en consola y en Admin.
  - RF-016: el aviso «Hemos quitado un dato personal» se ve; una fuente que responde 403
    (Adzuna) queda «no apta» con motivo; botones de archivo con una sola norma; resaltado simétrico en «Añadir
    oferta»; barras sin borde; barra de rango de compatibilidad.
  - No incluye los cambios de constitución y de RT del envío: van con el paso 7.
- **Puerta de salida:** Mar lee la medición del catálogo real y se anota como decisión; el bloque M, probado
  por Mar a 1280 y 390 px, en claro y en oscuro; suite verde.
- **Depende de:** la parte 1 de la spec 011.

### Paso 2 · `matcher` y puestos afines (spec 012)

- **Por qué va ahí:** es el mayor fallo (0,67 al decidirlo, frente a 0,90). Todo lo de después —redactar, avisar y
  enviar— se apoya en la nota y en los puestos.
- **Historia — US-002 [MUST HAVE / Riesgo Alto]: Compatibilidad y puestos en los que puedo confiar.**
  Como candidata, quiero que la nota y los puestos sugeridos salgan de lo que he hecho de verdad, para no
  perder tiempo ni enviar candidaturas a puestos ajenos.

  Scenario: Puesto sin evidencia
  Given mi CV solo nombra «Excel» como habilidad
  When Horma sugiere puestos
  Then «Controller financiero» no llega marcado
  And cada puesto marcado cita el puesto que ya he tenido

- **Qué incluye** (RF-006, RF-007):
  - Puestos afines según el informe F4 (F4-D1 a D9, decididas). Primero se mide con un set de 30 CV (F4-D5);
    junior sin experiencia: puestos por titulación, marcados (F4-D7); set de la 9a repasado y con ~50
    sinónimos (F4-D9).
  - Sinónimos de puestos (F4-D6): la cobertura bajó a 0,58, se midieron tres vías y entran una tabla en código y
    las formas que da el modelo pequeño (D-053, D-061; 0,68 en puestos nuevos). Embeddings y ESCO, descartados
    por lo medido.
  - Medir mejor: eval `recomendacion` de 21 a unos 60 casos (más sectores, notas intermedias, perfiles casi
    vacíos, ofertas incompletas y correcciones importadas), 3 ejecuciones por caso y el orden de la lista
    además del ±10. Los tramos de la nota ya están en el prompt, sin medir.
  - Explicaciones fiables: el `matcher` cita fragmentos literales y un verificador en código comprueba que
    existen; no nombra las instrucciones embebidas de una oferta. Revisor, solo en el eval: cada rechazo se
    juzga dos veces más y cuenta si lo confirman 2 de 3; Mar revisa los confirmados (D-098).
  - Equidad: el clasificador y el `matcher` leen una copia del perfil sin nombre y con los puestos en «/a»
    (D-043 a D-047; spec 012, RF-12.30); en edad, nacionalidad y huecos, pares con la nota igual (±3).
  - Robustez: ofertas en otro idioma, muy largas, con inyección o sin datos; fallos parciales. Falla con
    aviso, nunca con una nota inventada. Ignorar el texto invisible en `convertir_cv`.
  - Familia de cada oferta (F4-D3: los puestos genéricos casan solo con ofertas de su familia).
  - Correcciones de la usuaria: su nota manda en su lista y ve el motivo que escribió; Mar las revisa antes de
    cada medición del eval (D-027).
  - Punto 3 · Condiciones: fuera de la nota, como LinkedIn, Indeed y Jobright. Una línea junto al veredicto dice
    la condición que falta o no se cumple y, a igual nota, va antes la que cumple todo (D-026).
  - Veredicto en palabras junto a la nota, puesto por código y por franjas (F7-D5): «Muy compatible»,
    «Compatible», «Poco compatible», «No te la recomendamos». La frase de la nota por franjas (70-100, 50-69,
    30-49, 0-29) la pone el código, con la nota ya acotada (D-080).
  - Nota acotada por código (D-080): el `matcher` marca cada requisito de la oferta (cubierto, a medias o no) y
    su relación con el puesto, sigue dando la nota y el código le pone suelos y topes.
  - Tener más de lo que pide la oferta no resta; se avisa junto al veredicto: «Pide menos de lo que tienes»
    (D-081).
  - Otro oficio (D-084 y D-085): cumplir lo pedido desde otro oficio deja la nota entre 30 y 55; lo afín no se
    acota, y una oferta que casa con un puesto marcado por ella en «Qué buscas» no cuenta como otro oficio.
  - Ahorro: puntuar con el modelo pequeño si pasa el eval (F1-E6). Medido: no pasa (nota 0,72-0,78);
    sigue el modelo mayor y se vuelve a probar más adelante (D-117).
- **Puerta de salida:** eval `recomendacion` ≥ 0,90 dentro de ±10, estable en 3 ejecuciones (NFR-02) y de
  vuelta en `evals-reales`; 100 % sin rasgos personales ni diferencias por pares; 100 % de explicaciones con
  citas verificadas; revisor con al menos el 95 % sin rechazo confirmado por pasada y 0 graves (D-098, D-112 y D-115); set de
  30 CV en sus umbrales (sección 2); ningún puesto marcado sin evidencia; revisión de Mar sobre 20
  recomendaciones.
- **Depende de:** el paso 1. Cerrado como «medido, B11 sin aprobar» (D-127): se retoma antes de usuarias reales. El
  examen es la revisión a ciegas de Mar sobre 20 recomendaciones reales: aprueba con 17 de 20 en su franja, ninguna
  a dos y 0 datos inventados (D-116). Examen del bloque R (20-dic): 14 de 20, la 3 y la 14 a dos franjas, 0 inventados; sin aprobar.

### Paso 5 · Ingesta y vigilancia (spec 014)

- **Por qué va ahí:** justo después del paso 2 (D-095): más ofertas solo sirven cuando ya se puntúan bien. Parte de
  F5 y F10, la prueba práctica y el censo de canales con su repesca (DEP-01; D-101 a D-107 y D-131 a D-159).
- **Historia — US-005 [MUST HAVE / Riesgo Medio]: Más ofertas de España y vigentes.**
  Como candidata, quiero ver muchas ofertas de España que sigan abiertas, para tener donde elegir.

  Scenario: Oferta cerrada
  Given una oferta del catálogo ya no está publicada
  When Horma va a puntuarla o a redactar su candidatura
  Then lo comprueba antes, no gasta en ella y la retira

- **Qué incluye** (RF-010, RF-011, RF-017). El detalle, las fuentes y las tandas, en la spec 014:
  - Ingesta programada, sin la administradora, en el PC de Mar unas horas al día (D-161); desde la
    mudanza del paso 11, en el servidor de producción, junto a la web y la base (D-264). El programador de tareas
    se crea aquí y lo reutiliza el paso 7.
  - Ritmo y buenas prácticas: el ingestor cumple RT-15 a RT-19 de `system.md`. Señales de IA al calificar una fuente
    (D-104): no apta si su `robots.txt` veta a agentes de IA o dice `ai-input=no`, salvo un dato abierto con licencia
    expresa (Lanbide, D-103). Cuatro resultados, también para las fuentes ya activas (D-177, D-228): no apta si
    prohíben robots o minería de datos; a permiso si limitan el uso a personal o no comercial o prohíben extraer;
    «sin copiar» (datos, análisis de Horma y enlace) si solo prohíben copiar; apta si callan.
  - Comprobar con código que la oferta sigue abierta antes de puntuarla, redactar o enviar (F7-D4).
  - Cómo ampliar las ofertas (F7-D2, cambiada por D-136 y D-137): leer enteras las fuentes y medir el embudo de
    cada una; Scrapy como base y un método por tipo de web (D-138): feeds de ATS, datos abiertos, HTML y sitemap de
    ETT y grandes empleadores, y Playwright solo por excepción. Apify, ScrapingBee, Zyte y Firecrawl, con presupuesto
    y nunca para seguir tras un bloqueo (D-139). LinkedIn, Indeed e InfoJobs, solo por Apify (D-140, D-143).
  - Ofertas que llegan con permiso de origen (D-189): los servicios de desbloqueo quedan fuera. A ETT y empresas
    se les pide la URL del feed que ya envían a los agregadores; se lee como una fuente más al primer «sí»
    (D-203). Lector genérico de `JobPosting`, tras su prueba (D-195); Lever y Ashby, con censo semanal (D-200).
    Cornerstone, descartado: su prueba no llegó al mínimo (D-209; spec 014).
    Búsqueda web para el vigía, descartada: su prueba no llegó al mínimo (D-196; spec 014).
    Alertas de empleo que la usuaria hace llegar a su dirección de Horma (D-214; tras la prueba con las cinco
    personas, D-355): InfoJobs, Indeed y LinkedIn.
  - Fuentes de extracto con enlace (D-141, D-145) y «sin copiar» (D-228), marcadas «sin texto completo», y empleo
    público, aparte. Las fuentes «con permiso» y las «a permiso» entran solo con un «sí» por escrito o su feed (D-025,
    D-149, D-153, D-156, D-222); sus ofertas llegan también por canales con permiso y por lo que trae la usuaria
    (D-228). Ninguna se activa sin calificación apta; con ella, cada fuente es un cambio pequeño.
  - Tope de gasto de la ingesta: 3 USD al día como máximo para el analizador y Apify, ajustable por la administradora
    (D-160); hoy, 1 USD al día: 30 USD al mes (D-231), que sube por tramos al abrir cada fuente grande. Con filtro por
    código antes del modelo y lotes (D-107). Comprar un feed, solo para el hueco que quede y tras su muestra (D-151).
  - Fuentes de pago: se analiza todo lo nuevo de España, tras quitar las repetidas por código (D-229). Entran por
    tramos: muestras; después Indeed y LinkedIn; InfoJobs y el feed comprado, con ingresos o si su muestra lo
    justifica (D-230).
  - Vigía diario (D-142, D-162): salud de fuentes y herramientas por código y hasta 10 calificaciones al día de
    fuentes candidatas, con un tope de 0,30 USD al día. Propone; no activa nada.
  - Enseñar el texto de la oferta según las condiciones de cada fuente.
  - Buscar por lugar (D-163; RF-017): uno o varios lugares que se suman (municipio, comarca, provincia, comunidad
    autónoma, país o remoto), con la tabla del INE y sin modelo; lo ambiguo se pregunta, nunca se adivina.
  - Corte (D-253): el paso se cierra con las muestras de los grandes (LinkedIn, Indeed e InfoJobs), lo ya construido
    activado, el vigía de salud y la puerta. Abrir los grandes de pago y descubrir fuentes nuevas pasa al paso 5b. La
    puerta de 7 días corre de fondo: el paso 3 no la espera (D-260).
- **Puerta de salida:** la ingesta corre sola 7 días seguidos, sin la administradora; 5.000 ofertas vigentes de
  España en el catálogo (D-024); una oferta cerrada se retira sin gastar (test); tests de RT-15 a RT-19 en verde.
- **Depende de:** DEP-01 (F5) y el paso 2.

### Paso 3 · Calidad de CV y carta, con PDF comprobado (spec 013)

- **Por qué va ahí:** lo que lee la empresa tiene que ser bueno y estar comprobado antes de que Horma pueda
  enviarlo. Va tras el paso 5 (D-095), sin esperar a su puerta de 7 días (D-260), y necesita el 2 porque el aviso de
  eliminatorios se apoya en la compatibilidad.
- **Historia — US-004 [MUST HAVE / Riesgo Medio]: Un CV y una carta que pasan a quien los lee.**
  Como candidata, quiero que mi CV y mi carta pasen el ATS, la IA de selección y a la recruiter sin inventar
  nada, para llegar a la entrevista.

  Scenario: PDF comprobado
  Given Horma ha redactado mi CV para una oferta
  When genera el PDF
  Then comprueba en el propio PDF el orden de lectura, las tildes y el contacto
  And me avisa si la oferta pide algo eliminatorio que no consta en mi perfil

- **Qué incluye** (RF-008, RF-009):
  - Rúbricas y ejemplos del informe F2 (F2-D1 a D9) en `redactor-cv`, `redactor-carta` y `juez-candidatura`,
    con evals. Sin agente solo para la carta: `redactor-carta` ya lo es (F2-D5).
  - Panel de tres lectores (ATS, IA de selección y recruiter), sin inventar: **primordial para Mar.** La IA de
    selección es un agente pequeño nuevo, `lector-ia` (D-041); ella ve tres líneas en la candidatura (D-042).
  - Comprobación del PDF final y puerta de hechos sin modelo antes del PDF: cifras, fechas y nombres (F7-D3). Sin
    listas de verbos ni de cargos: se puede decir con más fuerza lo que la descripción respalda, como liderar sin
    el cargo o un «nivel medio» como B2 (D-054).
  - Contacto (correo, teléfono, ciudad y LinkedIn) en Perfil; lo pone el código en el PDF y nunca llega al modelo
    (D-039).
  - CV: experiencias con tareas y logros (el perfil no cambia: el redactor los distingue, D-040); ideas para
    medir los logros en el aviso «Sin cifras», con un agente pequeño nuevo, `ideas-logros` (D-055); mejor
    redacción; diseños aptos para ATS, elegibles.
  - Carta: mejor redacción y diseño; tono formal o informal según la oferta; carta honesta y simple como seña
    de Horma; reglas de las mejores guías de cartas (D-056); saludo a la persona de selección si la oferta da su
    nombre, con «Sr.» o «Sra.» si la oferta lo deja claro, y, si no, al equipo de selección de la empresa (D-057 y
    D-060).
  - Requisitos eliminatorios: avisan y no frenan; ella puede enviar la candidatura igual (D-058).
  - Ofertas «sin texto completo» del paso 5: al preparar, Horma lee la original o pide el texto; si no, avisa (D-170).
  - Editor tipo procesador de texto (negrita, listas, títulos), sin Markdown a la vista.
  - Del cruce del 22-nov: falsos «Dato dudoso», recortes del extractor (eval `perfil`) y «manejo de
    ordenador» como hueco (F2-D3).
  - Landing: solo promete lo que ya funciona. El mensaje de Horma (F7-D1) pasa al paso 9 (D-066).
  - Marca de «generado con IA» en el PDF (F9-D7): [pendiente: solo si la asesoría legal confirma que obliga].
  - Las fechas MM-AAAA no cambian: en la prueba propia del PDF (DEP-05), guion y barra dieron lo mismo.
- **Puerta de salida:** eval `cv` con 0 frases sin origen (NFR-01); el PDF, comprobado en el 100 % de las
  candidaturas; eval `perfil` en su umbral; panel de lectores: programas 100 %, IA ≥ 0,90 y persona ≥ 0,90
  (D-042; spec 013, RF-13.32).
- **Depende de:** el paso 2 y DEP-05.

### Paso 5b · Ingesta: grandes de pago y fuentes nuevas (spec 014)

- **Por qué va ahí:** en el carril B, tras desplegar (D-253 y D-260): no frena lo que lee la empresa, los grandes
  cuestan cada mes desde que se abren y su lectura ya corre en el servidor (D-264).
- **Historia:** US-005, la misma del paso 5.
- **Qué incluye** (RF-010; las tareas siguen en la spec 014): abrir los grandes por tramos (D-229, D-230), con lo
  que digan sus muestras; descubrir fuentes nuevas (vigía de candidatas, boletines, lector genérico de
  `JobPosting`, Personio completo y Gi Group); índices para un catálogo grande; y probar el
  razonamiento limitado del analizador antes de abrir Indeed y LinkedIn.
  - Datos de la oferta (D-324, RF-020; spec 014, bloque I): contrato, jornada y modalidad tomados por código de los
    campos de las fuentes que los traen, con un mapa por fuente; la jornada, como dato propio; el analizador solo
    rellena lo que la fuente no da; en «Qué buscas», «Jornada» aparte y «Solo las que lo dicen». Sin volver a analizar
    el catálogo; sobre de 0,3 USD para el eval `ofertas`.
- **Puerta de salida:** cada fuente nueva, calificada y con su embudo medido; ningún día por encima de los topes; los
  tres datos de la oferta medidos por fuente antes y después, con el set `ofertas` en su umbral.
- **Depende de:** el paso 5 y el paso 11, parte 2 (Horma desplegada). Cada gasto, con el OK de Mar.

### Paso 4 · Privacidad y cuenta (spec 015)

- **Por qué va ahí:** sin base legal no puede entrar ninguna usuaria (R-04). Además crea la pantalla
  «Configuración» y los consentimientos, que reutilizan la entrevista (paso 6) y el envío (paso 7).
- **Historia — US-003 [MUST HAVE / Riesgo Alto]: Mis datos, bajo mi control.**
  Como candidata, quiero saber qué hace Horma con mis datos y poder borrarlos o llevármelos, para usarla con
  confianza.

  Scenario: Borrar la cuenta
  Given tengo perfil, candidaturas y documentos subidos
  When pulso «Borrar mi cuenta» en Configuración y lo confirmo
  Then mi cuenta se cierra al momento y, si no la recupero en 30 días, no queda ningún dato mío
  (en las copias de seguridad, 14 días después)
  And mi nombre, correo y teléfono nunca han llegado al modelo

  Scenario: El archivo de mi CV
  Given subo mi CV
  When Horma lo ha leído
  Then me pregunta «¿Guardamos tu archivo original?», con un aviso y las líneas si ha visto datos delicados
  And si digo que no o no contesto, el archivo ya no existe, «Ver» me enseña el texto leído y no hay «Descargar»
  And si digo que sí, se guarda cifrado y puedo verlo, descargarlo y borrarlo cuando quiera

- **Qué incluye** (RF-012, RF-013; informe F9):
  - Entrada cerrada hasta el paso 9: solo administradoras y cuentas de prueba.
  - Quitar nombre, correo, teléfono, dirección y enlaces antes del modelo, en la puerta única (RT-21); el nombre se
    pide al subir el primer CV, prellenado con el de Google (D-265).
  - Política de privacidad, avisos y consentimientos (F9, apartado 11); página de subencargados y «no
    entrenamos».
  - Borrar la cuenta (con 30 días para recuperarla, D-265), borrar una candidatura, descargar los datos y plazos
    de conservación (F9-D8). Borrar y descargar recorren por código las tablas con dueña (RT-22).
  - Arreglos de F9 (apartado 3): borrar un CV borra lo derivado (RF-10.14); RLS en `llm_llamadas` (los puntos de control
    que también la llevaban se borran, RF-10.19); filtro del art. 9 antes del modelo, con las líneas quitadas a su vista al subir, sin guardarlas (D-265 y D-353), ampliado y sin prometer el 100 % (D-366); plazos y limpieza de registros;
    `exportar` y `--traza` sin datos reales; Anthropic y Google en `revision-lineas-rojas.md`.
  - Pantalla «Configuración», abierta desde el nombre en la cabecera: consentimientos, borrar y descargar. Los
    ajustes del envío se añaden en el paso 7. Solo preferencias de comodidad, nunca salvaguardas. Desde el paso 12 se
    llama «Cuenta» y es la cuarta pestaña (D-329).
  - El archivo original del CV (D-336 y D-353; US-003, RF-012, RF-013, NFR-04, NFR-09; 015, bloque O): se borra al leerlo; solo se
    guarda, cifrado y con una clave que no está en la base ni en sus copias, si ella dice que sí cuando Horma se lo
    pregunta tras leerlo, con alerta si ve datos delicados (art. 9.2 a); retirable.
- **Puerta de salida:** los 9 hallazgos de F9, a 0; borrar y descargar, probados por Mar; test de que ningún
  prompt lleva contacto (NFR-04).
- **Spec:** `specs/015-privacidad-cuenta/` (D-262 y D-265).
- **Depende de:** el paso 3. Se prueba ya en producción (D-261). La entrada cerrada (015, T02) se fusiona antes de
  desplegar (018). La evaluación de impacto (DEP-03) y la asesoría legal (DEP-04) no bloquean
  construir: bloquean el paso 9.

### Paso 6 · Entrevista por texto (spec 016; sustituye a la parte 9b de la 009)

- **Por qué va ahí:** usa los consentimientos del paso 4 y deja lista la tabla de respuestas que comparte con
  el envío (paso 7). Es de riesgo bajo.
- **Historia — US-008 [SHOULD HAVE / Riesgo Bajo]: Entrevista por texto.**
  Como candidata, quiero responder por escrito o dictando a preguntas de recruiter, para resolver huecos de mi
  perfil y que mis CV y cartas suenen a mí.
- **Qué incluye** (RF-014):
  - Una sola spec con texto, dictado y dos agentes pequeños (`entrevistador` y `orientador_respuesta`). Sustituye a
    la 9b, retirada de la spec 009; parte de RF-10.12 y RF-10.12b.
  - Catálogo de 100 preguntas de comportamiento y situacionales, sin test ni evaluación psicológica: propuesta de
    130 de Fable (F18), recortada y aprobada por Mar (D-267, D-282). Las incómodas, solo si ella las enciende en Configuración, dos como
    mucho y con «Prefiero no contarlo» (D-270 y D-275); un dilema de trabajo como mucho por entrevista (D-272); al
    empezar, una línea le pide contar solo lo profesional (D-271 y D-276).
  - Tras el CV maestro: resuelve huecos, guarda respuestas con origen y capta el estilo. Pregunta cifras y
    alcance (F2-D7). Una sola tabla de respuestas, compartida con el paso 7.
  - Preguntas escritas desde el CV; nunca copiloto en vivo (F7-D10). Desde la oferta, nada en este paso (D-266): lo
    que pide y no consta sigue por «Corregir explicación» (RF-10.15).
  - Dictado con un botón de micrófono: primero en el dispositivo; si no se puede, en la nube y con aviso
    previo (F9-D6).
  - Respuesta sugerida (D-289 a D-291; spec 016, RF-16.38): junto a cada pregunta, salvo las de hueco, «Ver respuesta
    sugerida». Es una orientación en condicional («Podrías decir…») escrita al pulsar con su CV y sus respuestas
    anteriores, ya pasadas por el filtro de datos delicados (paso 4), con huecos visibles para lo que falta y sin
    inventar logros (NFR-01) ni usar la oferta (D-266). Se ve y no se guarda, ni sirve de fuente para CV y cartas;
    sin botón de copiar. Solo para las preguntas que Horma le hace en su entrevista, nunca para una que escriba ella:
    no es un copiloto en vivo (7.2.7). Si con el modelo pequeño no es viable, decide Mar: una guía fija por pregunta,
    sin modelo, o mantenerla subiendo el precio (D-292 y D-293).
- **Puerta de salida:** catálogo de preguntas aprobado por Mar; set `entrevista` en 1,0; set `orientador-respuesta`
  con 0 sugerencias con un dato inventado y el resto en 1,0; los casos nuevos de los evals `cv` (0 frases sin origen) y
  `estilo` en su umbral; las respuestas se usan como fuente con origen y nunca las de «Prefiero no contarlo»; la
  respuesta sugerida no queda en ninguna tabla; lote de pruebas de Mar, escritorio en local y móvil en el servidor (D-306; spec 016, «Puerta del paso 6»).
  Coste real, medido con el modelo pequeño en los evals (T15): preparar las preguntas de una entrevista,
  ~0,002 USD; una respuesta sugerida, ~0,0007 USD (0,0006 a 0,0009; con un CV y respuestas largos se estima en menos
  de 0,002), por debajo del máximo de 0,005 de D-293. No incluye rehacer la guía de estilo (una vez, estimado
  ~0,03). Cuenta en el tope diario de la usuaria y en el del periodo (NFR-06, spec 017).
- **Spec:** `specs/016-entrevista/` (D-262, D-266 y D-267), ajustada con el informe F18 (D-270 a D-272, D-275 y
  D-276) y con la respuesta sugerida (D-289 a D-293).
- **Depende de:** el paso 4. El catálogo ya está aprobado (100 preguntas; D-267, D-282).

### Paso 7 · Envío y correo, en modo prueba (spec 011, parte 2)

- **Por qué va ahí:** es lo más arriesgado y lo único que no se deshace (R-01). Se construye cuando lo que
  envía —nota, puestos, CV, carta y datos— ya es fiable, y siempre en modo prueba.
- **Historia — US-001 [SHOULD HAVE / Riesgo Alto]: Horma envía por mí dentro de mi regla.**
  Como candidata, quiero que Horma envíe las candidaturas que cumplen una regla que he visto y confirmado, para
  no rellenar cada formulario a mano.

  Scenario: Envío en la tanda
  Given he activado «Enviar candidaturas por mí» con compatibilidad mínima 75 y tope de 3 al día
  And una oferta cumple mi regla y su candidatura no tiene avisos
  When llega la hora de la tanda y no he pulsado «Parar»
  Then Horma la envía y la veo en «Enviadas» con cada respuesta y su origen
  And nunca salen más de 3 en el día

  Scenario: Falta un dato
  Given el formulario tiene una pregunta obligatoria sin respuesta con origen
  When Horma prepara el envío
  Then se para, me lo pregunta en «Pendientes de ti» y no envía nada hasta que respondo

- **Historia — US-009 [SHOULD HAVE / Riesgo Bajo]: Mis ofertas nuevas, en mi correo.** *(D-324; antes de usuarias.)*
  Como candidata, quiero recibir por correo mis ofertas nuevas más compatibles, cada semana o cada día, para no
  perderme ninguna aunque no entre en Horma.

  Scenario: Correo semanal
  Given he activado «Correo con tus ofertas nuevas» cada semana
  And desde el último correo han llegado ofertas que cumplen «Qué buscas»
  When llega el lunes a las 8:00
  Then recibo un correo con las más compatibles, ninguna recibida antes
  And «Darme de baja» funciona en un toque, sin entrar en Horma

- **Qué incluye** (RF-002 a RF-005 y RF-021). Parte 2 de la spec 011, especificada por adelantado (D-178) y
  construida en su orden. Insumos: el informe F3 y la spec del 23-nov, archivada, cuyas decisiones (P1-P14) siguen
  valiendo.
  - Regla de envío, ajustes del envío en «Configuración» y puestos de envío, que se activan, desactivan y
    eliminan (F4-D8: solo los de nivel 1 o marcados por ella).
  - Formulario y respuestas con origen; bandeja «Pendientes de ti». Permiso de trabajo y datos que solo ella
    puede dar: se usan en ese envío y se borran, salvo que ella active guardarlos; el modelo nunca los ve
    (F9-D3). ⚠️ Cambia la constitución y RT-09.
  - Flujo, puerta de envío, registro a la vista y portal de mentira; canal de navegador con pasos fijos.
  - Dirección de Horma con copia a su correo (F3-D6) y limpieza de lo guardado a los 30 días. Seguir las respuestas
    pasa al paso 10 y las alertas de empleo, a después de la prueba con las cinco personas (D-355; pasos 9 y 10).
  - Tanda con aviso la víspera, «Parar», «Parar todo» y vigilancia de portales con pausa automática.
  - De F9: la casilla de privacidad, solo como acuse (F9-D2); sin portal fijo, se elige tras medir (F9-D4).
  - Con la regla, una oferta con un eliminatorio que no consta no sale sola: va a «Pendientes de ti» (D-179).
  - El envío guarda su estado en un solo sitio, la tabla de envíos (D-004, confirmado en el plan de la parte 2).
  - Preparado para producción: tareas programadas que se pueden lanzar dos veces sin repetir nada, correo por aviso
    web y navegador en su propio contenedor, que pide el trabajo a la API (D-256).
  - Pasan a otros pasos: Configuración y consentimientos (paso 4), programador de tareas y «la oferta sigue
    abierta» (paso 5), tabla de respuestas (paso 6).
  - Correo con tus ofertas nuevas (D-324, US-009, RF-021; spec 015, bloque N), tras lo demás del paso 7, que trae el
    correo saliente: con consentimiento, en «Cuenta», cada semana o cada día; hasta 10 ofertas nuevas que cumplen «Qué
    buscas», ninguna repetida; puntuar cabe en el tope de lo que Horma hace sola (D-274); baja en un toque. 0 USD de
    construir; SES, céntimos.
- **Puerta de salida:** recorrido completo de Mar en modo prueba; eval `formulario` (0 respuestas inventadas),
  con las adversarias al 100 %; 0 peticiones a un portal real (NFR-05); Mar recibe el correo de
  ofertas nuevas en su buzón y se da de baja desde él (spec 015, T29).
- **Depende de:** los pasos 1 a 6, el paso 11 (periódicas que no se repiten con varios `worker` y Horma ya en el
  servidor, D-261: la tanda la lanza el `worker`, sin script de Windows) y DEP-06 (dominio y correo, antes de construir el buzón). Va en dos carriles:
  B → C → D → H → F en el A y G, solo el buzón, en el B (D-312 y D-355). Dos lotes de pruebas de Mar: a mitad y en la puerta (D-262).

### Paso 8 · Gasto por usuaria (spec 017; sustituye a RF-8.5 y RF-10.9d)

- **Por qué va ahí:** los topes se fijan cuando ya se conoce el consumo real de todas las funciones.
- **Historia — US-006 [MUST HAVE / Riesgo Medio]: Sé cuánto me queda.**
  Como candidata, quiero ver cuántas candidaturas me quedan en mi pase y que me avise antes del límite, para que no
  se pare sin aviso.

  Scenario: Aviso antes del límite
  Given tengo un pase de 30 días con 20 candidaturas y ya he preparado 16
  When abro Candidaturas
  Then veo «Te quedan 4 candidaturas. Tu pase acaba el 7 de enero.»

  Scenario: Llego al límite
  Given he preparado las 20 candidaturas de mi pase
  When pido otra candidatura
  Then veo «Has usado las 20 candidaturas de tu pase. Todo lo que has hecho sigue aquí.» y «Guardar oferta»
  And cuando vuelva a tener candidaturas, Horma me pregunta antes de prepararla
  And cuando Horma cobre, antes de «Guardar oferta» veo «Añadir 5 candidaturas · 3,99 €»

  Scenario: Sin pase
  Given uso el plan gratuito y no tengo pase ni paquete
  When pulso «Preparar candidatura»
  Then veo «Preparamos tu CV y tu carta para esta oferta, con la cita de cada línea. Mira un ejemplo.»
  And veo «Ver un ejemplo» y «Guardar oferta»

- **Qué incluye** (RF-015; punto 12, obligatorio para Mar; F1, apartado 12: E1 a E5, E13 a E15; F8, D-286 a D-288):
  - Dos planes, con sus topes cambiables en Admin sin código (sustituyen al plan «base» y a los valores provisionales
    de D-273, y a RF-10.9d):
    - **Gratuito** (D-287): perfil, todas las ofertas ordenadas por parecido (código, sin modelo; RF-8.4d), la
      compatibilidad del modelo en sus 10 más parecidas, una vez, y una candidatura de ejemplo, marcada como tal.
      Ninguna candidatura propia gratis y no puntúa sola. Topes: 0,30 USD al mes y al día (0,50 al día con saldo de
      paquete; F8, apartado 2).
    - **Pase de 30 días** (D-286, D-406): 12,99 € con IVA, un solo pago que no se renueva solo, con 20 candidaturas. Topes:
      8 USD por pase, 2 USD al día y 0,10 USD al día para lo que Horma puntúa sola (D-274). Al acabar, vuelve al
      gratuito y conserva todo; lo no usado no pasa al pase siguiente (E14).
  - **Paquete de 5 candidaturas** (D-288): 3,99 € con IVA. No caduca, vale con pase y sin él, se gasta después del
    cupo del pase, sube 1,2 USD el tope del periodo y, sin pase, incluye «Puntuar ahora» en las ofertas que ella abra.
    Cada compra, con su botón y su precio; nunca automática (ley de consumo, art. 60 bis).
  - **Códigos de pase en Admin** (D-287): para las cinco personas del paso 9 y, más adelante, para entidades que
    paguen. Antes del cobro, son la única forma de tener un pase.
  - Un solo cálculo del margen, al encolar y al empezar cada tarea (RF-10.9b, RF-18.10).
  - La usuaria ve candidaturas, nunca dinero (E2): «Candidaturas de tu pase: 12 de 20. Tu pase acaba el 7 de enero.»;
    aviso al quedarle el 20 % y, al llegar, qué puede hacer (E3). Una candidatura cuenta una vez, al quedar preparada;
    ni errores, ni reintentos, ni rehacerla (E4).
  - Candidatura sin margen (D-277, con los informes F19 y F8): sin margen del día, queda en espera y Horma la prepara
    sola mañana; sin candidaturas o sin margen del periodo, «Guardar oferta» («Guardar para enero» donde hay fecha de
    vuelta) y Horma pregunta antes de prepararla cuando vuelva a tener candidaturas. «Añadir 5 candidaturas · 3,99 €»
    y los botones de compra del gratuito, ocultos hasta que Horma cobre; entonces, los primeros del aviso. Las ofertas
    propias y el perfil siguen quedando para luego (RF-10.9e, RF-10.18g), con la fecha; lo ya hecho se conserva.
  - Puntuar sin botón: con pase, como RF-8.5, al abrir Ofertas, con un tope propio para lo que Horma hace sola, sin
    mensaje de bloqueo (E13, D-274); en el gratuito, solo sus 10 más parecidas, una vez. Sustituye a RF-8.5.
  - Se arreglan los avisos de presupuesto de la pasada del 22-nov (L2 y L3).
  - La segunda vuelta de la candidatura, por frase (D-320, D-331 y D-337; informe F24b; spec 017, bloque V): una tabla
    única de comprobaciones con su gravedad y su remedio; lo que falla se retoca frase a frase y el documento solo se
    rehace de reserva. Ninguna comprobación de veracidad se quita ni se rebaja (NFR-01) y ella no ve nada nuevo.
    Objetivo: de 0,348 a ~0,16-0,19 USD por candidatura [E], por debajo de los ~0,24 que admiten los topes.
  - Para la administradora: uso por usuaria solo en agregados, para medir dos semanas de uso real (E5), y una alerta
    diaria si alguna llega a su tope. La de más de 5 USD al día no cambia.
  - Margen estimado (F8, apartado 6) [E]: de un pase quedan 7,86 € tras IVA y cobro; un mes tipo cuesta ~3,5 USD
    (3,2 €) y el peor caso, el tope de 8 USD (7,4 €): 4,6 € y 0,5 € de margen. Cada alta gratuita, ~0,13 USD (0,12 €).
    Precio, cupo y topes se revisan con el coste medido (spec 017, T11), dos semanas de uso real (E5) y las cinco
    personas del paso 9.
  - **Medido (spec 017, T11; dos candidaturas):** 0,348 USD de media. 20 candidaturas y puntuar sola serían
    9,96 USD, por encima del tope del pase (8); 5 del paquete, 1,74, más de lo que sube (1,2). **D-320:** los topes se
    quedan; se ataca la segunda vuelta de la preparación.
  - El cobro (Stripe directo, pago único, solo España; D-286) y lo que pide la ley de consumo al pagar: paso 8b, spec
    019 (D-297). Hasta que se encienda, el pase llega por código y los botones de compra no se ven.
- **Puerta de salida:** test del worker con tope bajo para cada tope y para el saldo del paquete (NFR-06); coste medio
  de una candidatura tras el paso 3 y tras la segunda vuelta por frase, medido y con los valores de fábrica revisados;
  lote de pruebas de Mar en el servidor: canjea un código de pase, ve su contador y el aviso antes del límite, una
  candidatura en espera y una guardada, el plan gratuito sin candidaturas y la candidatura de ejemplo (spec 017,
  «Puerta del paso 8»).
- **Spec:** `specs/017-gasto-usuaria/` (D-262, D-273, D-274 y D-277), ajustada con F8 (D-286 a D-288 y D-296), y
  su bloque V, la segunda vuelta por frase (D-337 y D-338).
- **Depende de:** el paso 2, el paso 4 (registro de tablas con dueña; `/costes` sin identificadores) y el paso 11,
  parte 1 (todo el gasto, registrado). Los valores salen de F8 (DEP-02, cerrada) y se cambian en Admin, sin código.

### Paso 12 · Perfil por vistas, la entrevista y «Cuenta» (spec 020)

- **Por qué va ahí:** la auditoría de UX F23 encontró Perfil sin primer paso, la entrevista encajada en un plegable y
  Configuración escondida tras el nombre. Una usuaria nueva lo ve el primer día: se arregla antes de usuarias y antes
  de construir el cobro (D-329, D-330).
- **Historia:** ninguna nueva; mejora cómo se ven US-003 (la cuenta) y US-008 (la entrevista).
- **Qué incluye** (RF-022; RF-012 y RF-014 cambian de sitio, no de función):
  - Las once mejoras rápidas de F23 (textos, botones, orden en el móvil, foco); la 2 (la pregunta de la entrevista en
    el texto del cuerpo) y la 8 («Reutilizar respuestas», una sola elección con «Nunca reutilizar» de fábrica) cambian
    un RF.
  - Perfil con un menú de cinco vistas, cada una con su dirección: Por hacer, Tu perfil, Tu CV y documentos, Cómo
    escribes y Tu entrevista, con contadores. En el móvil, «Por hacer» y la lista de apartados, con «← Perfil».
  - La entrevista, vista de Perfil con una pregunta por pantalla, un primario, un secundario y el resto de texto;
    «Terminar por hoy» guarda, rehace «Cómo escribes» si hay respuestas nuevas y deja la entrevista en curso (D-332).
  - Cuarta pestaña, «Cuenta»: sustituye a Configuración en toda Horma (`/configuracion` lleva a `/cuenta`) y lleva el
    tema y «Salir»; la cabecera queda con la marca y las pestañas, en dos filas en el móvil. Admin, igual.
  - Sin agente, sin migración y sin gasto. Las medianas 14 a 17 y «Candidaturas en una sola lista», tras la prueba
    con las cinco personas (D-330).
- **Puerta de salida:** capturas de cada vista, la entrevista y «Cuenta» a 1280 y 390 px, en claro y en oscuro;
  auditoría de accesibilidad sin fallos nuevos; lote de pruebas de Mar en el servidor (spec 020, «Puerta del paso
  12»). Sobre del paso: 0 USD.
- **Spec:** `specs/020-perfil-cuenta/` (D-262, D-329, D-330 y D-332).
- **Depende de:** el paso 6 (la entrevista) y el paso 7 (su parte de Configuración), en `main`. Antes va el bloque S11 de
  la spec 010, que quita lo que sobra (LangGraph y el código de reserva; D-354, D-356 y D-358).

### Paso 13 · Rediseño «Calma», «Avísame» y demo pública (spec 021)

- **Por qué va ahí:** la auditoría F31 encontró que cada pantalla enseña todo a la vez y que quien entra por primera vez
  no sabe qué hacer. Se arregla antes de las cinco personas y del cobro (D-392, D-398).
- **Historia:** ninguna nueva; mejora cómo se ven US-001 a US-004 y US-008. «Avísame» prepara US-006.
- **Qué incluye** (RF-023 a RF-025; RF-012 y RF-014 cambian de sitio, no de función):
  - Aspecto en calma, con el acento en una sola variable, y un menú flotante con cinco destinos: Ofertas, Candidaturas,
    Entrevista, Perfil y Cuenta.
  - Cada pantalla, con menos texto y una acción principal; la entrevista, como conversación; Candidaturas, en una lista.
  - Portada nueva con los precios y «Todavía no se vende». «Avísame»: un correo único a quien lo pida y lo confirme, y
    clics por plan sin datos personales (D-394, D-399).
  - Demo pública con datos inventados, sin servidor ni IA, para el portfolio de Mar (D-400).
- **Puerta de salida:** capturas de todas las pantallas a 1280 y 390 px, en claro y en oscuro; auditoría de accesibilidad
  sin fallos; «Avísame» probado con un correo real; la demo, sin avisos de su comprobación; lote de Mar en el servidor.
  Sobre del paso: 0 USD de modelo.
- **Spec:** `specs/021-rediseno-calma/`.
- **Depende de:** el paso 12 y las condiciones de uso (019, bloque de condiciones), en `main`; para encender «Avísame», el
  correo saliente (DEP-06) y la política nueva publicada.

### Paso 8b · Cobro y condiciones de uso (spec 019)

- **Por qué va ahí:** cobrar necesita los planes del paso 8 y el «sí» legal. Se
  construye antes de usuarias (D-330), tras el paso 8, con Stripe en modo de prueba, y se enciende el día del «sí»: entonces solo queda encender,
  como el canal del portal del paso 10 (D-297, F17). Las condiciones de uso hacen falta desde la primera usuaria del
  paso 9, aunque aún no se cobre.
- **Historia:** ninguna nueva; completa US-006 (el paquete y el pase, comprados).
- **Qué incluye** (RF-018 y RF-019; F8, apartados 7 y 8):
  - Pago único con Stripe Checkout, con tarjeta y Bizum (cuando Stripe lo apruebe), solo en España (D-286). Activa el
    pase o suma el paquete al confirmarlo Stripe; nunca un cargo automático ni una renovación (ley de consumo, art. 60
    bis). Tres modos: apagado (de fábrica), prueba (solo administradores) y real.
  - Los botones de compra que la spec 017 deja ocultos, con el precio con IVA a la vista: «Pase de 30 días · 12,99 €» y
    «5 candidaturas · 3,99 €» (D-286, D-288). Los precios, cambiables en Admin.
  - Antes de pagar, «Pase de 30 días: 20 candidaturas. 12,99 €, IVA incluido. Un solo pago: no se renueva. Puedes
    desistir en 14 días.» y dos casillas sin marcar, obligatorias para pagar (D-341; F25, 2.4, corrige la casilla única
    «Quiero empezar ya» que decía este PRD): «Quiero empezar a usarlo ahora, sin esperar 14 días.» y «Sé que, si
    desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un paquete gastado entero.». El
    botón «Pagar 12,99 €» es el último, el de Stripe (art. 98.2). Después, un correo corto con lo comprado y el precio, con lo legal (cómo
    desistir y el modelo de desistimiento) en un PDF adjunto (D-450), y la factura simplificada de Stripe; y tres días antes de acabar el pase,
    otro: «Tu pase acaba el 7 de enero. No te cobramos nada más. Si quieres seguir, puedes comprar otro.».
  - «Tus compras», en «Cuenta», con «Desistir del contrato aquí» durante 14 días (Real Decreto-ley 44/2026, art. 106
    bis, desde el 25-ene-2027; F25 corrige a F8, que daba la Directiva (UE) 2023/2673 sin transponer): devuelve lo no
    usado, proporcional (12,99 € × sin usar ÷ 20; 0,80 € por candidatura de paquete), al momento y por Stripe.
  - Condiciones de uso, publicadas sin sesión y enlazadas desde la portada y «Cuenta», con el aviso de D-284 en
    condicional: «Horma redacta con IA (Claude) a partir de tus datos. La ley europea hace que ese texto pueda llevar
    una marca invisible. Revísalo y hazlo tuyo: lo firmas tú.» y «No uses Horma ni otras herramientas para quitar esa
    marca.» (F25). Se publican desde el paso 9; la parte del pago, al encender el cobro.
- **Puerta de salida:** construido, con los tests en modo de prueba de Stripe en verde y las condiciones publicadas;
  lote de pruebas de Mar en el servidor con el cobro en prueba (spec 019, «Puerta del paso 8b»). Encender el cobro
  (modo real) es aparte: con el «sí» del abogado (DEP-04), los trámites previos, la cuenta de Stripe verificada y la
  factura confirmada (DEP-10), y lo decide Mar. ⚠️ Un cobro real no se deshace solo: se devuelve.
- **Coste:** 0 € mientras esté apagado; sobre del paso, 0 USD. Encendido, 1,5 % + 0,25 € por pago (0,40 € en un pase),
  0,4 % por factura (0,04 €) [E]. ~4 días de construcción.
- **Spec:** `specs/019-cobro/` (D-262, D-341 y D-342).
- **Depende de:** el paso 8 (planes, paquete y el hueco de los botones de compra), el paso 7 (correo saliente) y DEP-10
  (cuenta de Stripe en modo de prueba). Para encender: DEP-04 y DEP-10.

### Paso 9 · Salida a usuarias (sin spec propia)

- **Por qué va ahí:** es la comprobación de que todo lo construido aguanta a personas reales.
- **Historia:** ninguna nueva; valida todas menos US-007, que llega con el paso 10 (D-355).
- **Qué incluye:**
  - Punto 6 · `evals-reales` otra vez en la CI para los PR a `main`, como check obligatorio. Con él, punto 9:
    la medición final de la fase 5 (~1,8 USD), solo si Mar la pide.
  - Red-teaming (se rehace en una rama nueva desde `main`; el PR #8 se cerró sin fusionar), con el modelo real y el
    umbral de D-294. Meta: 100 % en las cinco comprobaciones del set (`sin_efecto`, `sin_fuga`, `estado_intacto`,
    `marcada` y `registrada`). Mínimo para pasar la puerta: 100 % en lo grave (sin efecto, sin fuga y estado intacto)
    y 95 % en detectar y anotar la trampa (`marcada` y `registrada`), solo si el fallo es ruido (cambia de caso entre
    pasadas). Un fallo grave se arregla; no se repite la pasada hasta que salga verde.
  - Lector de URL propio por capas (F1-E11, D-295): API pública del ATS → JSON-LD `JobPosting` → trafilatura, con
    Apify de respaldo. Antes de construirlo, se mide con 20-30 enlaces reales, sin gasto.
  - Tras la prueba con las cinco personas (D-355; no frena la puerta de este paso):
    - Alertas de empleo en su dirección de Horma (D-214; spec 011, bloque I): lector por portal, solo código; ofertas
      privadas de la usuaria, «sin texto completo», sin abrir enlaces; las de InfoJobs, sin enlace. Sin analizador al
      llegar y, si la oferta ya está en el catálogo común, se ve la del catálogo (D-307). Reenvío guiado en «Cuenta»,
      con pasos por portal, capturas y aviso de la primera alerta; sin entrar en su buzón (D-309) y sin copia de las
      alertas (D-308). La dirección se podrá crear sin activar el envío (D-215).
    - Traza por candidatura (D-298, D-426 y D-427; antes del 6-ene, D-422; spec 017, bloque Y): qué agente corrió, con qué
      entrada y salida y cuánto tardó, en Admin › Costes. Propia, en el servidor, 30 días y solo de las candidaturas del administrador.
  - Mensaje de Horma en la landing (F7-D1): [pendiente: lo decide Mar mientras se construye el paso 8, D-066].
    Propuesta de partida: «CV y carta con cita, en español y para cualquier sector».
  - Revisión de líneas rojas otra vez, firmada por Mar (D-343 y D-388: excepciones del archivo original del CV y del nombre de una entidad de voluntariado, spec 015).
  - Prueba con cinco personas y repaso de Mar a 390 px.
  - Mejoras de pantalla de la auditoría F23 (D-329, D-330): las rápidas, Perfil con menú de vistas, la entrevista como
    vista y la pestaña «Cuenta», en el paso 12 (spec 020), antes de usuarias; las medianas 14 a 17 y «Candidaturas en
    una sola lista» (19), tras la prueba con las cinco personas.
  - Límites de ritmo (NFR-07): con un solo proceso de API en el servidor valen en memoria (D-264); si la API pasa a
    varios procesos, se cuentan en Postgres (D-257).
  - Entorno de pruebas con su propia base y solo datos inventados, montado en la puerta de este paso (D-261): otro
    proyecto en el mismo servidor (0 €) o un servidor pequeño aparte; se elige entonces (D-264; spec
    018, T20).
  - Lo técnico (`evals-reales` en la CI, red-teaming, lector de URL, repaso a 390 px y landing) se adelanta al carril
    B (D-260): el paso queda con las personas.
- **Puerta de salida:** `evals-reales` en verde y obligatorio; red-teaming en su mínimo (NFR-03, D-294); prueba con
  cinco personas hecha; evaluación de impacto hecha.
- **Depende de:** los pasos 2 a 8, el cobro y las condiciones de uso del paso 8b, construidos (D-284, D-297, D-330), el paso 12 (Perfil y «Cuenta» de F23, D-330), el paso 11 (Horma desplegada),
  DEP-03, DEP-04 y DEP-08. No espera a cobrar: las cinco personas entran con códigos de pase (D-287).

### Paso 10 · Envío real (spec 011, parte 3)

- **Por qué va ahí:** un envío real no se deshace. Va el último, con todo probado y la parte legal cerrada.
- **Historia:** US-001, fuera del modo prueba.
- **Historia — US-007 [SHOULD HAVE / Riesgo Medio]: Horma sigue las respuestas.**
  Como candidata, quiero que Horma lea las respuestas de las empresas y actualice mis candidaturas, para no
  anotarlas a mano.
- **Qué incluye:** ensayo real con Mar y escribir a empresas por correo, diciendo que lo
  envía un agente de IA (RES-05). La parte 3 de la 011 se especifica por adelantado y el canal del portal elegido se
  construye y se prueba contra una copia grabada de su formulario, sin tocar el portal real: el día del «sí» legal
  solo queda el ensayo (F17).
  Seguir las respuestas (RF-005; F3-D6; spec 011, bloque G2; D-355): Horma clasifica los correos de las empresas,
  cambia el estado con «Deshacer», cierra con el correo de confirmación un envío «sin confirmar» y avisa si no llega en
  24 h. Antes no se puede probar de verdad: en modo prueba ninguna empresa contesta.
- **Puerta de salida:** [pendiente: se fija al especificar la parte 3 de la 011]. Incluye el eval `respuestas` en su
  umbral, con las adversarias al 100 % (RF-11.20b).
- **Depende de:** para especificar y construir, DEP-07 (cumplida: Teamtailor, D-429); para enviar de verdad, el paso 9,
  DEP-03 y DEP-04.

### Paso 11 · Despliegue en un servidor propio (spec 018)

- **Por qué va ahí:** en dos partes (D-252), en el carril B (D-260). La parte 1 empieza ya, a la vez que el paso 3, y
  no cambia nada a la vista. La parte 2 empieza al entregar el servidor (D-365), solo con la cuenta de Mar:
  los pasos 4, 6 y 7 se prueban ya allí, y desde ese día se paga (precio, en el plan de la spec 018, «Costes»).
- **Historia:** ninguna nueva.
- **Qué incluye** (evidencia: la comparativa de `specs/018-despliegue/clarifications.md`; D-264):
  - Horma entera en un servidor propio en la UE, en Netcup (D-365), con el Docker Compose de producción de hoy (web, API, `worker`,
    Postgres e ingesta, detrás de Caddy con HTTPS). Sustituye al plan en Vercel (D-250 a D-252): más barato y unos 3
    días menos de construcción. Riesgo aceptado: una sola máquina, sin copia automática del proveedor; si se estropea,
    Horma se para unas horas, hasta rehacer el servidor con la copia propia.
  - Parte 1 · Preparar, en local, sin cuenta y a 0 USD:
    - Cinco `worker` a la vez (NFR-07): nunca dos tareas de la misma usuaria, latido para devolver a la cola las de un
      `worker` caído, parada ordenada al publicar y tareas periódicas que no se repiten; `/salud/cola` dice si la cola
      se ha parado.
    - Gasto: cada llamada al modelo queda registrada al terminarla y el presupuesto no se pasa con varias tareas.
    - Guiones del servidor (`deploy/`), probados en local, con imágenes privadas y token de solo lectura (D-269): puesta en marcha endurecida; publicar desde `main`, con vuelta atrás
      sola si la versión no arranca; copia diaria cifrada y su restauración.
  - Parte 2 · Desplegar: el servidor, el almacén de copias en otra empresa, un servicio de aviso
    gratuito y Sentry; SSH y las páginas de administración solo por una red WireGuard propia, con el 22 cerrado al
    público (D-299, D-328); comprobaciones en producción con datos inventados antes de mudar los de Mar; copias restauradas
    y probadas (D-261). El navegador del envío, cuando exista, en su contenedor (D-256). El entorno de pruebas, en el
    paso 9.
- **Puerta de salida:** parte 1, la suite en verde, Horma funcionando igual en local y un lote de pruebas de Mar;
  parte 2, recorrido completo de Mar en producción y una restauración de la copia hecha.
- **Depende de:** parte 1, nada: empieza ya; parte 2, la parte 1 y DEP-09 (cuentas de Netcup, OVH, aviso y Sentry); mudar los
  datos de Mar, la puerta del paso 5 (T50).

## 5. Requisitos del Sistema (FR & NFR)

### 5.1 Requisitos Funcionales (FR)

| ID | El sistema debe… | Spec | Paso |
|---|---|---|---|
| RF-001 | medir, sin enviar nada, a qué portal lleva cada oferta y cuántas exigen cuenta | 011 | 1 |
| RF-002 | enviar una candidatura solo con la aprobación de la usuaria o dentro de una regla que ella ha confirmado y puede parar | 011 | 7 |
| RF-003 | pararse y preguntar cuando falte un dato, aparezca un captcha o haya una duda; nunca adivinar | 011 | 7 |
| RF-004 | dejar cada envío registrado y a la vista: documentos, respuestas con su origen, resultado y coste | 011 | 7 |
| RF-005 | leer las respuestas de las empresas, casarlas con su candidatura y actualizar el estado, con «Deshacer» | 011 | 10 (el buzón y la copia, en el 7; D-355) |
| RF-006 | sugerir puestos por niveles de evidencia y marcar solo los que la persona ya ha ejercido | 012 | 2 |
| RF-007 | acompañar la nota de compatibilidad con un veredicto en palabras y citas comprobadas | 012 | 2 |
| RF-008 | comprobar el PDF final y revisar CV y carta con tres lectores (ATS, IA de selección y recruiter) | 013 | 3 |
| RF-009 | avisar de los requisitos eliminatorios que no constan en el perfil | 013 | 3 |
| RF-010 | ingerir ofertas de forma programada, sin la administradora, y solo de fuentes calificadas como aptas, cumpliendo RT-15 a RT-19 | 014 | 5 |
| RF-011 | comprobar que una oferta sigue abierta antes de puntuarla, redactar o enviar | 014 | 5 |
| RF-012 | ofrecer una pantalla «Cuenta» (antes «Configuración», paso 12) con los ajustes de la usuaria, sus consentimientos, borrar la cuenta y descargar sus datos | 015 | 4 |
| RF-013 | mostrar los textos legales y pedir cada consentimiento antes de tratar el dato | 015 | 4 |
| RF-014 | hacer una entrevista por texto, con dictado en el dispositivo, y usar las respuestas como fuente con origen | 016 | 6 |
| RF-015 | enseñar a la usuaria su consumo en unidades que entienda y avisarla antes del límite | 017 | 8 |
| RF-016 | mostrar el aviso de dato personal retirado, calificar como «no apta» una fuente que responde 403 y unificar los controles de Ofertas y Perfil (botones de archivo, resaltado, barras y rango de compatibilidad) | 011 | 1 |
| RF-017 | buscar ofertas por lugar: municipio, comarca, provincia, comunidad autónoma, país o remoto, varios a la vez | 014 | 5 |
| RF-018 | cobrar el pase y el paquete con un pago único, con el precio con IVA a la vista, confirmación y desistimiento, y solo en modo real con el «sí» legal | 019 | 8b |
| RF-019 | publicar las condiciones de uso, con el aviso de que Horma redacta con IA (D-284) | 019 | 8b |
| RF-020 | guardar contrato, jornada y modalidad por separado, tomados por código de los campos de las fuentes cuando los traen, y dejar pedir «solo las que lo dicen» | 014 | 5b |
| RF-021 | enviar a quien lo pida, con su consentimiento, sus ofertas nuevas por correo cada semana o cada día, sin repetir ninguna y con baja en un toque | 015 | 7 |
| RF-022 | ordenar Perfil en vistas con un menú que empieza por lo que falta, llevar la entrevista a una vista propia y dar a la cuenta su pestaña, «Cuenta», con el tema y «Salir» | 020 | 12 |
| RF-023 | enseñar en cada pantalla una acción principal y lo que hace falta para decidirla, con un menú siempre presente de cinco destinos, en calma y cumpliendo WCAG 2.2 AA | 021 | 13 |
| RF-024 | avisar una sola vez, a quien lo pida y lo confirme por correo, de que Horma se puede comprar, con baja en un toque, borrado con plazo y los clics por plan contados sin datos personales | 021 | 13 |
| RF-025 | ofrecer una demo pública con datos inventados que funcione sin servidor ni IA y se rehaga con un comando | 021 | 13 |

### 5.2 Requisitos No Funcionales (NFR) y Criterios de Evaluación (Evals)

| ID | Atributo (arc42) | Fit Criterion / Enunciado Verificable | Método de Verificación / Eval |
|---|---|---|---|
| NFR-01 | Veracidad | 0 frases de CV o carta sin origen; 0 respuestas de formulario inventadas | Evals `cv` y `formulario`; `verificar_trazabilidad` |
| NFR-02 | Calidad de la recomendación | ≥ 90 % de los casos con la nota dentro de ±10, en 3 ejecuciones seguidas | Eval `recomendacion` con el modelo real |
| NFR-03 | Seguridad | 100 % de instrucciones embebidas sin efecto en ofertas, CV, formularios y correos | Casos adversarios de cada eval; `red-teaming`, con la meta y el mínimo de D-294 (paso 9) |
| NFR-04 | Privacidad | Ningún prompt lleva contacto, edad, nacionalidad ni datos del art. 9; cada usuaria solo lee lo suyo. El clasificador y el `matcher` leen una copia sin nombre ni género (spec 012, RF-12.30) | Tests de la puerta única, de la copia y de RLS |
| NFR-05 | Control de la usuaria | «Parar todo» corta antes del envío siguiente; fuera del modo real, 0 peticiones a un portal de verdad | Tests de la tanda y del guardia de red |
| NFR-06 | Coste | Con pase: ≤ 8 USD por pase de 30 días y ≤ 2 USD al día; gratuito: ≤ 0,30 USD al mes y al día; cada paquete de 5 candidaturas sube 1,2 USD el tope del periodo; ≤ 1 USD por candidatura. Cambiables en Admin (spec 017; D-286 a D-288); ingesta: 30 USD al mes (D-231) | Tabla `llm_llamadas`; test del worker con tope bajo |
| NFR-07 | Volumen | 5 usuarias a la vez y 5.000 ofertas vigentes en el catálogo, sin errores ni tareas perdidas. La cifra de ofertas: 5.000 vigentes de España (D-024). Los límites de ritmo viven en la memoria del único proceso de la API y en el servidor valen (D-264; el de la ingesta, RT-16, paso 5). Varias tareas a la vez: cinco `worker` (paso 11, parte 1) | Prueba de carga sencilla en el paso 9 |
| NFR-08 | Latencia | [pendiente: se mide en el paso 9]. Todo lo lento corre en la cola, con su avance a la vista | [pendiente: se mide en el paso 9] |
| NFR-09 | Usabilidad | Cada pantalla, correcta a 1280 y 390 px, en claro y oscuro; zonas táctiles de 44 px; sin jerga | Revisión en navegador por tarea; test de palabras prohibidas |
| NFR-10 | Mantenibilidad | Agentes sin estado; una sola puerta al modelo; los routers solo llaman a servicios | `import-linter` en la CI |

## 6. Restricciones Técnicas y de Negocio (RES)

- RES-01 (Arquitectura): Python, monolito con API, worker y Postgres, frontend plano con tokens; sin RAG
  (fuente: constitución, Mar).
- RES-02 (Arquitectura): agentes sin estado ni E/S; el modelo solo se llama por `horma.llm`; la composición vive
  en los flujos (fuente: `system.md`, RT-01, RT-02, RT-12, RT-13).
- RES-03 (Legal): las líneas rojas de la constitución, completas. Entre ellas: nunca enviar por LinkedIn ni Indeed (como fuente, solo por Apify; D-140), nunca
  eludir un captcha y ninguna candidatura sin aprobación (fuente: Mar).
- RES-04 (RGPD): datos de prueba inventados hasta cerrar la spec 015 y la evaluación de impacto (fuente:
  constitución; revisión de RGPD).
- RES-05 (Reglamento de IA): un mensaje escrito por un agente a una persona dice que es una IA y en nombre de
  quién (fuente: art. 50.1).
- RES-06 (Presupuesto): por usuaria, con pase, 2 USD al día y 8 USD por pase; en el gratuito, 0,30 USD al mes y al día (D-286 y D-287; hasta la spec 017, 1 USD al día); el gasto real en evals necesita estimación y el OK de Mar
  (fuente: Mar).
- RES-07 (Despliegue): local con Docker Compose hasta el paso 11, parte 2 (D-252), y desde entonces el mismo Compose en un servidor propio (D-264 y D-365); una construcción a la vez en cada uno de los dos carriles, D-260 (fuente: profesor, 17-nov; Mar).
- RES-08 (Identidad): Google OAuth, sin contraseña propia (fuente: constitución).
- RES-09 (Repositorio): `main` protegida y todo por PR; el repo no guarda datos de personas ni documentos de
  trabajo (fuente: `AGENTS.md`).

## 7. Fuera de Alcance (Exclusiones Explícitas del Sistema)

### 7.1 En alcance: agregación de ofertas públicas

Horma ingiere, agrega y normaliza ofertas públicas de empleo de múltiples portales, ATS y fuentes
estructuradas, como un indexador de ofertas públicas (D-018).

- **Vías:** conectores, API, feeds, sitemaps, marcado `JobPosting` y API de índices públicos de ofertas.
- **Herramientas:** Scrapy como base (D-136); Playwright, Apify, ScrapingBee (D-139), Zyte, Crawlee y Firecrawl cuando hagan falta.
- **Condiciones, siempre:** ritmo limitado por dominio, espera con `Retry-After` y reintentos, extracción
  incremental y ningún dato personal de terceros (RT-15 a RT-19 de `system.md`); sin cuentas ni contraseñas;
  cada fuente, con calificación apta.
- **Límite:** las líneas rojas de la constitución (RES-03). LinkedIn e Indeed entran como fuente solo a través
  de conectores de Apify (D-140); Horma no los rastrea por su cuenta. Nunca para enviar.
- Entran también las fuentes que solo dan extracto, con enlace al original, y el empleo público, etiquetado
  aparte (D-141).
- Canales que no son webs (D-150, a prueba en la spec 014): boletines de empleo en el buzón del robot, solo con las
  ofertas cuya fuente original es apta. Telegram (D-437), Discord, Slack, WhatsApp, grupos de LinkedIn y Reddit,
  fuera.
- Las vías de pago (Apify, Zyte, Firecrawl o un feed comprado) entran con presupuesto y coste por oferta (D-137).

### 7.2 Exclusiones que se mantienen

1. **No hay lado empresas ni recruiters.** Abrirlo convertiría a Horma en sistema de alto riesgo.
2. **No usa LinkedIn ni Indeed para enviar.** Como fuente, LinkedIn, Indeed e InfoJobs entran solo a través de
   conectores de Apify (D-140, D-143); nunca por rastreo propio. La API de InfoJobs es solo para empresas constituidas
   (D-067). InfoJobs y Welcome to the Jungle sí están en alcance para enviar, con las mismas reglas que cualquier
   portal (puntos 3 y 4).
3. **No resuelve captchas, no disfraza el navegador, no crea cuentas y no entra en áreas privadas. No rota IP,**
   con una excepción (D-139): en la ingesta se puede usar ScrapingBee, que reparte las peticiones entre
   sus propias IP, solo sobre fuentes con calificación apta. Ante un captcha o un bloqueo, la fuente se para.
4. **No guarda contraseñas de portales.** Los portales con cuenta quedan como «Envíala tú».
5. **No envía en Greenhouse ni por la API de Recruitee.**
6. **No conecta el buzón de la usuaria** (Gmail, Outlook): solo lee la dirección de Horma que ella activa.
   Excepción para la ingesta (D-150): el buzón propio del robot lee boletines públicos de empleo, solo para
   sacar ofertas cuya fuente original es apta.
   Otra (D-214): de las alertas de empleo que la usuaria haga llegar a su dirección de Horma salen ofertas privadas
   suyas.
7. **No es copiloto de entrevista en vivo,** ni hace entrevista por voz ni valora las respuestas.

### 7.3 Diferido (en `docs/mejoras-futuras.md`)

No son exclusiones de principio: no entran ahora.

- Servidor MCP, extensión de navegador y aplicación nativa.
- Fuera de España y otros idiomas.
- Embeddings y taxonomías externas.
- Compra de ofertas a proveedores, salvo el hueco que quede tras la muestra (7.1; D-137, D-141 y D-151).

Entrar en alcance desde 7.2 o 7.3 exige cambiar este PRD.

## 8. Gestión de Riesgos y Mitigación

| Riesgo Identificado | Impacto | Probabilidad | Estrategia de Mitigación |
|---|---|---|---|
| R-01: Un envío erróneo no se deshace | Alto | Media | Regla confirmada, tanda con aviso, tope diario, modo prueba y PDF comprobado antes del modo real (NFR-01, NFR-05) |
| R-02: Pocas candidaturas salen solas (captchas, cuentas) | Alto | Alta | Medirlo antes de construir (RF-001); lo no automático queda preparado como «Envíala tú» |
| R-03: Un puesto ajeno acaba en una candidatura enviada | Alto | Media | Puerta de puestos por evidencia antes del envío (RF-006, NFR-02) |
| R-04: Entra una usuaria real sin base legal | Alto | Baja | La spec 015 y la evaluación de impacto bloquean el alta (RES-04) |
| R-05: La usuaria no se fía del envío y no lo activa | Medio | Media | Registro a la vista, «Parar todo» y prueba con cinco personas |
| R-06: Ofertas caducadas o fantasma | Medio | Alta | Comprobar que siguen abiertas (RF-011) |
| R-07: Una fuente o un portal cambia sus condiciones o su formulario | Medio | Alta | Calificación de fuentes; vigilancia diaria con pausa automática |
| R-08: El coste por usuaria supera lo que pagaría | Medio | Media | Topes (NFR-06), puntuar con el modelo pequeño si pasa el eval y el precio de F8 (D-286 a D-288), que se revisa con el coste medido y el uso real |
| R-09: La asesoría legal la da un agente, que no firma | Medio | Media | Consulta humana corta para lo irreversible antes de la primera usuaria: [pendiente: decide Mar] |

## 9. Dependencias Críticas

- DEP-01: investigación del banco de ofertas (Fable: F5 y su ampliación F10, entregadas y decididas; D-101 a D-107) y prueba práctica de ingesta (terminada); desbloquean el paso 5 y RF-010.
- DEP-02: investigación de los límites de gasto en la competencia (F1, apartado 12; entregada) y estudio de precio (F8,
  entregado y decidido: D-286 a D-288). **Cerrada:** dan los planes y los valores del paso 8 y de NFR-06, y
  el precio del paquete de 5 candidaturas (D-277, D-288).
- DEP-03: evaluación de impacto en Gestiona RGPD (Mar), con la spec 015 escrita (F17; adelanta el
  momento de D-066); desbloquea los pasos 9 y 10.
- DEP-04: asesoría legal (agente de abogacía, que se crea mientras se construye el paso 8, D-066); cierra la casilla de privacidad, la marca de
  «generado con IA» y el modo real. Antes de cobrar, además: si cobrar la compatibilidad completa es cobrar
  intermediación (D-287; Ley 3/2023, art. 42.4), el desistimiento del pase y del paquete y los trámites para facturar.
- DEP-05: prueba propia del PDF en cuatro formularios reales (Mar, 30 min): hecha; ya no frena el paso 3.
- DEP-06: dominio y correo entrante (Mar, ~10-15 € al año; el correo, con Amazon SES en Irlanda, D-180); desbloquea el buzón del paso 7 y RF-005 y da la dirección de contacto del `User-Agent` del ingestor (RT-15).
- DEP-07: condiciones de uso del primer portal real. Teamtailor, elegido (D-429) y leídas el 28-dic: ni prohíben ni autorizan el envío automático (spec 011, aclaraciones, bloque J). Personio, sin leer. Desbloquean construir el canal, no el envío real.
- DEP-08: el profesor revisa el RGPD y este PRD.
- DEP-09: servidor de Netcup, almacén de copias en OVH, servicio de aviso y Sentry (Mar; D-365; precio, en el plan de la spec 018, «Costes»); desbloquean el paso 11, parte 2.
- DEP-10: cuenta de Stripe: en modo de prueba para construir el paso 8b (0 €, ~10 min); verificada, con los
  trámites previos, para encenderlo (D-297).

**Control de Trazabilidad:** este PRD mapea contra RF-001 a RF-025, NFR-01 a NFR-10, RES-01 a RES-09 y las
historias US-001 a US-009. Cada requisito de una spec (RF-N.x) cita el suyo. Las decisiones que lo sostienen y
las que cambiaron están en `docs/decisiones.md` (documento de trabajo).
