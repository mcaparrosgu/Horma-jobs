---
type: tasks
title: simplificacion — Desglose de tareas
description: Tareas pequeñas y comprobables de la simplificación, por bloques S1-S11 (S11, firmado el 12-dic). Cada una empieza con un test que falla; las de pantalla se comprueban a 1280 y 390 px, en claro y en oscuro.
tags: [tareas, simplificacion, frontend, flujos, costes, arquitectura]
status: active
sources: [./plan.md]
generated: { at: 2026-11-21 }
verified: { by: human, at: 2026-12-12 }
stale_after: null
---

# simplificacion — Tareas

El estado de cada bloque está en [specs/index.md](../index.md); aquí solo van las casillas.

### S0 · Spec
- [x] T01 — Aclaraciones y spec 010.
- [x] T02 — Plan y tareas.
  - **Test:** Mar los lee y los firma (`verified`).

### S1 · Palabras y menú (RF-10.1, 10.2, 10.6, 10.7)
- [x] T03 — `textos.js` y test de palabras prohibidas.
  - **Test:** el test estático falla con «nota», «CV base», «Apify», «Mar»… fuera de `textos.js`; `estadoVisible`
    da los seis estados de RF-10.7.
- [x] T04 — Menú de tres pestañas y Admin con `comun.js`.
  - **Test:** tres pestañas (más Admin solo para administradoras); `ingesta.js` y `costes.js` sin copias de
    utilidades.
- [x] T05 — Landing con Google directo y redirecciones.
  - **Test:** `/entrar`, `/recomendadas`, `/anadir-oferta` → 308; `/` con sesión → `/ofertas` (o `/perfil`
    sin perfil); «Cómo empezar» en tres pasos y sin «CV base».
- [x] T06 — Ofertas: renombrado, ventana «Añadir oferta» y aviso sin perfil.
  - **Test:** `/ofertas#anadir` abre la ventana; una oferta pegada aparece con «Añadida por ti»; sin perfil se
    ve el texto de RF-10.6c.
  - **Navegador:** Ofertas y la ventana a 1280 y 390 px, en claro y en oscuro.
- [x] T07 — Textos de la usuaria: compatibilidad, estado único, sin textos internos.
  - **Test:** el test de T03 en verde; Candidaturas y el detalle enseñan el estado visible.
  - **Navegador:** Candidaturas y Candidatura a 1280 y 390 px, en claro y en oscuro.
- [x] T08 — Cierre de S1: prueba manual de Mar y PR.

### S2 · Candidatura sin CV base (RF-10.3)
- [x] T09 — Flujo y redactor sin CV base: `elegir` sin CV base; fuentes, solo el maestro; `redactor_cv` con
  `longitud` y condensación; el worker pasa `longitud_cv`; casos nuevos en `evals/cv`.
  - **Test (simulado):** el flujo redacta con solo el maestro; `comprobar` acepta frases del maestro y rechaza
    una inventada. **Real:** eval `cv` en umbral.
- [x] T10 — Servicio y candidaturas antiguas.
  - **Test:** `crear` sin CV base no da 409; una candidatura con `cv_base_id` recalcula avisos con él.
- [x] T11 — Quitar `/cv-base` (si T09 pasa) o dejar el respaldo (si no).
  - **Test:** `/cv-base` → 308 a `/perfil`; los endpoints de CV base dan 404; las tablas siguen.
- [x] T12 — Cierre de S2: prueba manual de Mar (usuaria nueva: sube CV y prepara candidatura) y PR.

### S3 · Avance y subida (RF-10.8, RF-10.5 subida)
- [x] T13 — Indicador de avance en la guía y en la cabecera. *(Retirado en S7 por T32: el avance va en su pantalla.)*
  - **Test:** `/api/tareas/activas` sin `tipo` da las tareas de la usuaria con su URL; otra usuaria no las ve.
- [x] T14 — Subida al elegir el archivo.
  - **Test:** el `change` sube con `clase=fuente`; no hay botón «Subir CV» en el estado vacío.
- [x] T15 — Cierre de S3: prueba manual de Mar y PR.

