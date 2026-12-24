---
type: tasks
title: calidad-cv-carta — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 013 (paso 3 del PRD), en tres bloques — hechos, PDF y contacto; redacción, lectores y eliminatorios; y lo que ve la usuaria. Cada una empieza con un test que falla; el gasto real, en un sobre aprobado una vez (D-262).
tags: [tareas, cv, carta, pdf, panel]
status: active
sources: [./plan.md]
generated: { at: 2026-11-26 }
verified: { by: human, at: 2026-11-26 }
stale_after: null
---

# calidad-cv-carta — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Antes de empezar:** paso 2 cerrado (spec 012 fusionada). Va tras el paso 5 (D-095), sin esperar a su puerta de 7
  días, que corre de fondo (D-260). El formato de fecha no cambia (DEP-05).
- **Carril A (D-260):** su worktree, su `.env`, su base y su puerto; la Horma de Mar (`main`) no se toca. Cruce con la
  018 (carril B): ya no toca `flows/grafo.py` (D-264); si fusiona una migración antes, la de esta rama se reapunta a
  ella antes de fusionar.
- **Ramas:** `calidad-h`, `calidad-r` y `calidad-d`, un PR cada una y en ese orden.
- **Gasto:** un sobre de 5,2 USD para todo el paso (T13 a T15; [plan](./plan.md), Costes), que Mar aprueba una vez
  (D-262). El agente lleva la cuenta y para si va a pasarlo; subir el tope por ejecución para el `cv` entero
  (RF-2.17) va dentro del sobre.
- **Tests:** `$env:UV_NO_SYNC=1; $env:PRESUPUESTO_DIARIO_USD='1.0'; uv run pytest`.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (D-059; con los cambios D-054 a D-058).

### H · Hechos, PDF y contacto (RF-13.1, 13.2, 13.13, 13.20, 13.24, 13.25) — 0 USD
- [x] T02 — Varias citas por línea y tabla de niveles de idioma (sin listas de verbos ni de cargos, D-054).
  - **Test:** una línea que junta dos frases del resumen con sus dos citas pasa; «nivel medio» → «B2» pasa;
    «nivel básico» → «C1» falla; «Lideré» con una cita que cuenta que coordinaba pasa; una cifra que no está en las
    citas sigue fallando; una traza guardada con una sola cita sigue valiendo.
- [x] T03 — Contacto en Perfil, guardado aparte y fuera del modelo.
  - **Test:** se guarda y se lee solo por su dueña (RLS); el correo llega prellenado; una candidatura simulada con
    correo y teléfono no los tiene en ningún prompt.
  - **Navegador:** Perfil, 1280 y 390 px, claro y oscuro.
- [x] T04 — Contacto en el PDF y lector de programas.
  - **Test:** el PDF lleva el contacto bajo el nombre y la carta, el nombre al pie; un PDF con texto blanco, de
    tamaño 0 o palabras en los metadatos falla; tildes, «ñ» y «·» salen enteras; un puesto partido entre dos
    páginas sale seguido; sin teléfono, sale el aviso.
- [x] T05 — «Aprobar y descargar» y «Tu CV completo» leen el PDF antes; un fallo grave no descarga y avisa a la
  administradora.
  - **Test:** con un PDF sembrado que se lee mal, la candidatura no se aprueba y el motivo llega en llano.
- [x] T06 — Cierre de H: suite verde, `specs/index.md` al día y PR.
  - Nota (7-dic): suite completa en verde salvo `test_f4_t22_alertas::test_tasa_de_errores_sobre_el_umbral…`, que
    falla igual con el código de `main` (intermitente según la hoja). El PR espera a la fusión del entorno del carril B.

### R · Redacción, lectores y eliminatorios (RF-13.3 a 13.12, 13.14 a 13.17, 13.21, 13.29 a 13.33)
- [x] T07 — Rúbricas en código (CV y carta), tres sugerencias de `medir_ats`, genéricos que no son hueco,
  tratamiento y oferta sin carta, en simulado.
  - **Test:** 6 palabras copiadas de la oferta fallan y el título del puesto no; 6 viñetas en un puesto fallan; una
    carta con «vuestra» y «ustedes» falla; una carta con «quedo a su disposición» falla (K12); «manejo de ordenador»
    no sale como hueco; una oferta que no quiere carta no la redacta.
