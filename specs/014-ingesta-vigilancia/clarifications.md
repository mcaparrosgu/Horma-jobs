---
type: clarifications
title: ingesta-vigilancia — Aclaraciones
description: Decisiones que sostienen la spec 014 (paso 5 del PRD) — las ya tomadas en F5, F10, la prueba práctica y el censo de canales (D-015 a D-159), las que Mar cierra al planificarla (desde D-160) y los supuestos.
tags: [clarify, ingesta, fuentes, ritmo, vigia]
status: active
sources: [../prd.md, ../system.md, ../001-ofertas/spec.md]
generated: { at: 2026-11-30 }
verified: { by: human, at: 2026-11-30 }
stale_after: null
---

# ingesta-vigilancia — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` (D-NNN) y en el informe F5 (`docs/investigacion/f5-banco-ofertas.md`, apartados 10 a 12),
documentos de trabajo fuera del repo. El PRD (paso 5 y sección 7) las recoge. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| D-020 | Workday, por el sitemap y el `JobPosting` de cada tablón y por sus webs propias; nunca su API interna |
| D-024 | Puerta: 5.000 ofertas vigentes de España y 7 días seguidos sin intervención |
| D-025, D-149, D-153, D-156 | Portales y servicios de empleo «con permiso»: entran solo si contestan que sí |
| D-101, D-102 | Webs de la quinta y la sexta vía de la prueba (Playwright; ETT y SuccessFactors) |
| D-103 | Lanbide se lee ya, una vez al día, y se pregunta a la vez |
| D-104 | Señales de IA en `robots.txt`: no apta si veta a agentes de IA o dice `ai-input=no`; excepción, el dato abierto con licencia expresa |
| D-105 | `User-Agent`: `HormaBot/0.1 (correo del robot)` |
| D-381 | El buzón del robot pasa a `robot@hormajobs.com`, por la recepción de SES de la 011 (bloque G); sin IMAP. `hormabot@gmail.com` queda como archivo de los permisos, con reenvío |
| D-106 | La ingesta corre en el PC de Mar, unas horas al día |
| D-131 | Webs con condiciones restrictivas, «como la competencia»; Ananda, pendiente |
| D-136 | Parte del plan agresivo: embudo por fuente, fuentes enteras, duplicados sin destruir, caducidad solo con pasadas completas, Scrapy con Playwright por excepción |
| D-137, D-138, D-139 | Un método por tipo de web; Apify, Zyte, Firecrawl y ScrapingBee, con presupuesto y nunca tras un bloqueo |
| D-140, D-143, D-147 | LinkedIn, Indeed e InfoJobs, solo como fuente y por Apify; en InfoJobs se miden dos conectores |
| D-141 | Extracto con enlace (Adzuna, Jooble, Careerjet); empleo público etiquetado aparte; compra y servidor posibles |
| D-142 | Vigía diario: propone, no activa |
| D-144 a D-159 | Censo de canales y su repesca: fuentes que salen, prioritarias, muestras, canales que no son webs y semillas del vigía |

## Preguntas a Mar (30-nov)
- **Tope de gasto de la ingesta.** Dato traído: analizar una oferta nueva cuesta 0,0011 USD [L] (la mitad por lotes);
  Apify, 0,10 · 0,40 · 1,00 USD por 1.000 en Indeed, LinkedIn e InfoJobs [L]; leer lo gratis, 0. → **D-160: 3 USD al
  día,** ajustable en el panel de ingesta (D-169), para el analizador y Apify; las muestras, aparte, con su 🛑. Cambia D-107.
- **Dónde corre.** Dato traído: el PC sale con IP de casa y cuesta 0 €; un servidor (Hetzner CX23, ~7,25 € al mes) obliga
  a llevar también la API y la base, hoy locales (RES-07), y su IP de centro de datos recibe más 403. → **D-161: en el PC
  de Mar, unas horas al día** (se mantiene D-106). La carga inicial se reparte en varias pasadas que retoman donde quedó
  la anterior; un día sin pasada completa reinicia la cuenta de 7.
- **Vigía diario.** Dato traído: la salud de las fuentes se vigila por código (como el proyecto `jobs` de Mar, fuera de Horma, y los
  monitores de Apify); calificar una candidata con `auditor-fuentes` (modelo mayor) cuesta ~0,03 USD [E]. → **D-162:
  código y hasta 10 calificaciones al día,** con candidatas sacadas de las semillas por código; tope propio de
  0,30 USD al día, aparte de D-160; informe en Admin; sin búsqueda web. Concreta D-142.