### S4 · Perfil en una pantalla (RF-10.4, RF-10.5)
- [x] T16 — `GET /api/perfil/cv.pdf`.
  - **Test:** da `application/pdf` con el nombre y una experiencia del perfil; otra usuaria o sin perfil, 404.
- [x] T17 — Perfil: estado vacío, cinco bloques, «Por resolver», una sola elección de longitud, clases «CV» y
  «Carta». *(Revisado en S7, T36.)*
  - **Test:** orden de RF-10.5b; cada elemento de «Por resolver» con dos acciones; `estetico` nuevo → 422; un
    estético antiguo se lista.
  - **Navegador:** Perfil vacío y lleno a 1280 y 390 px, en claro y en oscuro.
- [x] T18 — Cierre de S4: prueba manual de Mar y PR.

### S5 · Ahorro (RF-10.9, RF-10.10, RF-10.11c)
- [x] T19 — `analizador-oferta` (RT-01) y `procesar_oferta` con una llamada, con el ajuste `HORMA_OFERTA_UN_AGENTE`.
  - **Test (simulado):** una llamada con el ajuste activo, tres sin él. **Real:** `ofertas` y `red-teaming` en
    umbral; si no, el ajuste queda en `false`.
- [x] T20 — Presupuesto diario único.
  - **Test:** con 1 USD gastado, ningún tipo se encola (429 `presupuesto`); el tope de cada tarea es el
    restante; una oferta propia queda pendiente y se procesa cuando vuelve a haber presupuesto.
- [x] T21 — Caché de la compatibilidad (migración `0022`) y `clasificar_perfil` solo si hace falta.
  - **Test:** editar el resumen no vuelve a puntuar ni a clasificar; editar una experiencia sí; el relleno da
    huella a las filas anteriores.
- [x] T22 — Precios oficiales del modelo.
  - **Test:** `config.py` sin «ESTIMADOS» y con la fecha de consulta.
- [x] T23 — Cierre de S5: prueba manual de Mar (Admin › Costes: una oferta = una llamada) y PR.

### S6 · Orden interno (RF-10.11)
- [x] T24 — Solo los servicios encolan; routers sin repositorios; contrato de import-linter.
  - **Test:** `lint-imports` pasa; la suite sigue verde.
- [x] T25 — Tabla `ENCADENADOS` en el worker.
  - **Test:** los encadenados siguen pasando (perfilar → estilo y puntuar_propias; procesar_oferta →
    puntuar_propias; clasificar_perfil → puntuar_propias).
- [x] T26 — Aparcar `clasificador-respuesta` y `generador-cv-base`; borrar `extraer_oferta`; `langgraph` por
  defecto.
  - **Test:** no se pueden encolar desde la web; la CI no corre sus sets; sin `HORMA_FLOW_IMPL`, `candidatura`
    usa LangGraph.
- [x] T27 — Coherencia: `system.md`, `specs/index.md`, README; en las specs 002, 003, 005, 008 y 009, los
  requisitos de «Requisitos que sustituye» marcados como sustituidos por la 010.
- [x] T28 — Cierre de S6: suite verde y PR.

### S7 · Correcciones tras la prueba (RF-10.3g, 10.4d, 10.5c, 10.6e, 10.8, 10.13, RF-6.4b)
- [x] T29 — Spec, plan y tareas de S7.
- [x] T30 — «Por resolver» con el desplegable «Avisos»: «Corregir»/«Añadir» y «Dar por visto».
  - **Test:** Perfil tiene `details` «Avisos» dentro de «Por resolver»; ningún texto dice «Está bien así».
- [x] T31 — Avisos agrupados en tres grupos, en la candidatura y en Perfil.
  - **Test:** 20 requisitos ausentes dan 1 aviso «No consta»; 4 experiencias sin cifras, 1 aviso con 4; «Dar por
    visto» del grupo marca las 4; una candidatura antigua sin `tipo` se ve en «Revisa»; sin avisos, no hay panel.
  - **Navegador:** Candidatura y Perfil a 1280 y 390 px, en claro y en oscuro.
- [x] T32 — Una sola barra: fuera el indicador de la cabecera; barra con % en Perfil al leer el CV.
  - **Test:** ninguna página pinta `.indicador-avance`; Perfil usa `barraAvance` con `tipo=perfilar`.