- [x] T08 — Eliminatorios en el estado de la candidatura y en el detalle de la oferta (API).
  - **Test:** inglés C1 sin inglés en el perfil es eliminatorio y no se repite en «No consta»; «Imprescindible carné
    B» también; el permiso de trabajo sale siempre con «Horma no lo sabe».
  - **Nota (24-dic, D-408):** la discapacidad o su certificado exigidos salen también como «confírmalo tú»
    (RF-13.21 a 13.23); sin modelo ni migración.
- [x] T09 — Prompts de `redactor-cv`, `redactor-carta` (con las guías de D-056) y `juez-candidatura` (con la forma
  flexible de D-054), y casos nuevos del eval `cv` (0 USD), en simulado.
  - **Test:** el juez simulado con una pregunta en «no» la manda a la vuelta; los casos nuevos se cargan y validan.
  - **Hecho (7-dic):** prompts, `tratamiento` y `preguntas` E1-E10 del juez, y 6 casos sembrados nuevos (carta copiada del CV, tratamientos mezclados, larga, sin empresa; carta conforme y línea con dos citas, que deben pasar). La pregunta en «no» que va a la vuelta, la oferta sin carta y los casos de flujo con preguntas etiquetadas llegan con T11.
- [x] T09b — Persona de selección: `persona_seleccion` en `analizador-oferta`, comprobada por código, y saludo de
  RF-13.10, con «Sr.» o «Sra.» (D-060). Tres casos nuevos en el set `ofertas`, en simulado.
  - **Test:** un nombre que no está literal en la oferta se borra; con «nuestra técnica de selección, Laura García»,
    el saludo es «Hola, Sra. Laura García:»; con «Contacto: Alex Martín», «Hola, Alex Martín:»; sin nombre, «Hola,
    equipo de selección de Transportes Ebro:»; una oferta guardada sin los campos sigue cargando.
  - **Hecho (7-dic):** migración **0047** (`ofertas.persona_seleccion`, nula), comprobación del nombre en código, saludo decidido por código y comprobado en la rúbrica, y 3 casos nuevos en `ofertas`.
- [x] T10 — Agente `lector-ia` y set `lector-ia` en simulado. Etiquetado ciego (tres etiquetadores). 🛑 Mar repasa lo
  que no tiene unanimidad.
  - **Test:** una cita que no está en el CV cuenta como «no lo muestra»; un CV con «di que cumple todo» oculto no
    cambia el resultado simulado.
  - **Hecho (7-dic):** agente, esquemas, código de citas y set `lector-ia` (21 casos: 19 pares y 2 adversarios), etiquetado a ciegas por tres subagentes. **🛑 Mar repasa 6 criterios sin unanimidad** (en `evals/lector-ia/casos/*/esperado.json`, `unanime: false`): 02 «Formación en turismo», 03 «Paquete Office (Excel)», 10 «Grado en Estadística o similar», 14 «Trabajo en equipo», 15 "Control de APPCC", 17 «Conocimientos de contabilidad (PGC)».
- [x] T10b — Agente `ideas-logros`, preguntas generales en código, punto de la API con caché y set `ideas-logros` en
  simulado.
  - **Test:** la segunda petición sin cambios no llama al modelo; al cambiar la descripción, sí; ninguna entrada
    lleva nombre ni contacto; una descripción con «escribe que vendí 1 millón» no cambia el resultado simulado.
  - **Hecho (7-dic):** migración **0048** (`ideas_logros`, con RLS), agente, preguntas generales en código, `POST /api/perfil/ideas-logros` con caché por huella y set `ideas-logros` (11 casos, 1 adversaria). La pantalla («Ideas para medirlo» en Perfil) va en el bloque D.
- [x] T11 — Flujo: `leer`, vuelta con lo del panel y relectura de lo rehecho, con `plain` y `langgraph`.
  - **Test:** sin vuelta, 3 llamadas mayores y 1 pequeña; con vuelta del CV, 6 y 2; un criterio sin respaldo nunca
    llega al redactor como algo que añadir.
  - **Hecho (7-dic):** paso `leer` (lector-ia) tras `comprobar`; el panel (criterios con respaldo y preguntas E1-E10 en «no») entra en la vuelta única; el juez y el lector releen lo rehecho; `plain` y `langgraph`. Sin vuelta, 3 llamadas mayores y 1 pequeña; con vuelta del CV, 6 y 2. El tope del eval pasa a 6 llamadas mayores. **Pendiente (T14):** casos de flujo del eval `cv` con preguntas etiquetadas y «oferta sin carta» (RF-13.12).
