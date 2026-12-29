---
type: spec
title: ingesta-vigilancia — Spec funcional
description: Requisitos en notación EARS de la spec 014 (paso 5 del PRD) — ingesta programada que cumple RT-15 a RT-19, fuentes nuevas por tipo de web, embudo por código, vigencia, vigía diario y búsqueda por lugar. Firmada por Mar el 30-nov. Bloque I (paso 5b, D-324): contrato, jornada y modalidad desde los campos de las fuentes, por código, la jornada como dato propio y «Solo las que lo dicen»; añadido el 11-dic.
tags: [spec, ingesta, fuentes, ritmo, vigia, lugar]
status: active
sources: [./clarifications.md, ../prd.md, ../system.md, ../001-ofertas/spec.md, ../005-correcciones-profesor/spec.md]
generated: { at: 2026-11-30 }
verified: { by: human, at: 2026-11-30 }
stale_after: null
---

# ingesta-vigilancia — Especificación

**PRD:** US-005 · RF-010, RF-011, RF-017, RF-020 (bloque I, paso 5b; D-324) · NFR-04, NFR-06, NFR-07 · RES-03.

## Contexto
Hoy el catálogo tiene 30 ofertas vigentes de España (de 179). La prueba práctica (29-nov, fuera del repo, 0 USD)
reunió 11.233 sin duplicados, con topes de 200 fichas por web y 300 tablones por plataforma. El objetivo de Mar es el
máximo de ofertas; la puerta, 5.000 vigentes de España y 7 días seguidos sin intervención (D-024).

Dos bloques, en este orden: **A**, el ritmo y las buenas prácticas del ingestor (RT-15 a RT-19); **B**, el
programador, las fuentes nuevas, la vigencia, el vigía y la búsqueda por lugar. Las decisiones y los supuestos están
en [clarifications.md](./clarifications.md); las D-NNN, en `docs/decisiones.md` (documento de trabajo). Las líneas rojas de la
[constitución](../constitution.md) no cambian.

## Requisitos (EARS)

### A · Ritmo y buenas prácticas (RT-15 a RT-19)
- **RF-14.1** El ingestor DEBERÁ vivir en el paquete `horma/ingesta/` (sustituye a `horma/ingesta.py`), leer con
  Scrapy (D-136) y entregar cada oferta por `POST /ofertas` con la clave de alcance `ingesta`, sin credenciales de la
  base de datos. Cada fuente declara su `conector` (plataforma) y su `via` (D-138): `api`, `feed`, `sitemap`, `html`,
  `navegador`, `apify` o `extracto`.
- **RF-14.2** (RT-15) El ingestor DEBERÁ pedir solo fuentes activas con calificación apta, con el `User-Agent`
  `HormaBot/0.1 (robot@hormajobs.com)` en Scrapy, Playwright y cualquier petición propia (D-105 y D-381). Antes de pedir nada a
  un host, DEBERÁ leer su `robots.txt` y aplicar D-104: no apta si veta a agentes de IA o a todos los robots, o dice
  `ai-input=no`; un `robots.txt` con error 5xx cuenta como veto total. La excepción del dato abierto con licencia
  expresa (Lanbide, ECyL) solo vale si la fuente la declara, y cuenta como calificación apta. *(D-234)* El feed que un
  anunciante da con su «sí» (conector `feed_xml`) se pide aunque su `robots.txt` lo vete: solo esa URL exacta; su ruta
  no sale en el registro ni en los errores.
  *(D-177, D-228)* La calificación sigue los cuatro resultados de RF-1.7 (spec 001): no apta, a permiso, apta sin
  copiar o apta con texto completo.
- **RF-14.3** (RT-16) El ingestor DEBERÁ hacer una sola petición a la vez por dominio, con la pausa mínima de la fuente
  (1 s por defecto; el `Crawl-delay` si es mayor) y `AutoThrottle` activado. Los dominios distintos pueden ir a la vez,
  con un máximo global configurable. (D-246) En las fuentes con navegador, la pausa se cuenta desde la última petición
  al servidor de la fuente; una acción que no hace ninguna petición no espera.