- [x] T33 — Términos excluidos al final de «Qué buscas».
  - **Test:** en `ofertas.html`, `grupo-excluidos` va después de «Condiciones» y antes de «Guardar y buscar».
- [x] T34 — Diseño sobrio del PDF (CV y carta) y la carta como párrafos en «Ver».
  - **Test:** el PDF se abre; su texto extraído trae nombre, secciones y fechas en orden; la carta sin
    negritas; los PDF guardados de candidaturas antiguas se siguen sirviendo. Mar ve una muestra.
- [x] T35 — Carta que suena humana: prompt de `redactor_carta` reescrito con la estructura de RF-10.3g y un ejemplo,
  y casos de carta en `evals/cv`.
  - **Test (simulado):** el prompt trae la estructura de RF-10.3g y el ejemplo cumple `verificar_trazabilidad`.
    **Real:** eval `cv` en umbral y una candidatura que Mar lee.
- [x] T36 — Repaso de simetría de todas las pantallas de la usuaria. *(Hecha a 1280 px; 390 px, hecho el 30-dic en `repaso-390`, con las capturas de la CI.)*
  - **Navegador:** Perfil (vacío, leyendo, lleno), Ofertas, Candidaturas y Candidatura a 1280 y 390 px, en claro
    y en oscuro, mirando a propósito alineación y alturas.
- [x] T37 — Cierre de S7: plan de pruebas, coherencia (spec, `index.md`, README) y prueba de Mar.

### S8 · Correcciones de la pasada del 22-nov (RF-10.14 a 10.14r, RF-5.3i, 10.4e, 10.6i, 10.8c, 10.16, 10.17)
- [x] T38 — Spec, plan y tareas de S8.
- [x] T39 — Puestos con género (RF-10.14p).
  - **Test:** «Jefe de sala» casa con «Jefe/a de sala», «Jefa de sala» y «Jefe(a) de sala», y no con «Jefe de
    cocina»; «Auxiliar administrativo/a» casa con «Auxiliar administrativa»; `contar_por_puesto` cuenta igual;
    la migración recalcula `titulo_norm`.
- [x] T40 — Lista vacía con motivo (RF-10.14q) e ingesta atascada (RF-10.14r).
  - **Test:** con puestos marcados y ninguna oferta, Ofertas enseña el texto de RF-10.14q; una ejecución «en
    curso» de hace 31 min se cierra como error al reclamar otra; una de hace 5 min, no.
- [x] T41 — `perfilar` conserva lo que escribió la usuaria (base de T42).
  - **Test:** un perfil con una experiencia y una habilidad de origen `usuaria`, al subir otro CV, las mantiene
    en la versión nueva.
- [x] T42 — Borrar un CV rehace el perfil (RF-10.14).
  - **Test:** con dos CV, borrar uno encola `perfilar` solo con el otro y la versión nueva no tiene datos con su
    `cv_id`; borrar el último deja Perfil en «Sube tu CV» y las candidaturas siguen abriéndose; sin presupuesto,
    el CV se borra y el perfil se rehace al día siguiente; la confirmación trae el texto nuevo.
- [x] T43 — Detectar CV o carta (RF-10.14b).
  - **Test:** los dos CV y la carta de `pruebas-manuales/pasada-22nov/` se clasifican bien (sin modelo); un texto
    ambiguo da «duda»; cambiar la clase de carta a CV encola `perfilar`. Sin selector de clase en «Subir archivo».
- [x] T44 — Un resumen y un titular por CV (RF-10.14d).
  - **Test (simulado):** con dos CV, el perfil guarda los dos resúmenes con su origen; «Sin resumen» solo sale si
    ninguno tiene; «Tu CV completo» usa el del CV más reciente; el redactor recibe los dos. **Real:** eval `cv` en
    umbral, si se tocó el prompt.
- [x] T45 — Ver DOCX y respuesta con lo que cambió (RF-10.14c, 10.14e).
  - **Test:** «Ver» de un DOCX devuelve su texto y el aviso; «Descargar original», el archivo con su tipo; otra
    usuaria, 404. Guardar una respuesta devuelve el campo y el valor nuevos.