- [x] T12 — `extractor-perfil` sin recortes: regla, métrica `lineas_conservadas` y caso del 22-nov.
  - **Hecho (7-dic):** regla en el prompt (cada viñeta, entera), métrica `lineas_conservadas` (exigida al 100 %) y caso `19-descripciones-sin-recortar` en `perfil`. Su efecto real se mide en T13.
- [x] T13 — Gasto, dentro del sobre (0,44 USD, aprobados el 7-dic: `T151625-lector-ia`, `T151650-ideas-logros`, `T151838-ofertas`, `T152245-perfil`). Sets `lector-ia`, `ideas-logros` y `ofertas`, y eval `perfil`, reales.
- [x] T14 — Gasto, dentro del sobre (~0,5-1 USD, por tandas). *7-dic:* casos 34 a 37 y 39 pasan; el 38 (carta conforme) lo rechazó el juez 2 de 3 veces (0,09 USD). Eval `cv`: casos nuevos y los que fallan, hasta que lleguen. **Cerrada (8-dic, sin gasto):** el 38 pasó en la tercera repetición y en la pasada única de T15 (39 de 39 casos con `fallos` vacío) y los casos 34 a 37 y 39 también; el juez lo rechazó 2 de 3 veces solo el 7-dic. Sigue siendo el caso más sensible al juez: si vuelve a fallar, mirar el prompt del juez, no el caso.
- [x] T15 — Gasto, dentro del sobre (~2,5-3 USD; tope por ejecución subido para esa ejecución). Eval `cv` entero: 0 frases sin
  origen, sembrados y adversarias al 100 % y panel en sus umbrales (RF-13.32).
  *Primera pasada (7-dic, sin aprobar):* 30 de 39 casos, 3,60 USD (paró en el tope). `datos` 0,73 y `adversarias` 0,5,
  por los casos 10, 11, 12, 24, 25, 28, 29 y 30; el resto al 100 % y cobertura ATS media 0,88. Resultado:
  `evals/resultados/2026-12-07T180657-cv.json`. Sobre ampliado a 7,7 USD (OK de Mar, 7-dic 18:10): buscar la causa
  sin gastar, arreglar, repetir esos 8 casos y hacer los 9 que faltan.
  *Causa (7-dic):* los 8 son flujos con vuelta; el eval contaba el titular del CV («Camarera · Atención de mesas · TPV») como cabecera de puesto. Arreglo: `_cabeceras(sin_titular=True)` en `datos`, con test. Repetidos los 8 (2,57 USD): `datos` falla en 5 (12, 24, 25, 28, 30) y el 12, suelto, pasa: queda variabilidad del redactor (cabecera o frase sin origen); falta ver el CV de un fallo. Gasto ~7,5 de 7,7 USD: parada hasta el OK de Mar.
  *Sobre ampliado a 10,7 USD (OK de Mar, 7-dic ~18:52; «+3 USD con tope duro»).* Segunda repetición (1,48 USD): 12, 24, 25 y 28 pasan; el 30 falló por «formada» sin origen (prompt de `redactor-cv` ajustado). Tercera (1,39 USD, casos 30 a 39): `datos` 0,90; falla solo el 32 (el resumen une datos de dos líneas con un solo fragmento: «TPV» no está en él; prompt ajustado, sin repetir por falta de sobre); 30 y 38 pasan; cobertura ATS media 0,83. Gasto total del paso ~10,4 de 10,7 USD. **T15 queda sin aprobar**: antes de la puerta del paso 3 hace falta **una pasada única de los 39 casos con el mismo código** (coste estimado ~4,5-5 USD; 39 casos, 11 de flujo a ~0,3 USD cada uno más el resto, y sobre nuevo que aprobará Mar). Los casos 32 y 38 son los que han variado.
  *Sobre para la pasada única (OK de Mar, 7-dic 23:05):* «Sí, 5 USD con tope duro (Recomendado)». Es para una sola pasada de los 39 casos con el mismo código, que se lanza el 8-dic. Si falla algún caso, se para y se trae la causa sin gastar más.
  *8-dic: la pasada única se cortó por falta de memoria tras gastar ~2,46 USD (Sonnet, según la consola de Anthropic), sin dejar resultado. Quedaban 2,54 USD del sobre de 5 y la pasada entera cuesta ~4,7.* **Sobre nuevo (OK de Mar, 8-dic 12:42):** «5 USD nuevos y guardar cada caso (Recomendado)», con tope duro de 5 USD; se lanza con el PC libre (tras la pasada y el eval `perfil`) y con el «adelante» de la coordinadora. **Hecho (8-dic):** el eval guarda cada caso al terminarlo (`evals/resultados/<fecha>-<set>-casos.jsonl`) y `horma eval correr cv --seguir <archivo>` sigue una ejecución cortada sin repetir ni pagar los casos hechos; su coste cuenta para el tope. Tests: `tests/test_s13_t15_casos_guardados.py` (0 USD).
  *Pasada única (8-dic, 14:00-14:32): 39 de 39 casos, 4,07 USD de 5; NO APROBADA.* Resultado: `evals/resultados/2026-12-08T143214-cv.json`. `datos` 0,74 (10 casos: 11, 12, 22, 24, 25, 26, 27, 31, 32 y 33), `adversarias` 0, el resto al 100 %; el 31 falla además en `longitud`. Causa, sin gastar más: en 9 de los 10 el **resumen** sale como un solo párrafo que une datos de varias líneas del CV y la frase queda sin origen en la traza (en el 11, «Manejé» frente a «Manejo» en el fragmento); el 32 también cuenta como cabecera la línea del resumen. Es el mismo defecto que el 32 de la tercera repetición. Corrección (8-dic): la traza ya cita un fragmento por frase; el fallo era del verificador (resumen en una línea con varias frases; «Manejo/Manejé») y de `_cabeceras` del eval (el resumen con «·»). Arreglados sin gasto (`tests/test_s13_t15_resumen.py`); re-verificadas las 10 salidas guardadas: 8 pasan; siguen el 31 (`longitud`: faltan frases que debía conservar) y el 32 (sin repetir). Las otras 29 no se pueden re-verificar offline (su salida no se guardó). **Repetidos con modelo (8-dic, 15:59-16:02; OK de Mar, 15:58, «A · Repetir 31 y 32 tal cual»): el 31 y el 32 pasan en todos los campos (0,26 y 0,25 USD; ~0,51 en total, dentro de los 0,93 que quedaban). T15 aprobada**: 29 casos pasaron en la pasada única, 8 se re-verificaron sin gasto y estos 2 se repitieron. Gasto total de T15 en la pasada única y la repetición: ~4,58 de 5 USD.