- **RF-14.4** (RT-17) CUANDO una fuente responda 429 o 503, el ingestor DEBERÁ esperar lo que diga `Retry-After` o, si
  falta, reintentar con espera exponencial y aleatoria, tres veces como máximo; después, la ejecución queda en `error`.
  CUANDO responda 403, o una página 200 sea un captcha, un inicio de sesión o un esquema irreconocible, DEBERÁ parar
  esa fuente y dejarla «no apta» con el motivo, pendiente de revisión. Nunca cambia de identidad, IP ni proxy para
  seguir. *(D-235)* Una ficha que enseña la oferta (`JobPosting`) con una ventana de acceso encima no cuenta como
  inicio de sesión (solo en `feed_fichas`). (D-175) En una fuente con muchos tablones (Teamtailor, Personio), el veto de RF-14.2, el 403, el captcha o
  el inicio de sesión de un tablón DEBERÁN saltar solo ese tablón: no se vuelve a pedir, sus ofertas se retiran, los
  demás siguen y el panel dice cuántos se han saltado.
- **RF-14.5** (RT-18) El ingestor DEBERÁ respetar `cada_horas`, pedir el detalle solo de las ofertas nuevas o
  cambiadas (por `id_externo` y huella de contenido; `ETag` o `If-Modified-Since` donde el servidor los dé) y retomar
  una carga inicial cortada donde quedó.
- **RF-14.6** (RT-19) El ingestor DEBERÁ retirar los correos, teléfonos y nombres de personas de los campos y del
  texto libre antes de `POST /ofertas`: por patrones y por campos conocidos de cada fuente («Nombre del consultor» en
  Michael Page; los contactos de ECyL).
- **RF-14.7** Los tests de RT-15 a RT-19 DEBERÁN correr en la CI sin red, con transporte simulado, reloj falso y
  páginas guardadas como fixtures (inventadas con la estructura de cada web).

### B · Programador, pasadas y embudo
- **RF-14.8** CUANDO venza el intervalo `cada_horas` de una fuente activa, el programador DEBERÁ crear su ejecución
  sin la administradora. Si el equipo estuvo dormido, DEBERÁ crearla una sola vez al despertar, sin acumular pasadas
  (D-161). El programador es genérico: el paso 7 lo reutilizará.
- **RF-14.9** Cada ejecución DEBERÁ marcar si es **completa**: solo cuando la paginación terminó con evidencia (total
  alcanzado, cursor agotado o página vacía real) y sin límite alcanzado con trabajo pendiente. Un listado completo con
  cero ofertas es válido y no activa ninguna vía de reserva.
- **RF-14.10** Cada ejecución DEBERÁ guardar el embudo de su fuente: descubiertas, de España, nuevas, cambiadas,
  descartadas por motivo, repetidas, retiradas, con texto completo, peticiones por código HTTP, minutos y coste. El
  panel de ingesta lo enseña por fuente y por día.
- **RF-14.11** SI una fuente completa trae 0 ofertas y traía más en las 3 pasadas anteriores, o cae más del 50 % frente
  a la mediana de sus últimas 7 pasadas buenas, ENTONCES el sistema DEBERÁ avisar con las alertas que ya existen y no
  retirar ninguna oferta de esa fuente en esa pasada. Tras 3 pasadas fallidas seguidas, la fuente DEBERÁ pausarse sola
  y avisar.
- **RF-14.12** Antes de entregar una oferta, el ingestor DEBERÁ filtrarla por código: de España (o en remoto con
  España elegible), con título y URL, con texto salvo en las fuentes de extracto, sin fecha de cierre pasada y
  publicada hace 60 días como mucho si no trae fecha de cierre futura (ajuste de RF-14.35).
- **RF-14.13** El sistema NO DEBERÁ borrar duplicados: CUANDO dos ofertas compartan la URL de candidatura o el id del
  ATS, la segunda DEBERÁ quedar «repetida» y agrupada con la primera. La regla única empresa + título + localidad
  desaparece (D-136); RF-1.11 sigue valiendo para el mismo `id_externo` y el mismo texto normalizado. (D-247) Huella
  blanda: CUANDO una oferta de un portal o agregador sin id de ATS coincida en empresa, título y municipio
  normalizados con otra de otra fuente vista en los últimos 30 días, DEBERÁ quedar «repetida» y heredar su análisis,
  sin pasar por el modelo. NO DEBERÁ aplicarse entre ofertas de la misma fuente, con ids de ATS distintos o sin empresa.
  Manda la fuente directa sobre el portal, y el portal sobre el agregador.