- [x] T46 — Perfil: sin versión, Formación con cursos, nombre, hueco y fechas (RF-10.14f-j).
  - **Test:** ninguna página pinta «versión»; Formación tiene «Cursos y certificados»; el hueco pregunta
    «¿Fue un empleo u otra cosa?»; las fechas se ven y se escriben como MM-AAAA y se guardan como AAAA-MM.
- [x] T47 — «Corregir» por experiencia en «Sin cifras», con ejemplos (RF-10.14k).
  - **Test:** un aviso con tres experiencias trae tres «Corregir»; cada uno abre la caja «Modificar» de la suya.
- [x] T48 — Cómo escribes y ayudas «?» (RF-10.14l, 10.14m).
  - **Test:** «Usas» y «Evitas» en `<ul>`; «Evitas» vacío con su texto; etiqueta según el origen; el componente
    «Explicación plegable» en la guía y en las cuatro pantallas; textos de C2 y C8 en `textos.js`.
- [x] T49 — Un solo mensaje a la vez y PDF sin páginas sueltas (RF-10.14n, 10.14o).
  - **Test:** al subir un CV, Perfil no pinta a la vez la barra y «CV subido…»; el PDF del CV completo de la pasada
    no tiene ninguna página con menos de tres líneas.
  - **Navegador (T46-T49):** Perfil, Ofertas, Candidaturas y Candidatura a 1280 px, en claro y en oscuro; 390 px si
    la herramienta lo permite (si no, se dice).

#### Correcciones de la prueba H-I
- [x] T54 — Barras que se rellenan en lima y conservan su punto al repintar (RF-10.8c).
- [x] T55 — Filtro por vocabulario de empleo: un texto sin él (p. ej., una receta) se rechaza sin analizarlo (RF-5.3i).
  - **Test:** `test_texto_largo_sin_vocabulario_de_empleo_se_rechaza`; las ofertas guardadas y los casos de los evals
    pasan.
- [x] T56 — `/ofertas#anadir` abre la ventana también desde Ofertas (RF-10.6i).
- [x] T57 — «Información adicional» y avisos de formato en llano (RF-10.16); migraciones 0026 (recompone maestros) y
  0028 (reescribe avisos guardados).
- [x] T58 — PDF `cv_nombre_puesto_empresa.pdf` (RF-10.4e).
- [x] T59 — «Estado» y «Me han contratado» con su Ventana (RF-10.17); migración 0027.

#### Correcciones de la pasada J-P
- [x] T60 — «No consta en tu CV» solo con lo que falta (RF-10.13): en `medir_ats`, una palabra clave corta exige
  todas (nivel de idioma igual o mayor; las cifras y «o superior/similar» no cuentan; «A o B» y «A; se valorará B» se
  respaldan con uno de los dos; «formación» no cuenta como palabra pedida) y una frase de 4 o más palabras la juzga
  el redactor.
  - **Test:** `test_s8_t60_huecos_falsos.py` (los 4 requisitos de Irene ya no son hueco; «Excel avanzado» e «Inglés C1» sí).
- [x] T61 — El nombre que editó ella manda sobre el del CV al rehacer el perfil (RF-10.5f, RF-10.14).
  - **Test:** `test_s8_t41_conserva_lo_de_la_usuaria.py`.
- [x] T62 — Eliminar una carta o el último CV lo dice en su idioma (RF-10.14): diálogo, etiqueta y aviso.
  - **Test:** `test_s8_t42_borrar_cv_rehace_perfil.py`.

#### Correcciones finales
Lo demás de la pasada no se arregla aquí: los falsos «Dato dudoso», los recortes del extractor y «manejo de
ordenador» como hueco van a la spec 013; el coste de editar el perfil, a la 012; «sin límite» en Admin, a la 014; los
avisos de presupuesto, a la 017. Ver el [PRD](../prd.md), sección 4.
- [x] T63 — «Valenciano» en el CV maestro y en las ofertas: `componer_cv_maestro` escribe «Valenciano» si el idioma es
  `ca` y su `origen.fragmento` dice «valenci» (si no, «Catalán»); `normalizar_oferta` añade «valenciano valencià» a `ca`.
  - **Test:** `ca` con fragmento «Valenciano: C1» da «Valenciano C1» en el maestro; con «Catalán: B2», «Catalán
    B2»; una oferta que pide valenciano no sale en «No consta» si el perfil tiene `ca`.