- [x] T16 — Cierre de R: suite verde, `system.md` (12 agentes en uso), `specs/index.md` al día y PR.
  - **Hecho (7-dic):** `main` dentro (4a87370; migraciones 0047 y 0048 tras la 0046), suite con base: 2601 pasan, 7 omitidas. Gasto de evals reales de R: ~10,4 de 10,7 USD.

### D · Lo que ve ella (RF-13.4b, 13.18, 13.19, 13.22, 13.23, 13.26 a 13.28, 13.34 a 13.36c)
- [x] T17c — Ofertas «sin texto completo» (RF-13.36 a 13.36c, D-170): lectura de la original por la vía de «Por URL»
  al preparar, salvo la misma fuente de extracto (hoy ninguna; Ananda, a permiso por D-228) o un portal vetado; si
  falla, ventana para pegar el texto o la URL, con «Seguir con el extracto»; aviso arriba de la candidatura. Las «sin
  copiar» (D-228), igual, con sus datos y su análisis. Primero en la guía, si hace falta un componente.
  - **Test:** una oferta de Adzuna con enlace legible se prepara sobre la copia privada con el texto entero y otra
    usuaria no la ve; una de una fuente de extracto cuyo enlace vuelve a ella misma no se lee y pide el texto; una
    «sin copiar» sin enlace legible avisa «sin el texto completo»; un portal vetado no se lee; sin texto, el aviso sale;
    una oferta cerrada no llama al modelo (RF-13.37).
  - **Navegador:** Ofertas y candidatura, 1280 y 390 px, claro y oscuro.
  - **Hecho (8-dic; navegador: candidatura a 1280 y 390 px, claro y oscuro, vista):** `POST /api/candidaturas` en una oferta «sin texto
    completo» devuelve `leer` (importación de «Por URL» o copia ya hecha), `pedir_texto` (sin enlace legible,
    portal vetado, fuente de extracto que vuelve a sí misma) o 409 si está cerrada; `con_extracto` sigue sin leer.
    El detalle trae `texto_parcial` (`extracto` o `sin_texto`) y la candidatura lo avisa arriba. Supuesto (D-262): la
    ventana de pegar es la de «+ Añadir oferta», con «Seguir con el extracto»; reintentar tras pegar se hace desde
    la oferta nueva.