- **Buscar por lugar.** Dato traído: hoy solo hay país y «Solo remoto»; la oferta guarda el lugar como texto libre; la
  tabla de municipios del INE da provincia y comunidad [L]; Indeed y LinkedIn usan un lugar y radio, InfoJobs provincia
  y población [T]; no hay lista nacional única de comarcas [?]. → **D-163: el diseño de Mar.** Varios lugares que se
  suman, en «Qué buscas» y en Ofertas; tabla del INE; comarca solo con lista oficial abierta; lo ambiguo se pregunta.
  Sin radio en km. Cambia el PRD (paso 5, RF-017).
- **Ananda.** Dato traído: 548 ofertas [L], todas solo suyas en la prueba; sus condiciones prohíben el uso comercial
  (D-131). → **D-164: solo extracto y enlace,** como las fuentes de D-141, marcada «sin texto completo», con retirada a
  quien lo pida. *(Sustituida el 5-dic por D-222 y D-228: a permiso.)*

## Supuestos (opción más simple; se dicen al firmar)
- **Construyendo la rama B (30-nov):** una oferta que cambia con el mismo id se actualiza y solo se reanaliza si
  cambia algo que el análisis lee (D-174). En Teamtailor y Personio, un «no» salta solo ese tablón (D-175).
  Una oferta que la fuente vuelve a enseñar sigue vigente aunque la pasada no sea completa (D-176).
- **Construyendo la rama A (30-nov):** el 5xx del `robots.txt` veta solo esa pasada; la fuente sigue activa (D-173).
  Las columnas de `fuentes` que pide el bloque A se adelantan (D-172). Un `Retry-After` de más de 15 minutos no se
  espera: la ejecución queda en `error`.
- **Clece** no entra: en la prueba se leyó por `canaldeempleo.es`, que sigue «con permiso» (D-155).
- **Murcia** no entra mientras su JSON redirija a un captcha; el vigía lo comprueba cada día.
- **ECyL** entra por la excepción de D-104 (dato abierto CC BY 4.0), limpiando correos y teléfonos del texto (RT-19).
- **Careerjet** no se construye: exige la IP de la usuaria final, que una ingesta no tiene (D-141, límites propios).
- **Antigüedad:** fuera la oferta publicada hace más de 60 días sin fecha de cierre futura (McDonald's: 94 de 189 son de
  2025 o antes). Ajustable en el panel de ingesta.
- **Empleo público:** entra etiquetado aparte (D-141) y no cuenta para las 5.000 de la puerta.
- **La cuenta de 7 días** empieza con la tanda 1 en marcha. Las fuentes que entran después son cambios pequeños y no la
  reinician; la reinicia un día sin pasada completa (D-161).
- **Lotes (D-107):** el analizador de la ingesta va por la API de lotes de Anthropic, dentro de `horma.llm`. Las cifras
  de D-160 los dan por hechos; sin lotes, entran la mitad de ofertas por el mismo dinero.
- **Scrapy (D-136)** es la base; se reutiliza la lógica de lectura de la prueba (`Extra Horma jobs\f5-prueba\ingesta`, fuera del repo).
  Del plan agresivo se descarta, por simple primero: tablas nuevas de rastreo, copia en bruto de cada página, outbox,
  cientos de peticiones a la vez y Common Crawl. Basta con columnas nuevas en `fuentes`, `ejecuciones_ingesta` y `ofertas`.
- **Firecrawl y Zyte** no se integran hasta que una fuente concreta los necesite (cambio pequeño, con su línea en
  `tasks.md` que diga por qué Scrapy no basta).
- **Duplicados (D-136):** no se borran. Se agrupan con evidencia fuerte (misma URL de candidatura o mismo id del ATS) y
  la copia queda «repetida». Empresa + título + localidad deja de ser una regla única.
- **Caducidad (D-136):** una oferta caduca si falta en 2 pasadas completas seguidas de su fuente, si pasa su fecha de
  cierre, o con un 410 o dos 404. Nunca por 429, 5xx, captcha, fuente pausada o pasada incompleta.