- [x] T64 — «No consta» sin duplicados ni texto interno (RF-10.13): en `flows/candidatura.py`, los huecos del redactor y
  los de `medir_ats` se comparan por una clave normalizada (sin paréntesis, sin tildes, en minúsculas) y por
  inclusión; de los huecos del redactor se quita el paréntesis con texto interno (p. ej., «según la taxonomía»).
  - **Test:** «PMS (…según la taxonomía…)» y «pms» dan un solo «PMS»; ningún hueco contiene «taxonomía».
- [x] T65 — Barra y Perfil sin parpadeo (RF-10.8c, RF-10.14n): `perfil.js` conserva el nodo de la barra al repintar
  mientras la tarea siga activa (como T54) y no pinta «Sube tu CV» hasta tener la respuesta de `/api/perfil`.
  - **Test:** estático: la barra se crea una vez y se reutiliza; el estado vacío solo se pinta tras la respuesta.
    **Navegador:** subir un CV y ver la barra continua hasta «Listo», a 1280 y 390 px, en claro y en oscuro.
- [x] T66 — Saludos de la carta con la puntuación correcta (RF-3.6, lista cerrada): la lista de
  `verificar_trazabilidad.py`, el prompt de `redactor_carta` (lista y ejemplo) y los casos de `evals/cv` usan coma tras
  «Hola» y dos puntos al final: «Hola, equipo:», «Estimado equipo de selección:», «Estimados señores:», «Buenos
  días:». La comprobación sigue aceptando las formas antiguas, para no avisar en cartas ya guardadas. Despedidas, sin
  cambios. El nombre de la empresa en el saludo, en la spec 013.
  - **Test:** el prompt y sus ejemplos solo traen formas nuevas; una carta con «Hola, equipo:» pasa la comprobación.
    **Real:** el eval `cv` de T50.
- [x] T67 — El eval simulado informa 0 USD.
  - **Test:** `horma eval correr ofertas --simulado` da coste 0.
- [x] T50 — Cierre de S8: eval `cv` real (cubre T44 y T66), prueba de cierre de Mar (subir y borrar CV, T59, T62-T66),
  presupuesto diario de vuelta a 1 USD, suite verde, `index.md` al día y PR.

### S9 · «Corregir explicación» amplía la información (RF-10.15)
Tests en `tests/test_s9_t51_t53_informacion_nueva.py`.
- [x] T51 — Campo «Información nueva sobre ti» y ayuda (RF-10.15, 10.15e).
  - **Test:** `POST /api/matches/{id}/correccion` guarda `informacion`; sin ella sigue valiendo; otra usuaria, 404.
- [x] T52 — La información llega a las candidaturas nuevas como una fuente más, sin tocar los prompts (RF-10.15b).
  - **Test (simulado):** el redactor, el juez y la trazabilidad la reciben en una candidatura nueva y no en una ya
    preparada; una frase con un dato que no está ni en el perfil ni en la información da error de trazabilidad.
- [x] T53 — Preguntar y revisar en Perfil (RF-10.15c-d).
  - **Test:** «No» no toca `por_resolver`; «Sí» añade la propuesta; el perfil no cambia de versión hasta
    confirmarla; confirmar aplica «desfasadas». **Navegador:** Ofertas y Perfil a 1280 y 390 px, claro y oscuro.
- [x] T68 — Cierre de S9: migración `0029`, suite verde con base de datos, prueba de Mar y PR.

### S10 · Subir varios documentos a la vez (RF-10.18 a 10.18i)
- [x] T69 — Aclaraciones, spec, plan y tareas de S10.
  - **Test:** Mar los lee y los firma (`verified`).
- [x] T70 — `subir_lote` y `POST /api/cv/lote`: hasta 5, válidos guardados y fallidos con motivo (RF-10.18, 10.18b, 10.18c).
  - **Test:** tres archivos válidos dan tres filas; con uno de formato no admitido, uno de más peso y uno ilegible,
    se guardan los válidos y `fallidos` trae nombre y motivo de cada uno; 6 archivos → 422 con el texto de
    RF-10.18b y ninguna fila; un lote de uno funciona; otra usuaria no ve los documentos.