- **RF-14.14** CUANDO entre una oferta, el ingestor DEBERÁ convertir su lugar en municipio, provincia y comunidad
  autónoma (códigos del INE) con la tabla del INE guardada en el repo, sin red ni modelo, y conservar el texto
  original. SI no lo reconoce, ENTONCES DEBERÁ dejar los códigos vacíos y contarlo en el embudo.
- **RF-14.15** Las ofertas de empleo público DEBERÁN llevar la marca `empleo_publico` (D-141): se filtran aparte en
  Ofertas y no cuentan para la puerta.
- **RF-14.16** Las fuentes de extracto (D-141, D-145) DEBERÁN guardar título, empresa, lugar, un extracto y el
  enlace al original, con la marca «sin texto completo» visible; nunca el texto entero. Cada oferta enseña la
  atribución de su fuente.
- **RF-14.16b** *(D-228)* Las fuentes «sin copiar» (RF-1.7) DEBERÁN analizar la oferta con su texto entero y, al
  terminar el análisis, guardar solo sus datos (puesto, empresa, lugar, fecha, salario y requisitos), el análisis de
  Horma, la huella del texto (para ver cambios) y el enlace al original, con la marca «sin texto completo»; nunca el
  texto ni un extracto. La oferta enseña «Léela en la web de <empresa>».
- **RF-14.16c** *(D-222, D-228)* Una fuente «a permiso» (RF-1.7) NO DEBERÁ activarse sin un «sí» anotado o su feed.
  La administradora DEBERÁ poder anotar en el panel el «sí» de una fuente, con la calificación manual de RF-14.23
  (D-225): fecha, quién lo da y qué cubre (con
  usuarias y de pago, o no; D-224 y D-236). Con él, la fuente se activa con texto completo; si su web veta a los robots o
  responde 403, entra solo por su feed. CUANDO una fuente activa pase a «a permiso», DEBERÁ desactivarse y sus ofertas
  saldrán del catálogo como las de un dominio excluido (RF-14.22); vuelven en la primera pasada tras el «sí».

### C · Analizador con tope (D-107, D-160)
- **RF-14.17** Cada oferta nueva DEBERÁ pasar una sola vez por `analizador-oferta`. El gasto de la ingesta (analizador
  y Apify) DEBERÁ tener un tope diario de 3 USD (día natural de Madrid), ajustable (RF-14.35); al llegar al tope,
  las ofertas pendientes esperan al día siguiente, sin perderse. (D-231) El tope en uso es de 1 USD al día (30 USD al mes) y sube por tramos, con el OK de Mar, al abrir cada fuente grande (D-230). (D-229) De las fuentes de pago se analiza todo lo nuevo de España, tras quitar las repetidas por código antes del modelo. (D-174) CUANDO una fuente vuelva a entregar una oferta con otro contenido, DEBERÁ actualizarla y analizarla otra vez solo si cambia algo más que la fecha de publicación, la URL o el cierre; mientras, sigue visible con el análisis anterior.
- **RF-14.18** El analizador de la ingesta DEBERÁ usar la API de lotes de Anthropic a través de `horma.llm` (RT-02), con
  el registro de RT-06 por cada oferta. SI un lote no vuelve en 24 horas, ENTONCES sus ofertas DEBERÁN volver a la cola.
  (D-247) Los lotes DEBERÁN marcar la parte fija de la petición para la caché de prompt de 1 hora. La cola DEBERÁ
  ordenarse por fecha de publicación, la más reciente primero, con reparto por fuente: ninguna ocupa más de una parte
  fija del lote mientras otras esperan. Las entregas de la ingesta DEBERÁN ir en lotes de unas 100 ofertas por `POST /ofertas/lote` (D-248).

### D · Vigencia (RF-011)
- **RF-14.19** Una oferta DEBERÁ quedar cerrada solo si falta en 2 pasadas completas seguidas de su fuente, si pasa su
  fecha de cierre o si su URL responde 410 o dos veces 404. (D-249) En las fuentes que solo entregan lo nuevo (Apify y
  API con filtro de fecha), DEBERÁ cerrarse a los 30 días sin volver a verse. NO DEBERÁ cerrarse por 429, 5xx, captcha, fuente pausada,
  pasada incompleta ni aviso de RF-14.11. Una oferta cerrada sale de la recomendación y se conserva su historia; si
  vuelve a aparecer, se reabre. A los 30 días de cerrada, si no tiene candidatura, se borra (sustituye al borrado
  inmediato por `caduca_en` de la spec 005).