- **«¿Sigue abierta?» (RF-011):** antes de puntuar, por código y sin red: la oferta se vio en la última pasada completa
  de su fuente, dentro de dos intervalos `cada_horas` (48 h en las diarias), y no pasó su fecha de cierre. Antes de redactar o enviar, además, una petición a su URL
  original. En LinkedIn, Indeed e InfoJobs nunca se pide su página (D-140): vale la última pasada de Apify.
- **Boletines (D-150; Telegram, fuera por D-437):** si la muestra no trae ofertas nuevas de fuentes aptas, quedan solo como semilla del
  vigía. El buzón del robot es `robot@hormajobs.com` y llega por la recepción de SES de la 011 (D-381): un solo canal de
  correo entrante, sin IMAP ni contraseña de aplicación.
- **Portales con permiso:** cada uno entra con un «sí» por escrito, como cambio pequeño.
- **Remotive** sale de `config/endpoints.json` y su test de la spec 005 (`tests/test_f5_t30_fuentes_nuevas.py`) se adapta (D-144).
- **Dónde se ajusta (D-169):** los ajustes de la ingesta van en un bloque «Ajustes» del panel de ingesta (Admin), con su
  valor de fábrica, no en Configuración, que es la pantalla de la usuaria (spec 015).
- **Caducadas:** se cierran en vez de borrarse al momento, para poder reabrirlas; se borran a los 30 días si no tienen
  candidatura.
- **Hueco de red de `descargar_http`:** sigue redirecciones sin validar cada salto. Se corrige aquí (cambio pequeño),
  porque RF-14.21 pide URL de fuera.