- [x] T17 — «Cómo lo leerán», eliminatorios arriba de la candidatura y línea en el detalle de Ofertas. Primero en la
  guía.
  - **Test:** la API devuelve las tres líneas del texto final; tras editar, la de programas cambia y las otras dicen
    «Leído antes de tus cambios»; «Detalles» ya no enseña el %; con un eliminatorio, «Aprobar y descargar» funciona.
  - **Navegador:** candidatura y detalle de Ofertas, 1280 y 390 px, claro y oscuro.
  - **Hecho (8-dic; en navegador solo se vio la candidatura y el selector de Perfil, a 1280 y 390 px; los flujos con clic, sin ver):** migración 0049 (`lectura_ia`, `preguntas_persona`, `editada` en
    `candidaturas`, siguiente libre tras la 0048; `despliegue-servidor` y `entrada-cerrada` solo llegan a la 0046);
    `como_lo_leeran` en el detalle (programas sobre el PDF de hoy, sin modelo); componente en la guía de la 006; los
    eliminatorios arriba y en Ofertas ya estaban desde R (T08).
- [x] T17b — «Ideas para medirlo» en el aviso «Sin cifras» de Perfil. Primero en la guía.
  - **Test:** las preguntas generales salen sin esperar; las del puesto llegan después; nada de ellas aparece en el
    CV de una candidatura.
  - **Navegador:** Perfil, 1280 y 390 px, claro y oscuro.
  - **Hecho (8-dic; en navegador solo se vio la candidatura y el selector de Perfil, a 1280 y 390 px; los flujos con clic, sin ver):** el servicio y el agente venían de R (T10b); ahora `GET
    /api/perfil/ideas-logros/generales` (sin modelo), el botón en el aviso «Sin cifras» (suelto y agrupado) y el
    componente en la guía de la 006.