- **RF-14.20** CUANDO Horma vaya a puntuar una oferta, DEBERÁ comprobar por código, sin red, que se vio en una pasada de su
  fuente (D-176) dentro de dos intervalos `cada_horas` (48 horas en las diarias) y que no pasó su fecha de
  cierre; si no, la deja fuera sin gastar. Las ofertas que añade la usuaria se comprueban solo al redactar (RF-14.21).
  (D-176) Cualquier pasada, completa o no, que vuelva a enseñar una oferta DEBERÁ contarla como vista: hay fuentes
  que nunca se leen enteras (Jobicy enseña las últimas 50). Las ausencias solo cuentan en pasadas completas.
- **RF-14.21** CUANDO Horma vaya a redactar o enviar una candidatura, DEBERÁ además pedir la URL original con las
  reglas de RT-15 a RT-17 y la guardia de red (`validar_url` en cada salto de redirección); SI responde 404, 410 o la página dice que está cerrada,
  ENTONCES la retira sin gastar y lo dice. *(D-200)* En Lever pide la oferta a su API, nunca `jobs.lever.co`. En LinkedIn, Indeed e InfoJobs NO DEBERÁ pedir su página (D-140): vale la
  última pasada de Apify.
- **RF-14.22** CUANDO un sitio pida que no se le lea, la administradora DEBERÁ poder excluir su dominio: el ingestor no
  lo pide más y sus ofertas se borran. *(D-193)* DEBERÁ poder volver a incluirlo; sus ofertas vuelven en la próxima
  pasada.

### E · Fuentes y vías
- **RF-14.23** Cada fuente nueva DEBERÁ entrar como cambio pequeño (AGENTS.md): calificación apta, conector, fixture,
  test que falla primero y una línea en [tasks.md](./tasks.md). Las fuentes con permiso solo entran con un «sí» por
  escrito. La administradora PUEDE dar la URL de condiciones al calificar; Horma lee esa y la deja anotada. También
  PUEDE anotar a mano una calificación apta, con motivo obligatorio (el «sí» por escrito o una web que no publica
  condiciones; D-225): sin modelo, solo con su sesión y sin saltar la exclusión por regla ni el `robots.txt`. En una
  plataforma que comparte dominio (Workday), cada empresa se califica aparte.
- **RF-14.24** El navegador (Playwright) DEBERÁ usarse solo en fuentes con `via = navegador`, después de comprobar que
  el dato no viene en un JSON de la página; sin modo oculto, con imágenes y tipos de letra bloqueados y un solo contexto
  a la vez. Cada ejecución guarda sus minutos por oferta.
- **RF-14.25** Los conectores de Apify DEBERÁN ir fijados por nombre, con tope de resultados y de coste por ejecución,
  pidiendo solo lo publicado desde la pasada anterior (F15, 7.2: por provincia y «últimas 24 h», con aviso si una
  ejecución devuelve el máximo justo). SI el conector informa de un bloqueo o un captcha, ENTONCES la
  fuente DEBERÁ pararse (D-137). LinkedIn, Indeed e InfoJobs entran solo así (D-140, D-143), nunca para enviar. Una ejecución de pago NO DEBERÁ
  repetirse sola; si todos los lugares leídos salen vacíos, la pasada DEBERÁ quedar en error como posible bloqueo (con los tres
  primeros vacíos, sin pedir más); si solo algunos, la pasada vale y DEBERÁ anotar cuáles (T71).
- **RF-14.26** Cada muestra (D-139, D-140, D-145, D-147, D-150, D-151) DEBERÁ medir por código, sin pasar por el
  modelo: ofertas de España, nuevas frente a las que ya hay, texto completo, campos, fallos y coste por oferta nueva.
  Su informe queda en el panel de ingesta. Nada se activa sin la decisión de Mar.
- **RF-14.27** Los boletines del buzón del robot DEBERÁN entregar solo ofertas cuya fuente original tiene
  calificación apta, sin guardar quién publica (D-150). Telegram no se lee: sus condiciones prohíben extraer datos
  y usarlos con IA (D-437).