- **Puerta T50, arreglos del 8-dic (supuestos técnicos, D-262; «pasada completa» según D-279):**
  - Una ficha que llega con HTTP 200 pero sin datos (McDonald's: JSON-LD vacío) se anota en `no_leidas` y no se vuelve a
    pedir hasta pasados 7 días; antes, cada pasada repetía las mismas y nunca cerraba completa. Después (8-dic),
    `Talentclue.ficha` pasó a leer el HTML (posición, ubicación, descripción y requisitos); `no_leidas` queda para
    las fichas que siguen sin datos.
  - El SAE corta la pasada a las 12 fichas (se cuelga hacia las 20) y el programador la retoma por su página con una
    pestaña nueva: se lee entero en varios tramos.
  - Castilla-La Mancha: si al pasar de página el listado no cambia, espera y relee una vez antes de dar «no avanza».
  - El estado de una fuente admite más de 64 KB (tope del cierre de pasada).
  - Jobicy (D-304, 9-dic): su API no pagina y sirve como mucho 50 ofertas; llegar al tope cuenta como pasada completa
    (`tope_api: entero` en su mapeo; migración 0057). Las demás fuentes con tope siguen sin ser completas al llegar a él.

## Bloque I · Datos de la oferta (D-324, (1); 11-dic)
**Decisiones:** D-324 (contrato, jornada y modalidad desde los campos de las fuentes, por código, y «solo las que lo
dicen»; carril B, con el 5b), D-325 (la jornada sale de «Tipo de contrato» hasta ser un dato propio) y D-323 (la
etiqueta «Autónoma o freelance»). Evidencia: informe F22, apartados 2 y 3.3 (documento de trabajo).

**Supuestos (D-262):**
- **Jornada de dos valores,** completa o parcial. «Intensiva», «indiferente» u «otra» quedan vacías: no dicen las horas.
- **«Contract»** es «autónoma o freelance» solo donde la fuente distingue además «temporary» (Ashby, Himalayas,
  `JobPosting`); en las demás (Jobicy, Adzuna), vacío y lo lee el analizador. Descartado leerlo siempre de una forma:
  en una u otra fuente sería falso.
- **Origen en una sola columna,** `ofertas.de_fuente` (qué datos constan como de la fuente), para el panel (RF-14.43).
  Sin ella no se sabe: un dato de la fuente y uno del texto se guardan igual, y el panel no ve lo que entregó la fuente.
  Si la fuente dice lo mismo que ya había leído el analizador, lo vuelve a entregar una vez y queda anotado.
- **Sin volver a analizar el catálogo** (~7,4 USD, F22): la primera pasada completa entrega los datos de la fuente a
  0 USD; lo que no los tenga se queda como está hasta caducar.
- **«Solo las que lo dicen», una casilla por filtro** (contrato y jornada), no una para todo: quien pide solo media
  jornada no tiene por qué exigir además que diga el contrato. Encendida sin ninguna opción marcada, solo pasan las
  que dicen el dato.
- **Sin filtro de modalidad nuevo:** «Solo remoto» ya es estricto; uno de híbrido o presencial no lo ha pedido nadie.
- **Mapa de una fuente sin probar** (Ashby, Personio, Recruitee, Workable, `JobPosting`, InfoJobs, SAE y Castilla-La
  Mancha): entra solo con una respuesta real como fixture; si el campo no llega, se quita del mapa.

## Bloque J · Lector de enlaces propio (D-295 y D-422; 28-dic)
**Decisiones:** D-295 (lector por capas: API del ATS → JSON-LD → trafilatura, con Apify de respaldo; antes, 20-30
enlaces reales sin gasto), D-422 (antes del 6-ene) y D-228 (quién prohíbe robots).

**Medida (28-dic, 0 USD, sin Apify):** ~40 enlaces, de ellos 27 ofertas vivas; el resto, caducadas, listados o buscadores.

| Sistema o web (ofertas) | La lee | Falta o veta |
|---|---|---|
| Greenhouse (1), Ashby (2) | API pública | — |
| Lever (2) | API pública | El `robots.txt` de la página veta a los agentes de IA; el de la API, no |
| Workable (2) | API pública | La página no trae texto sin navegador |
| Personio (2) | Su XML | Solo trae la descripción en el idioma del anuncio: se pide sin idioma y en español |
| Workday (4), Factorial (1), Teamtailor con dominio propio (1), Greenhouse incrustado (N26) | JSON-LD | — |
| SmartRecruiters (1) | trafilatura | El `robots.txt` de su API veta a todos |
| Eurofirms (1) | trafilatura | Su JSON-LD viene cortado |
| SuccessFactors (Mapfre, 2), Factorial sin JSON-LD (1), webs de dos entidades | trafilatura | — |
| Randstad (2) | Apify | `robots.txt` veta a `ClaudeBot` |
| Hays (1) | Apify | La oferta solo se pinta con JavaScript |
| PDF de una entidad (1) | Apify | No es una página |

**Sin medir:** qué lee Apify de las cuatro últimas filas (costaría dinero) y las webs que no se piden por D-228 (a
permiso o no aptas). Ninguna de las probadas pidió sesión ni captcha; el aviso de Cloudflare que llevan algunas no lo es.

**Trampas vistas** (RF-14.47): una oferta caducada da 200; trafilatura devuelve entonces el aviso de cookies (Factorial)
o «no disponible» (Amazon), y SAP redirige al listado.

**Supuestos (D-262):**
- **Los portales vetados** (LinkedIn, Indeed, Glassdoor, InfoJobs) siguen sin leerse por ninguna capa (RF-5.3g).
- **La capa propia aplica a `robots.txt` el criterio de la ingesta** (D-104): veto a todos, a `HormaBot`, a un agente
  de IA o `ai-input=no`; con 5xx, veto; con 4xx, sin reglas.
- **Cuando la capa propia no puede o no debe leer, entra Apify, como hoy,** también si la web dice que no (veto,
  403, captcha o sesión). Lo decide Mar (D-434, 29-dic): «Apify en todos los casos», «como hoy. Hay que cambiar la
  constitución (excepción expresa para enlaces que pega el usuario) y asumes el riesgo legal».
- **SmartRecruiters** no usa su API (vetada); la página, si su `robots.txt` deja.
- **Los PDF** no se leen por la capa propia: se aparca.
- **Dependencia nueva, `trafilatura`** (Apache-2.0), la que nombra D-295.

## InfoJobs de reserva · el proxy de `memo23~infojobs-scraper` (D-447; 29-dic)
El conector no se activa; se decide al abrir InfoJobs. Lo medido, en T42. Borrador **sin enviar** para su autor (el
contacto está en la ficha del conector):

> **Subject:** Question about your InfoJobs Scraper: which connection does it use?
>
> Hi,
>
> I tested your InfoJobs Scraper (`memo23/infojobs-scraper`) on 29 December: 100 offers from Madrid, all complete.
> Before using it regularly I need to know how it connects to InfoJobs, because its page says two different things.
>
> The input schema says it "routes all traffic through its own built-in residential proxy". The README says it runs
> "on a direct connection by default".
>
> Which one is true? And if I send `proxy: {"useApifyProxy": false}`, as I did, does the run use any proxy at all?
>
> Thanks,
> Mar