- [x] T71 — Repetidos por contenido (RF-10.18d).
  - **Test:** dos archivos idénticos en el lote dan una fila y un `repetido`; uno idéntico a otro ya subido (con
    otro nombre) no se guarda ni encola `perfilar`; mismo nombre y contenido distinto sigue la regla de `NombreRepetido`.
- [x] T72 — Un solo `perfilar` por lote y archivos guardados sin presupuesto (RF-10.18f, 10.18g).
  - **Test:** tres CV y una carta encolan una tarea `perfilar` y reservan una versión; solo cartas, ninguna; con
    el presupuesto agotado, las filas y los archivos quedan guardados, la respuesta dice `perfil: "aplazado"` y
    `rehacer_aplazados` encola al volver a haberlo; subir un solo CV sin presupuesto también lo guarda.
- [x] T73 — Dudosos: una sola pregunta al final (RF-10.18e).
  - **Test:** con dos claros y dos dudosos, la primera llamada guarda dos, devuelve los dos dudosos y no encola;
    la segunda, con `clases`, guarda los dos y encola un único `perfilar`; cerrar la pregunta encola con los
    claros y no guarda los dudosos; estático: `#pregunta-clase` pinta un `select` «CV / Carta» por dudoso y un
    solo «Continuar».
- [x] T74 — Pantalla: selector múltiple en «Sube tu CV» y «Subir archivo», una barra y un mensaje (RF-10.18, 10.18h, 10.18i).
  - **Test:** estático: los dos `input[type=file]` llevan `multiple` y los dos textos dicen «hasta 5 archivos»;
    `perfil.js` envía todos los archivos en una llamada, crea la barra una vez («Leyendo N archivos») y la
    reutiliza; el resultado sale en un solo mensaje; textos en `textos.js`; test de palabras prohibidas en verde.
  - **Navegador:** Perfil vacío y lleno, con lote, pregunta y mensaje final, a 1280 y 390 px, en claro y en
    oscuro, mirando alineación del selector y de la pregunta (RF-6.4b). Si no se puede comprobar, se dice.
- [x] T75 — Cierre de S10: prueba de Mar (un lote con CV, carta, repetido y fallido), suite verde, `index.md` al día
  y PR.

### S11 · Lo que sobra (RF-10.19 a 10.23; F26, D-354 y D-356)
**Firmado por Mar el 12-dic** (D-358). Construye Sonnet. Cinco ramas, un PR cada una,
enteras y sin parar salvo en las 🛑; de dónde sale cada una y cuándo se fusiona, en el plan, «Ramas, orden y cruces»:
lo que usa la ingesta o cruza con #1 y #2, tras cerrar T50 (16-dic). Cada PR lleva su parte de la tabla
«Documentación» del [plan](./plan.md). 0 USD: todo con el proveedor simulado.

- [x] T76 — 🛑 Mar firma S11 por su resumen de una página: constitución y RT-12, borrar las cuatro tablas (no se
  deshace) y rehacer los PDF aprobados. *(Firmado el 12-dic, D-358; el calendario, orden de trabajo, en el plan.)*

#### `previas-s11` (desde ya; se fusiona al acabar)
- [x] T80 — «Descargar mis datos» con los PDF que falten (RF-10.19e).
  - **Test:** una aprobada sin PDF guardado da `cv.pdf` y `carta.pdf` en el ZIP, con su nombre; sin carta, solo el CV;
    una sin aprobar, ninguno.
- [x] T85 — El fallo del caso 12 del eval `cv`, en un test sin modelo (RF-10.20f, S11-9).
  - **Test:** «Tengo inglés B1» con «Inglés B1» en el maestro. Si el arreglo del verificador es de pocas líneas, entra
    con la suite en verde; si no, el test queda como fallo conocido y se dice aquí.
    **Hecho (12-dic):** «tengo» ya no se exige en las frases cortas; el dato sí. El eval real no se ha vuelto a medir.