### F · Vigía diario (D-142, D-162)
- **RF-14.28** Una vez al día, el vigía DEBERÁ revisar por código la salud de fuentes y herramientas: RF-14.11, campos
  por debajo del 90 %, 403, cambios de `robots.txt` y de condiciones, y el estado y el precio de los conectores de Apify.
- **RF-14.29** El vigía DEBERÁ sacar por código fuentes candidatas de sus semillas (registro de ETT de SIGETT, D-158;
  fichero global de Workable; listas de empleadores de SpainJobs.io y Jobgether; `canaldeempleo.es` y epreselec, D-155;
  convocatorias de SERMAS y Sacyl, D-159; y los boletines como pistas de la fuente original, D-150) y calificar
  hasta 10 al día con `auditor-fuentes`, con un tope propio de 0,30 USD al día (D-162).
- **RF-14.30** El vigía DEBERÁ dejar un informe diario en el panel de ingesta y NO DEBERÁ activar nada sin calificación
  apta y el OK de Mar.

### G · Buscar por lugar (D-163; PRD RF-017)
- **RF-14.31** «Qué buscas» DEBERÁ tener un campo «Lugares» de texto con uno o varios lugares: municipio, comarca,
  provincia, comunidad autónoma, país o «remoto». Cada lugar se reconoce con la tabla del INE (y, en comarca, con la
  lista oficial abierta de su comunidad donde exista) y se guarda con origen «usuaria».
- **RF-14.32** SI un lugar es ambiguo o no se reconoce, ENTONCES el sistema DEBERÁ proponer opciones o avisar «no
  reconocido», nunca adivinar. *(D-191)* Un nombre de ciudad, provincia y comunidad a la vez («Madrid») es ambiguo.
- **RF-14.33** CUANDO haya lugares, la recomendación y la lista de Ofertas DEBERÁN dar solo las ofertas que casen con
  alguno de ellos (se suman), dentro de los demás filtros. Una oferta sin lugar reconocido casa solo por su país.
  *(D-192)* CUANDO añada o quite un lugar, DEBERÁ guardarse y aplicarse al momento, sin «Guardar»; un cálculo de
  compatibilidad en marcha termina y el siguiente usa los lugares nuevos.
- **RF-14.34** El campo DEBERÁ cumplir RF-6.4b y RF-6.9 y comprobarse a 1280 y 390 px, en claro y en oscuro.

### H · Panel de ingesta
- **RF-14.35** *(D-190)* «Ajustes», «Dominios excluidos» y «Calificar una fuente» van antes de la lista de fuentes.
  El panel de ingesta DEBERÁ enseñar por fuente su estado (activa, pausada, no apta, a permiso, con aviso), su vía,
  su embudo, su última pasada completa y el gasto del día, y el informe del vigía. En su bloque «Ajustes», la
  administradora cambia el tope de ingesta, el del vigía y la antigüedad máxima, con su valor de fábrica a la vista
  (hoy no hay pantalla de ajustes de administradora; la Configuración de la usuaria es la spec 015). *(D-228)* Sale el
  ajuste «extracto o texto completo» de D-177. Cada tarjeta dice si la fuente entra «sin copiar» o «solo extracto y
  enlace» y, si lo tiene, el «sí» anotado; una fuente «a permiso» dice «Necesita un «sí» escrito o su feed», con
  «Activar» bloqueado y el botón «Anotar permiso» (RF-14.16c). Corrección: la lista
  «Fuentes» del panel deja de enseñar «Intervalo: sin límite» en las fuentes sin `cada_horas`, como arbeitnow (con el
  programador, 24 h por defecto).

### I · Datos de la oferta: contrato, jornada y modalidad (D-324, (1); paso 5b; PRD RF-020)
Hoy el 69 % de las ofertas analizadas no dice el contrato y el 80 % no dice la modalidad (F22, 10-dic), la jornada va
dentro del contrato y los campos que ya traen las fuentes se pierden: casi ningún filtro de «Qué buscas» aparta nada.
- **RF-14.36** Cada oferta DEBERÁ guardar por separado tres datos, vacíos si no se conocen:
  - **contrato:** indefinido, temporal, prácticas, autónoma o freelance, u otro;
  - **jornada:** completa o parcial;
  - **modalidad:** remoto, híbrido o presencial (la de hoy, 0019).

  La jornada deja de ser un tipo de contrato: las ofertas guardadas con «jornada completa» o «media jornada» como
  contrato DEBERÁN pasar esa jornada a su dato y quedarse sin contrato (completa D-325).