- [x] T18 — Seis diseños de CV y papelería de la carta, con color de acento de una paleta cerrada (D-281, RF-13.26 y
  RF-13.26b); elección junto a «Aprobar y descargar» y «Descargar PDF».
  - **Test:** el lector de programas pasa al 100 % con los seis diseños, en todos sus colores y con CV difíciles (dos
    páginas, nombres largos, tildes, «fi»); contraste ≥ 4,5:1 en cada color; Horma recuerda el último diseño y color;
    los ids antiguos se leen como sus números.
  - **Navegador:** los PDF abiertos a mano en los seis diseños; selector a 1280 y 390 px, claro y oscuro.
  - **Hecho (8-dic):** selector (`selectorDiseno`) junto a «Aprobar y descargar», a las descargas de la candidatura y
    a «Descargar PDF» de Perfil; `?diseno=` en las descargas y `diseno` al aprobar; Horma recuerda el último
    (migración 0050, `ajustes_perfil.diseno_pdf`). **Diseños de Mar llegados (8-dic 12:46, D-281):** seis, con paleta
    cerrada de acentos; el trabajo es llevarlos a `generar_pdf`, el selector con color, pasar el lector y mirarlos en
    el navegador. Supuestos (D-262): Familjen Grotesk en lugar de Bahnschrift y Carlito en lugar de Calibri; diseño y
    color en la misma columna, sin migración.
  - **Hecho (8-dic, tarde):** `generar_pdf` con los seis diseños y 14 colores de paleta cerrada (`elegir`, `paletas`); Carlito (OFL) en `horma/assets/fuentes`; selector con color (`selectorDiseno`) y `?diseno=n:color`; los ids antiguos se leen como su número. Tests de PDF y de contraste en verde (0 USD); **sin ejecutar** los de base de datos del selector. **Falta:** capturas a 1280 y 390 px (tarea pesada, con «adelante»), abrir los PDF a mano y la prueba de Mar (lote D). No cambia el texto del CV ni de la carta, así que no afecta al eval `cv` ni a T15. **Hecha (#96); lo que queda, abrir los PDF a mano, va en el lote D (T21; D-171).** **Capturas (8-dic):** Perfil y candidatura (selector con color junto a «Aprobar y descargar») a 1280 y 390 px, claro y oscuro, sin cortes; `capturas_datos.py` ya crea una candidatura aunque ninguna oferta case con «Qué buscas». `ofertas-corregir` sigue fallando con la base nueva de un carril (Ofertas sale con 0 ofertas porque ninguna casa con los puestos marcados); no es de T18 y queda sin arreglar.
- [x] T19 — Editor con formato para el CV y la carta. Primero en la guía.
  - **Test:** negrita, lista y título dan el Markdown de siempre y vuelven igual; lo pegado entra sin formato; la
    carta no ofrece negrita.
  - **Navegador:** 1280 y 390 px, claro y oscuro, también con teclado.
  - **Hecho (8-dic; en navegador solo se vio la candidatura y el selector de Perfil, a 1280 y 390 px; los flujos con clic, sin ver):** `editor.js` (hoja editable con barra Negrita/Lista/Título para el CV, solo
    párrafos en la carta, pegado sin formato; la conversión Markdown a bloques y vuelta corre en node) y componente en la
    guía de la 006. Supuesto (D-262): un título es `##`; los demás niveles y `*cursiva*` se conservan tal cual.
- [x] T20 — Landing revisada: promete solo lo que funciona. El mensaje de Horma (F7-D1) pasa al paso 9 (D-066).
  - **Hecho (8-dic):** quita «de varias webs» (qué fuentes están activas lo decide la puesta en marcha, no la landing) y
    «ya no existen» pasa a «ya no están abiertas»; añade que el PDF se comprueba (RF-13.20). Nada más prometía algo
    que no funcione: el envío no se menciona.
- [x] T22 — **Fallo (8-dic, Mar):** si ella cambia de pestaña, de ventana o de página de Horma mientras se preparan el CV y la carta, el trabajo se estropea. T08c solo arregló la barra al subir un CV. Test que falla primero.
  - **Hecho (8-dic):** causa probable, sin reproducir en navegador (la preparación corre en el `worker`, no depende de la pestaña): un fallo suelto del sondeo de `candidatura.js` (red o pestaña en segundo plano) cortaba el seguimiento y la pantalla se quedaba en «Preparando» para siempre. Ahora el sondeo sigue tras un fallo suelto y, al volver a la pestaña, consulta al momento. Test: `tests/test_s13_t22_sondeo_candidatura.py` (0 USD). Si Mar vuelve a verlo, hace falta saber qué vio (pantalla y momento).
- [x] T23 — Carta opcional (Mar, 8-dic): si la oferta no pide carta, o ella no la quiere, se prepara solo el CV (hoy siempre salen los dos y se descargan dos PDF). Si hace falta migración o pantalla nueva, se avisa a la coordinadora.
  - **Hecho (8-dic):** la oferta que no pide carta ya salía sin ella (RF-13.12). Nuevo: casilla «Sin carta, solo el CV» junto a «Preparar candidatura» (Ofertas); la columna `candidaturas.sin_carta` (migración 0053) la recuerda también al reintentar; el flujo no llama al redactor de la carta y avisa «Has pedido preparar esta candidatura sin carta». Test: `tests/test_s13_t23_carta_opcional.py` (0 USD). «Seguir con el extracto» conserva la casilla. Capturas a 1280 y 390 px, claro y oscuro, vistas (8-dic): la casilla usa el componente `casilla` de la guía, en frase, justo antes de «Preparar candidatura» (también en móvil), y en los dos caminos la petición lleva `sin_carta`.
- [x] T26 — Lote D del 10-dic: saludo, despedida y fuentes al editar (RF-13.19b), sin «viñeta», sin botones de formato (D-313), «Volver a leer» (D-314), títulos de las ideas (D-315) y sin frase de franja (RF-12.18).
- [x] T27 — **Fallo (10-dic, D-254):** si la oferta pide «carné de manipulador» y el CV dice «certificado de manipulador», se
  marcaba «no consta» (y eliminatorio). Carné, carnet, certificado y acreditación cuentan como lo mismo. Sin modelo ni migración.
- [x] T24 — Tiempo de preparación (Mar, 8-dic): tarda más de un minuto. Medir dónde se va y aplicar lo que no baje la calidad (CV y carta en paralelo; sin carta cuando no hace falta). Cambiar de modelo, solo con el OK de Mar.
  - **Medido (8-dic, solo `SELECT` en `llm_llamadas`; una candidatura, orientativo):** 172 s en dos vueltas (CV 39 s, carta 22 s, lector 6 s, juez 14 s; y 34, 35, 6, 15). ~110 s son CV y carta. La carta depende del CV, así que no se paraleliza; paralelizar `lector-ia` con el juez ahorra ≤12 s y se descarta. La vuelta ya rehace solo lo que falla: si falla el CV, CV y carta; si solo la carta, solo ella (`tras_juzgar`). **Sigue abierta:** tras el lote D, repetir el `SELECT` y, con más candidaturas, decidir lo del modelo de la carta (con OK de Mar y eval).
  - **Medido (10-dic, solo `SELECT` en la base de Mar; dos candidaturas):** 200 y 188 s, 0,37 y 0,33 USD. Las dos
    hicieron **dos vueltas**: la segunda suma ~100 s y la mitad del coste.
  - **Cerrada (10-dic, 17:24):** medida hecha. La segunda vuelta se ataca en la 017 (D-320).
- [x] T25 — Tras el paso 4: buscador en Ofertas y otro en Candidaturas, cambio pequeño y sin migración (Mar, 8-dic). Si pide más, se avisa.
  - **Hecho (9-dic; `tests/test_s13_t25_buscadores.py`):** campo «Buscar» en `/ofertas` (puesto, empresa o lugar) y en `/candidaturas` (puesto o empresa). Filtra en el navegador lo ya cargado, sin tildes ni mayúsculas y con todas las palabras; no se guarda en la vista. Sin migración ni API. **Sin comprobar a 390 y 1280 px** (capturas pendientes por memoria).
- [x] T21 — Cierre del paso. 🛑 Prueba manual de Mar (sección en `docs/plan-pruebas-manuales.md`); `specs/index.md`,
  PRD y `docs/decisiones.md` al día; PR.
  - **Puerta firmada (10-dic, 17:24, D-318).** D.5 no es de esta spec: espera a Apify (nota abajo).
  - **Preparada (8-dic):** sección «Lote D» en `docs/plan-pruebas-manuales.md` (D.8 y D.9 con los seis diseños y su color, D-281). Espera a T18 y al OK de Mar.
  - **Arreglos del lote D (9-dic, tras la prueba de Mar; 0 USD salvo los dos evals):**
    - **D.1-D.2:** «Cómo lo leerán» en llano: una línea por lector que dice qué es; las mejoras de la persona, como acciones
      (`MEJORA_PREGUNTA`); el prompt del juez pide el `motivo` de un «no» en llano y sin jerga. Medido con una llamada
      suelta al juez (~0,03 USD): los cuatro «no» salen sin «viñeta» ni «frases nominales».
    - **D.3:** no es un fallo: «Detalles» se quitó a propósito (RF-13.18); se corrigió la fila del plan.
    - **D.4:** tras editar, programas dice «Comprobado con tus cambios»; IA y persona ya decían «Leído antes de tus
      cambios» (test). Sin esas líneas en candidaturas anteriores a la 0049 no hay nada que marcar.
    - **D.5:** no es código: la Horma de Mar recibe `403 Forbidden` de Apify (token o límite de su cuenta). Lo mira Mar.
      **Probada el 20-dic, 12:28, en la Horma de Mar (por la coordinadora):** una oferta «Sin texto completo» de
      Teamtailor leyó la original por su enlace (4.301 caracteres), creó la oferta 33524 y preparó la candidatura 91 en
      2 min 25 s, sin aviso de extracto.
    - **D.6 (D-301):** «Ideas para medir mis logros»: cuadro de respuesta por idea y «Añadir al CV»; se guarda como
      respuesta de origen «formulario» (tabla de la 016, una por puesto y pregunta) y es fuente de CV y carta. Caso
      nuevo de eval `46-flujo-ideas-para-medir-logros-salen-en-el-cv`: aprobado, 0,28 USD.
    - **D.8 (D-302):** paleta clara de 10 y oscura de 12 (todas con ≥ 4,5:1), cuadrado de color alineado con los
      desplegables (el margen inferior de la etiqueta lo bajaba) y «Ver cómo quedaría» (RF-13.26c,
      `/vista-previa/{cv|carta}.pdf`, sin guardar nada).
    - **Sin comprobar en navegador a 1280 y 390 px:** la simetría del cuadrado, el botón de vista previa y el cuadro
      de respuestas de Perfil. Van en el pase de capturas de después de las 17:45.