#### `un-agente-oferta` (desde ya; se fusiona tras T50)
- [x] T89 — `SalidaAuditor` sale de `auditor-oferta`, y la simulación de los tests pasa a una sola respuesta, con una
  función común en `tests/conftest.py` (RF-10.20).
  - **Test:** los ~28 archivos, en verde con el camino de producción y sin cambiar lo que comprueban; `oferta_un_agente`
    y el interruptor de `conftest.py`, fuera.
- [x] T90 — Fuera los tres agentes y `HORMA_OFERTA_UN_AGENTE` (RF-10.20).
  - **Test:** `procesar_oferta` hace una llamada; los sets `ofertas` y `red-teaming`, simulados, en verde;
    `agente correr extractor-oferta` dice que ya no existe y cuál lo sustituye.
- [x] T84 — Un cliente de Anthropic por clave (RF-10.23b).
  - **Test:** dos llamadas seguidas crean un cliente; con otra clave, otro; el tiempo máximo y los reintentos no cambian.

#### `sin-langgraph` (desde ya, sobre `gasto-pantallas`; se fusiona tras T50)
- [x] T77 — El test que falta: aprobar una candidatura preparada antes del cambio (RF-10.19b, 10.19c).
  - **Test:** con una candidatura preparada, editada y con diseño, aprobar guarda un PDF en el que se leen el texto
    editado, el nombre y el contacto, con el diseño elegido. **Falla hoy** con `langgraph` (es el fallo real). Sin
    aprobar, no hay PDF. Con la oferta borrada, se aprueba y el título es «oferta».
- [x] T78 — Fuera LangGraph: `grafo.py`, `checkpointer.py`, `impl`, `hilo`, `--flujo`, el ajuste, la CI y las
  dependencias; PyYAML, declarada (RF-10.19, 10.19f).
  - **Test:** T77 en verde; `git grep langgraph` solo da migraciones y specs; import-linter en verde; `uv sync` en una
    carpeta limpia y la suite pasan; una preparación cortada empieza en el primer paso al reintentar. Se borran los
    tests de f4 que prueban el grafo y los puntos de control; los de la pausa se quedan con `PlainFlow`.
    **Hecho (12-dic):** el SQL fijo de la 0008 (de T79) entró aquí, para que cada commit instale sin la librería.
    Comprobado en un entorno limpio (`UV_PROJECT_ENVIRONMENT` temporal) con los tests tocados, no con la suite entera.
- [x] T79 — Migración `s11_sin_langgraph` y la 0008 con SQL fijo (RF-10.19d, 10.19g).
  - **Test:** una base de cero llega al final sin la librería instalada y sin tablas `checkpoint*`; bajar a la 0053 y
    volver a subir funciona; con datos, se vacían los PDF de candidaturas y de envíos sin salir, y no los de los que
    salieron; el registro de privacidad no las cita y su test pasa.
    **Hecho (12-dic):** `0066_s11_sin_langgraph`, detrás de la 0064, probada solo en la base de tests. En los envíos
    vacía las copias de todos los que no han salido (RF-10.19d); quedan las de `enviando`, `enviada` y `sin_confirmar`.

#### `esperas` (tras T50)
- [x] T81 — Migración `s11_cola` (RF-10.21 a 10.21c); es la 0067, sobre la 0066.
  - **Test:** los dos órdenes del criterio de aceptación; dos dueñas a la vez no se bloquean; los tests de la cola de
    la 018, sin cambios. Al cerrar, una línea aquí con los segundos de «subir el CV» a «primeras notas», antes y
    después, de una subida de Mar.
    *(Antes, de la base de Mar, 16-dic: de «perfilar» a la primera nota, mediana de 71 s en 38 subidas; la «después», en la
    prueba T92. Supuesto: el «antes» cuenta también subidas que ya tenían notas de otra versión.)*