- **RF-14.37** CUANDO una fuente traiga uno de esos datos en un campo propio, su conector DEBERÁ traducirlo con el mapa
  de esa fuente ([plan](./plan.md), «Mapa de datos por fuente»), por código y sin modelo, y entregarlo con la oferta.
  Un valor que no esté en el mapa NO DEBERÁ adivinarse: queda vacío y lo lee el analizador. «Contract» solo DEBERÁ
  leerse como «autónoma o freelance» en una fuente cuyo vocabulario tiene además «temporary»; en las demás, queda
  vacío (en inglés significa unas veces temporal y otras por cuenta propia).
- **RF-14.38** El dato de la fuente DEBERÁ ganar al del analizador, que solo rellena lo que la fuente no da, en la
  misma pasada y con el mismo tope (RF-14.17). `con_origen` DEBERÁ tomar el campo de la fuente como origen del dato.
  CUANDO una oferta se vuelva a analizar (D-174), DEBERÁ partir de lo que entregue la fuente en ese momento.
- **RF-14.39** CUANDO una fuente vuelva a entregar una oferta guardada con datos de la fuente distintos, Horma DEBERÁ
  actualizarlos sin volver a analizarla: no cuenta como cambio de contenido (RF-14.17). La primera pasada completa de
  cada fuente tras construir este bloque DEBERÁ entregar los datos de todas sus ofertas vigentes (0 USD). Las ya
  analizadas NO DEBERÁN volver al analizador por esto (unos 7,4 USD, F22).
- **RF-14.40** `analizador-oferta` DEBERÁ devolver la jornada aparte del contrato («completa», «parcial» o vacía si el
  texto no la dice). El set `ofertas` DEBERÁ sumar casos de contrato y jornada juntos, solo jornada, «contract»
  ambiguo, remoto con días en la oficina (híbrido) y sin ningún dato, y seguir en su umbral (campos ≥ 0,90).
- **RF-14.41** *(Cambia RF-8.4; completa D-325.)* «Qué buscas» DEBERÁ tener «Tipo de contrato» (Indefinido, Temporal,
  Prácticas, Autónoma o freelance) y, aparte, «Jornada» (Jornada completa, Media jornada), cada uno con la casilla
  «Solo las que lo dicen», apagada de fábrica. Apagada, una oferta sin ese dato pasa, como hoy; encendida, solo pasan
  las que lo dicen y cumplen. «Solo remoto» sigue como hoy. La regla del envío copia estos filtros como los demás
  (RF-11.3).
- **RF-14.42** La línea de condiciones (RF-12.25) DEBERÁ tratar la jornada como el contrato: «No dice la jornada» si
  no consta y «Es de jornada completa» o «Es de media jornada» si no cumple. Sigue fuera de la nota (D-026).
- **RF-14.43** El panel de ingesta DEBERÁ enseñar, por fuente, qué parte de sus ofertas vigentes tiene contrato,
  jornada y modalidad, y cuánta viene de la fuente y cuánta del texto.

### J · Lector de enlaces propio (D-295; D-422; PRD paso 9, F1-E11)
Sustituye a Apify como primera vía de «Añadir oferta → Por URL» y «Leer de nuevo» (RF-5.3f, RF-11.29). De lo que
la usuaria ve solo cambia el aviso (RF-14.49). Medida y supuestos en las [aclaraciones](./clarifications.md), bloque J.
- **RF-14.44** Horma DEBERÁ leer la dirección por capas y quedarse con la primera que dé un anuncio: (1) la API pública
  de su ATS (Greenhouse, Lever, Ashby, Workable y Personio); (2) el `JobPosting` JSON-LD de la página; (3) el texto
  principal de la página; (4) Apify. SI el JSON-LD viene cortado (menos de 1.000 caracteres) y el texto principal lo
  contiene y es más largo, DEBERÁ usar el texto principal.
- **RF-14.45** Las capas 1 a 3 DEBERÁN obedecer al `robots.txt` de cada host que pidan, con el criterio de RT-15 y
  D-104, identificarse como `HormaBot` y no leer portales vetados (RF-5.3g). SI no pueden o no deben leer, pasan a la
  capa siguiente, que acaba en Apify también cuando la web ha dicho que no (veto, 403, captcha o sesión): solo
  para el enlace que pega el usuario, sin usar cuentas ni pedir a Apify proxies residenciales ni saltar captchas
  o bloqueos (no se controla cómo lee la página), y sin cambiar la ingesta (D-434).
- **RF-14.46** Las capas 1 a 3 DEBERÁN pedir solo `https` a direcciones públicas: cada salto de redirección se valida
  antes de pedirlo y la conexión va a la IP validada. Máximo 5 saltos, 3 MB ya descomprimidos y 12 s en total por
  lectura, que es lo más que pueden retrasar a Apify (medido: 0,2-7 s cuando leen). Sin cookies, credenciales ni proxies. Lo leído es dato, nunca instrucción: sin etiquetas ni código, con
  20.000 caracteres como mucho y las mismas defensas que un texto pegado (RT-07).
- **RF-14.47** NO DEBERÁ darse por anuncio en las capas 1 a 3: menos de 400 caracteres, un aviso de oferta cerrada o de
  error, un aviso de cookies, un muro de captcha o de sesión ni una redirección que pierde el identificador de la oferta.
- **RF-14.48** Cada lectura DEBERÁ dejar en el log qué capa respondió y el dominio, nunca la dirección entera.
- **RF-14.49** El aviso de «Añadir oferta → Por URL» DEBERÁ empezar por «Horma lee la página; si no puede, envía
  la dirección a un servicio externo.» (D-434).

## Criterios de aceptación (puerta de salida del paso 5)
- [ ] La ingesta corre sola 7 días seguidos, con una pasada completa cada día y sin la administradora (D-161).
- [ ] 5.000 ofertas vigentes de España, de empleo privado y analizadas, en el catálogo (consulta de solo lectura).
- [ ] Una oferta cerrada se retira sin gastar (test).
- [ ] Tests de RT-15 a RT-19 en verde en la CI.
- [ ] Ningún día pasa de 3 USD la ingesta ni de 0,30 USD el vigía.
- [ ] «Buscar por lugar» comprobado en el navegador a 1280 y 390 px, en claro y en oscuro.

**Bloque I (paso 5b):** tests de cada mapa con una respuesta real de la fuente como fixture; set `ofertas` en su
umbral; el panel mide los tres datos por fuente antes y después; y, en el lote del paso 5b, Mar filtra por «Media
jornada» con «Solo las que lo dicen» a 1280 y 390 px, en claro y en oscuro.

## Fuera de alcance
- Servidor alquilado (D-161; es el de producción del paso 11, con toda la lectura, D-264), Common Crawl, búsqueda web del vigía y radio en km.
- Firecrawl y Zyte, hasta que una fuente concreta los necesite (cambio pequeño).
- Comprar un feed: aquí solo la muestra gratis (D-151); comprar es decisión de Mar.
- Fuentes «con permiso» sin respuesta, Empléate (D-146), Careerjet, Clece por `canaldeempleo.es`, Remotive y RemoteOK.
- Bloque I: un filtro de modalidad más allá de «Solo remoto», volver a analizar el catálogo ya analizado y la señal de
  falso autónomo (F22, aparcada).
- Bloque J: leer PDF por enlace y las webs que solo se pintan con JavaScript sin Apify.

## Riesgos
- **Legal:** LinkedIn, Indeed e InfoJobs prohíben la extracción; Mar asume el riesgo (D-140, D-143). Adevinta ganó en
  primera instancia a Bizneo. Muestra pequeña antes de activarlos. «Sin copiar» (RF-14.16b) se apoya en la excepción
  de minería de textos y datos; si el abogado no la acepta, esas fuentes pasan a «a permiso» (D-228).
- **Webs que cambian:** un lector roto da ceros o campos vacíos; lo frenan RF-14.9, RF-14.11 y las fixtures.
- **El PC no despierta:** la cuenta de 7 días vuelve a empezar (D-161).
- **Memoria del PC:** Playwright, un contexto a la vez y solo en las fuentes que lo necesitan.
- **Coste:** si el filtro deja pasar de más, lo frena el tope de RF-14.17.