- [x] T82 — Ofertas: carga a la vez y lista que solo se repinta con una tanda nueva (RF-10.22 a 10.22c).
  - **Test:** en el navegador, `/api/perfil` se pide una vez al abrir y `/api/recomendaciones` no se repite mientras no
    entra una tanda; una petición que falla se ve como hoy. Capturas de `tests/capturas.js` a 1280 y 390 px, en claro y
    en oscuro, iguales a las de antes. Una línea aquí con los segundos de carga, antes y después.
    *(Hecha el 16-dic. Capturas de Ofertas, 48 imágenes: iguales píxel a píxel salvo 1 a 6 píxeles de antialias en 4. Test de
    navegador: `tests/ofertas_peticiones.js`. Carga con la API simulada a 200 ms por petición, tres medidas: antes 1,6 a 1,7 s,
    después 1,2 a 1,6 s; no se midió con la API real.)*
- [x] T83 — La lista de tareas periódicas del `worker` (RF-10.23); son once, no nueve (aclaración S11-13).
  - **Test:** cada una corre a su tiempo con reloj simulado; si una falla, las demás siguen y se reintenta en su
    siguiente turno; con dos `worker`, solo corre en uno.

#### `sin-cv-base` (tras T50)
- [x] T86 — Fuera el CV base: agente, flujo, herramientas, set, ajustes y funciones sin llamador; el primer paso pasa a
  `empezar` (RF-10.20b, 10.20c, 10.20e).
  - **Test:** una candidatura antigua con CV base se ve, se edita y se descarga; las tablas siguen ahí; los prompts en
    uso no cambian ni una letra (`git diff`); `clasificador-respuesta`, el único aparcado.
    **Hecho (15-dic):** fuera `generador-cv-base`, `generar_cv_base`, `elegir_cv_base`, `cv_base_afectado`,
    `comparar_versiones`, la visibilidad por experiencia, las ~12 funciones de `repositories/perfiles.py` y
    `cv_base_para_flujo`, el set `cv-base` y `HORMA_CV_BASE_RESPALDO`/`TOPE_COSTE_CV_BASE`; el primer paso es
    `empezar`. Se quedan `contenido_cv_base` y el `left join` del detalle (candidaturas antiguas) y el campo
    `cv_base` de `redactor-cv` y `juez-candidatura` (S11-5). Al preparar de nuevo, `cv_base_id` queda a nulo.
    Tests de BD editados, sin correr (hasta el «adelante»).
- [x] T87 — Eval `cv` de 46 a 41 casos: fuera 10 a 14; 22 y 40 a 46, desde el CV maestro (RF-10.20f, S11-8).
  - **Test:** `cv --simulado` en verde con 41; ninguna entrada lleva CV base. La última medida real queda anotada como
    «de 46 casos, antes de S11».
    **Hecho (15-dic, solo simulado):** 41 casos en verde; el modo `seleccion` y `cv_base_id` salen del harness;
    `usuarias/ana/cv_limpio.md` (antes `cv_base/01-hosteleria.md`) es el CV ya limpio de los sembrados de carta.
    Sin medida real: la última, de 46 casos, es la de antes de S11.
- [x] T88 — Fuera `HORMA_FLUJO_EN_LINEA` (RF-10.20d).
  - **Test:** recibir una oferta por las dos rutas la deja en la cola y responde como hoy.
    **Hecho (15-dic):** fuera el ajuste, `procesar_en_linea` y sus tres usos en los routers (`/ofertas`,
    `/ofertas/lote` y calificaciones); el test de ingesta ya no lo fija.

#### Cierre
- [x] T91 — `specs/index.md`, PRD, `system.md`, README y Workbook al día; `grep` de cada nombre borrado en todo el repo.
- [x] T92 — 🛑 Prueba de Mar, en su Horma, con la copia de la base hecha: abrir Ofertas, aprobar una candidatura que ya
  tuviera preparada, descargar el CV y «Descargar mis datos», y ver su nombre y su diseño en los dos.
  **Hecha (20-dic; prueba de Mar ~12:13, OK a las 12:26):** los cuatro PDF llevan el nombre del perfil y el diseño; el del `.zip` salía
  con el de la aprobación y ahora lleva el último elegido (la copia de lo enviado a una empresa no cambia). Mejoras
  de S11 en la rama `mejoras-s11`: «Dato dudoso» en una tarjeta, «Cómo lo leerán» con su ayuda «?», vista previa
  también tras aprobar y editar con las mismas fuentes que preparar (RF-13.19b).
