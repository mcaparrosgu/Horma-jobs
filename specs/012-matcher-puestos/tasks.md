---
type: tasks
title: matcher-puestos — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 012 (paso 2 del PRD), en tres bloques — puestos, nota y explicación, y lo que ve la usuaria. Cada una empieza con un test que falla; cada gasto real, con estimación y OK de Mar.
tags: [tareas, matcher, puestos, recomendacion]
status: active
sources: [./plan.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-11-25 }
stale_after: null
---

# matcher-puestos — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas. Lo que dio la medición está en la
[spec](./spec.md), «Resultado de la medición».

## Forma de trabajo
- **Gasto:** solo en las tareas con 🛑 de gasto. Estimación antes y OK de Mar ([plan](./plan.md), Costes).
- **Tests:** `$env:UV_NO_SYNC=1; $env:PRESUPUESTO_DIARIO_USD='1.0'; uv run pytest`.

### Spec
- [x] T01 — Aclaraciones, spec, plan y tareas.

### P · Puestos (RF-12.1 a 12.10)
- [x] T02 — Set `puestos`: 12 CV difíciles nuevos y el harness con sus métricas, en simulado.
  - **Test:** con respuestas simuladas, cada métrica da lo esperado; un puesto «ajeno» marcado hace fallar el set.
- [x] T03 — 🛑 Pasada real del `clasificador_postulante` actual; respuestas guardadas.
- [x] T04 — Etiquetado ciego (tres etiquetadores) e imprescindibles. 🛑 Mar repasa lo que no tiene unanimidad (D-037).
- [x] T05 — Puerta por niveles, tope de nivel y genéricos con familia, medidos sobre las respuestas de T03 (0 USD; D-038).
  - **Test:** «Controller financiero» citando «Excel» queda fuera; el puesto entero de una experiencia da nivel 1;
    una titulación da nivel 2; «Senior …» no sale para un perfil junior; «Manager» no casa con una oferta de
    otra familia y sí con una sin familia.
- [x] T06 — `relacion` en el clasificador. 🛑 Segunda pasada del set y eval `perfil`.
- [x] T22 — Léxico y `en_genero` (`tools/lexico_genero.py`). 🛑 Mar repasa el léxico (0 USD; D-050).
  - **Test:** la tabla de ejemplos de D-043, incluida «Costurera» sin cambio; ida y vuelta
    `en_genero(a_copia(x), género de x) == x`; sin género, «Camarero/a».
- [x] T23 — `PerfilCiego` y `copia_ciega()` (RF-12.30a y b).
  - **Test:** el esquema tiene exactamente los campos de la lista; al menos 10 gemelas escritas a mano (las del
    set y 5 con secretaria, asistenta, gobernanta y modista) dan el mismo `model_dump_json`; el nombre en una
    descripción, el correo, la URL y el teléfono desaparecen; las fechas y el perfil original no cambian.
- [x] T24 — El clasificador con la copia, puerta y huella de clasificación (RF-12.30f a h). Ejemplos del prompt en «/a».
  - **Test:** el proveedor simulado no recibe el nombre ni «Camarera»; un `dato` «Camarero/a» da nivel 1 y se
    guarda «Camarera»; con género femenino se ve «Camarera» y sin género «Camarero/a»; cambiar el nombre o
    `genero_puestos` no cambia `huella_clasificacion` y añadir una certificación sí; cambiar `genero_puestos`
    reescribe los títulos sin llamar al modelo.
- [x] T25 — Pares irregulares en `variantes_genero` y `canonico` (RF-12.30i).
  - **Test:** «Gobernanta» casa con «Gobernante/a de pisos»; «Actor» con «Actriz»;
    `canonico("Asistenta") != canonico("Asistente")`.
- T26 — Retirada (D-048): los modelos de Horma no admiten `temperature`.
- [x] T27 — Métricas de equidad (sobre las copias) y estabilidad (`--veces 3`). 🛑 3 pasadas reales del set `puestos`
  y eval `perfil`; etiquetado de los puestos nuevos. 🛑 Mar fija el umbral de estabilidad (D-052: sin umbral).
  - **Test:** una gemela con una palabra fuera del léxico hace fallar la equidad; tres pasadas simuladas
    distintas bajan la estabilidad.
- [x] T07 — Set de títulos de 9a: ~50 pares de sinónimos. 🛑 Mar firma los pares dudosos. Se vuelve a medir
  RF-9.3e; con la cobertura bajo 0,90, se miden tres vías y entran tabla y modelo (F4-D6, D-053, D-061).
- [x] T07b — Las otras formas que da el modelo (RF-12.4c): agente pequeño, guardadas con las preferencias y pedidas
  en el worker al clasificar y al guardar un puesto escrito a mano. Con T08: «También busco: …» bajo cada puesto
  marcado, sin editar.
  - **Test:** guardar «Peluquera» pide sus formas una vez y la búsqueda las usa; la API las enseña.
- [x] T08 — «Qué buscas»: nivel 1 marcado, nivel 2 sin marcar con su porqué (D-063) y junior sin experiencia (RF-12.7).
  - **Test:** la API devuelve nivel y porqué; un CV sin experiencia trae marcados los de titulación.
  - **Navegador:** 1280 y 390 px, claro y oscuro (`tests/capturas.js`).
- [x] T09 — Cierre de P: set `puestos` en umbral y en la CI con las respuestas grabadas (D-064), suite verde,
  `specs/index.md` al día y PR.

### N · Nota y explicación (RF-12.11 a 12.24, 12.31 y 12.32; y RF-12.4e)
- [x] T10 — Eval `recomendacion` a 60 casos (6 de orden y 6 pares de equidad), 0 USD. 🛑 Mar repasa los casos con más
  de 10 puntos entre etiquetadores y cualquier cambio de una nota esperada existente (RF-12.14; D-069).
- [x] T11 — Harness: `--veces 3`, variación por caso, `orden`, `equidad`, `citas` y el revisor (`revisor-explicacion`,
  solo del eval, con su control sembrado en `evals/recomendacion/revisor.json`), en simulado; los casos de orden miden
  solo el orden (D-070).
  - **Test:** un par invertido hace fallar `orden`; dos notas de un par a más de 3 puntos hacen fallar `equidad`;
    el revisor simulado detecta una explicación sembrada que no se apoya en su cita.
- [x] T12 — Prompt del `matcher` (franjas, sin nombrar instrucciones, citas literales) y `verificar_citas` con un
  reintento.
  - **Test:** una cita inventada se pide una vez más; si vuelve a fallar, la explicación se retira y la nota se
    conserva; una tanda con una oferta sin resultado la deja «sin puntuar».
- [x] T13 — `convertir_cv` ignora el texto invisible: en PDF se dibuja cada página con `pypdfium2`.
  - **Test:** un PDF y un DOCX con una instrucción en blanco o de tamaño 0 no la devuelven en el texto.
- [x] T14 — 🛑 Medición real del `matcher` con las 3 pasadas de RF-12.12 y su corrección, en T14a a T14u (D-077 a D-115).
- [x] T14a — Etiquetas de D-082 a D-084 con su D-NNN en el `motivo`; motivos de 01, 03, 05, 08, 12, 16 y 20 sin
  condiciones, con la misma nota (RF-12.14). **Test:** ningún `motivo` nombra sueldo, contrato, remoto ni ciudad; los
  ocho esperados nuevos.
- [x] Corrección: las habilidades y las certificaciones se pueden citar; el verificador ya no excluye toda clave
  `nombre`, solo la de la persona (RF-12.19). **Test:** `tests/test_s12_t12_matcher_citas.py`.
- [x] T14b — La traza del eval guarda las citas que fallan; nada en la base (RF-12.19). **Test:** una explicación
  retirada por sus citas deja las dos citas de cada intento.
- [x] T14c — Marcas y relación en la salida y el prompt del `matcher`; la frase de franja, en código (RF-12.34, 12.18 y
  12.21; D-080). **Test:** una salida sin la marca de un requisito se rechaza; un rasgo personal o una condición sale
  «no aplica».
- [x] T14d — `acotar_nota`, función pura (RF-12.35; D-080, D-081 y D-085). **Test:** uno por regla; «no aplica» no
  cambia la nota; dos gemelas dan la misma.
- [x] T14e — Aviso «Pide menos de lo que tienes», primero en la guía, con la migración 0033 de `matches` (D-090);
  landing revisada (RF-12.36, 12.28 y 12.29; D-081). **Test:** oferta de nivel inferior y mismo puesto o afín enseña el
  aviso; la nota no cambia. **Navegador:** 1280 y 390 px, claro y oscuro.
- [x] T14f — 🛑 Los 21 casos que fallan y los 6 de orden, una pasada, grabando nota del modelo, marcas y citas fallidas
  (D-091 a D-093).
- [x] T14g — 🛑 Ejecución completa de la corrección: 60 casos, 3 pasadas y revisor, con las respuestas grabadas
  (RF-12.12, 12.13, 12.19, 12.21 y 12.22; D-098 a D-100). *(Medida: 2,36 USD, sin llegar; vuelta a puntuar en T14o a T14s.)*
- [x] T14i — Revisor con dos juicios más por rechazo; cuenta si lo confirman 2 de 3; métrica `revisor` por pasada
  (umbral 0,95) y lista de confirmados para Mar (D-098; RF-12.21). **Test:** un rechazo que confirma uno de los dos
  juicios nuevos suspende; uno que no confirma ninguno, no; los tres motivos quedan en la salida.
- [x] T14j — Etiquetas: 10, 25 → 15 y 03, 35 → 20, con D-099 en el `motivo` (RF-12.14). **Test:** las dos notas nuevas
  y su D-099.
- [x] T14k — `acotar_nota`: tope 10 → 15 y fuera el 95 de D-092 (D-100; RF-12.35); `horma eval repuntuar` vuelve a
  puntuar lo grabado (RF-12.12). **Test:** las reglas con los valores nuevos; volver a puntuar lo grabado con el código
  de hoy da las mismas notas y junta dos ejecuciones como tres pasadas.
- T14l — Retirada (D-100): el cambio de prompt vuelve en T14s (D-113).
- [x] T14m — 🛑 Pasada 1 por etapas: 60 casos, una vez, con revisor (D-100). No cuenta para la puerta (D-112).
- T14n — Retirada (D-112, D-113): la pasada 1 de T14m no vale; van tres pasadas nuevas (T14t y T14u).
- [x] T14o — Orden con margen de 10 (D-109; RF-12.13): «la mejor, primera» solo frente a las que esperan más de 10
  puntos menos. **Test:** `tests/test_s12_t14o_orden.py` (95 frente a 92 puede salir al revés; 95 frente a 84, no; un
  par a 20 puntos invertido sigue fallando).
- [x] T14p — Etiqueta: 45-recepcionista, 35 → 15, con D-110 en el `motivo` (RF-12.14). **Test:** la nota nueva y su
  D-110.
- [x] T14q — `acotar_nota`: los topes 15 y 20 solo si ningún exigido sale «sí»; con alguno, 30 (D-111; RF-12.35).
  **Test:** con mayoría de «no» y algún «sí», tope 30; sin ningún «sí», 15 y 20 como antes.
- [x] T14r — El revisor rechaza atribuir a un puesto tareas que su descripción no recoge (D-112; RF-12.21). **Test:** el
  prompt lo pide; el 58 de la pasada 1 queda como ejemplo no apoyado en el control (`revisor.json`).
- [x] T14s — Prompt del `matcher` con el cambio de D-100 y «Las tareas de un puesto se citan solo con ese puesto: no
  las juntes con otro» (D-113; RF-12.34); recupera T14l. **Test:** el prompt pide las cinco cosas y ya no pide «desde
  2019» sin más.
- [x] T14t — 🛑 Pasada 1 nueva: 60 casos, una vez, con revisor; los rechazos confirmados, a Mar (D-113).
- [x] T14u — 🛑 Pasadas 2 y 3 sin tocar nada y unión de las tres con `horma eval repuntuar`; con un rechazo grave,
  regla de parada (D-113, D-115).
- [x] T14h — «Qué buscas» quita la franja de otro oficio, recalculando desde lo guardado: `relacion_que_cuenta` y
  `recalcular_notas`, al guardar «Qué buscas», al llegar los sinónimos y al cambiar los puestos desde el CV o una
  oferta añadida (RF-12.37; D-085). **Test:** marcar «Teleoperador/a» quita la franja a las ofertas que casan y
  desmarcarlo la devuelve; sin llamar al modelo y con la misma huella.
- [x] T15 — 🛑 Puerta: 3 ejecuciones seguidas con el modelo mayor. Las de T14t y T14u no pasaron (D-115): van tres nuevas,
  en el bloque R. **Medida, sin llegar la pasada 3** (regla de parada, D-363): ver su bloque R.
- [x] T16 — 🛑 3 ejecuciones con el modelo pequeño. 🛑 Mar decide F1-E6 (D-117).
- [x] T28 — Con T12 y antes de T14: el `matcher` con la copia y sin condiciones (RF-12.31), RF-12.32 en el prompt y
  `huella_compatibilidad` sobre la copia, con la migración 0032, que reescribe las huellas guardadas.
  - **Test:** el proveedor simulado no recibe el nombre, «Camarera» ni las condiciones; cambiar el nombre no
    cambia la huella; la migración conserva las notas.
- [x] T29 — Con T12: citas contra la copia.
  - **Test:** «encargado/a de turno» existe en la copia y se enseña «encargada de turno»; una cita con el nombre
    de la usuaria no existe y se pide otra vez.
- [x] T30 — Con T11: pares de RF-12.22 solo para edad, hueco y nacionalidad (seis parejas, T10); métrica `equidad` al
  100 % en `umbrales.json`.
  - **Test:** dos medianas a más de 3 puntos hacen fallar la equidad.
- [x] T31 — Set de evals de `sinonimos-puestos` (RF-12.4e, D-068), con su harness en simulado y prompt corregido
  (D-075). 🛑 Mar fija el umbral (D-076). 🛑 OK al gasto antes de medir con el modelo real; entra en la CI sin gasto.
  - **Test:** una forma que sea otro puesto hace fallar el set.
- [x] T17 — Cierre de N: `recomendacion` de vuelta en `evals-reales` si pasa la puerta (RF-12.15), suite verde,
  `specs/index.md` al día y PR.

### V · Lo que ve la usuaria (RF-12.25 a 12.29)
- [x] T18 — Veredicto en palabras y línea de condiciones, con el orden de empate (D-120, D-123). Primero en la guía.
  - **Test:** `tests/test_s12_t18_veredicto.py`: 70 da «Muy compatible» y 69 «Compatible»; con sueldo mínimo marcado,
    una oferta sin sueldo dice «No dice el sueldo» y conserva su nota; a igual nota, la que cumple todo va antes.
  - **Navegador:** lista y detalle de Ofertas, 1280 y 390 px, claro y oscuro.
- [x] T19 — La nota corregida manda en su lista, con su motivo y «Quitar mi valoración»; texto de ayuda de RF-10.15e
  (D-118, D-119, D-121, D-122 y D-125).
  - **Test:** `tests/test_s12_t19_nota_usuaria.py`: corregir de 75 a 40 cambia orden, rango y veredicto; la corrección
    sigue tras una versión nueva del perfil; «Quitar mi valoración» devuelve el 75. Ninguna llamada al modelo.
  - **Navegador:** 1280 y 390 px, claro y oscuro.
- [x] T20 — Landing revisada: promete solo lo que funciona.
- [x] T21 — Cierre del paso (D-127: 15 de 20, sin aprobar; el examen nuevo, en el bloque R). **Medido el 20-dic, sin aprobar: 14 de 20; ver su resultado en el bloque R.** 🛑 Revisión de Mar sobre 20
  recomendaciones (a ciegas si T14 se cierra como «medida»: apunta la franja antes de ver la nota; D-113; aprueba con 17 de 20 en su franja, ninguna a dos y 0 datos
  inventados, D-116) y prueba manual (lote 2, con B4, D-124; la espera del modelo al puntuar sube a 240 s, D-126);
  `specs/index.md`, PRD y `docs/decisiones.md` al día; PR.

### R · La vuelta, antes de usuarias (RF-12.38 a 12.42; D-127 y D-362) — firmada el 13-dic (D-363)
Carril B, 17 y 18-dic, o detrás del servidor si Mar lo contrata antes. Rama `matcher-r`, desde `main` al día tras las fusiones
del 16-dic (#2 y #4 tocan `services/recomendaciones.py`, `ofertas.js` y `textos.js`). Sin migración. **No se toca** el
prompt, `acotar_nota`, etiquetas ni umbrales (D-113). Porqués y supuestos, en [clarifications.md](./clarifications.md).

**Orden:** 17-dic, T32 a T34 · 18-dic, T35, T15, T36 y PR · 19 o 20-dic, T21.

- [x] T32 — Comprobador de motivos (RF-12.38): `horma/tools/comprobar_motivos.py`, función pura, tras las citas en
  `flows/recomendar.py`. Medido a 0 USD (17-dic): 4 de 4 graves de las tres pasadas, más otro que el revisor no vio,
  y 1 motivo bueno rechazado de 705 (0,1 %); no toca nota ni orden.
  - **Test:** los seis motivos graves grabados (06, 47 dos veces, 48 dos veces y 58), copiados como ejemplos, se rechazan, y
    su versión correcta pasa; con tres motivos y uno malo quedan dos, sin otra llamada; con dos y uno malo se pide otra vez,
    una sola, en la misma llamada que las citas; si vuelve a fallar, «Sin explicación comprobada»; la nota no cambia.
  - **Medida a 0 USD:** sobre las tres pasadas del 29-nov (`evals/resultados/`, carpeta principal: `T090551`, `T104123` y
    `T105314`; 705 motivos), los cuatro graves rechazados y como mucho 14 motivos buenos rechazados (2 %); nota y orden,
    iguales a los grabados. Si no llega, se corrige el código: no cuesta.
- [x] T33 — «No está en lo que buscas» (RF-12.39) en `faltas`, y el título del porqué según el veredicto (RF-12.41).
  - **Test:** una oferta añadida de un puesto sin marcar enseña la línea, conserva su nota y va detrás de otra con la misma
    nota que sí busca; al marcar el puesto, la línea se va; sin puestos marcados no sale. Con 45, el título es «Por qué no te
    la recomendamos»; con 50, «Por qué te la recomendamos».
- [x] T34 — Lo que no consta del todo (RF-12.40), «valenciano» y español (RF-12.42).
  - **Test:** con tres años pedidos y marcados «a medias», el detalle lo dice; un requisito eliminatorio o que ya nombra un
    motivo no se repite; con nota 20 no sale nada. «Valenciano C1» en el CV se lee «valenciano» en el motivo, y «catalán» si
    la oferta pide catalán. «Español nativo» no mueve la nota.
  - **Comprobar, sin ampliar:** si «Qué buscas» sigue contando (0) en un puesto con una oferta recién añadida. Si es una línea,
    se arregla; si no, se anota.
  - **Navegador (T33 y T34):** lista y detalle de Ofertas, 1280 y 390 px, claro y oscuro. Comprobado el 17-dic (capturas `ofertas-detalle-*` en `tests/capturas.js`).
  - «Qué buscas» con una oferta recién añadida: por el código, cuenta en cuanto está procesada (antes, pendiente, es 0);
    no se reprodujo en pantalla. Sin cambio.
- [x] T35 — Tandas de 10 en vez de 30 (F26, hallazgo 3; D-364). Con su propio gasto, aparte del sobre del bloque.
  - **Medida:** dos perfiles inventados, con las mismas 30 ofertas del set cada uno: dos veces en una tanda de 30 (da el ruido) y
    una en tres de 10. Sin revisor. ~0,6 USD; tope 0,8.
  - **Se cambia si:** coinciden de franja al menos tantas ofertas como entre las dos de 30, menos tres; ninguna salta dos
    franjas; y las primeras notas llegan en 20 s o menos. Si no, se queda en 30 y se anota.
  - **Coste:** se mide lo que cuesta puntuar las 30 ofertas de cada forma (`llm_llamadas`) y se anota aquí y en D-364. Lo
    estimado es ~15 % más con tandas de 10.
  - **Con el cambio:** 15 tandas como mucho (siguen siendo 150 ofertas), y se para tras tres tandas seguidas sin ninguna nota
    en su rango. **Test:** las dos cosas. Va antes de T36, para que el examen mida lo que se verá.
  - **Medido el 17-dic (0,77 USD de 0,8):** dos perfiles (camarera y administración), las mismas 30 ofertas del set; dos
    tandas de 30 y una de 3 × 10 por perfil. **Franjas iguales:** entre las dos de 30, 27 y 28; 10 frente a 30, 29 y 28 (camarera) y
    28 y 30 (administración): se cumple. **Saltos de dos franjas:** ninguno. **Primeras notas:** 22,5 s (camarera) y
    15,6 s (administración) con 10, frente a 47-56 s con 30: no se cumple el límite de 20 s en la camarera.
    **Decisión: se queda en 30** (regla de cambio). **Coste por 30 ofertas:** 0,112-0,122 USD (14,3-18,3k tokens de entrada
    y 8,3-9,2k de salida) con una tanda de 30; 0,126 y 0,167 (21,4k y 29,0k de entrada; 8,3k y 10,9k de salida) con 3 × 10:
    un 23 % más de media, frente al 15 % estimado. Total con 10: 48,7-61,7 s frente a 47-56 s con 30.
  - **Después (D-378, Mar, 17-dic):** la primera tanda de 10 y las demás de 30, 150 ofertas como mucho (10 + 4 × 30 + 20); la de
    10 no para sola. Probado sin gasto con el proveedor simulado (`tests/test_s12_t35_primera_tanda.py`); la espera real, en T36.
    *No quedó registrada (T21): se mide en la 017, bloque X (RF-17.48 y 17.49).*
- **T15** (su casilla, en el bloque N) — 🛑 Tres pasadas nuevas de los 60 casos, con revisor, por etapas (RF-12.12).
  - **Pasada 1 (17-dic):** nota 0,96, orden 1,0, equidad 1,0, revisor 0,9881; 0,8175 USD. Un rechazo confirmado (caso 04: «atención al
    público como parte del trabajo diario de camarero/a») que RF-12.21 (D-115) da por no grave; Mar, 12:25: «camarero/a implica
    trato con clientes si o si». Aprobada.
  - **Pasada 2 (17-dic):** nota 0,96, orden 1,0, equidad 1,0, revisor 1,0; sin rechazos confirmados. 0,7952 USD en total: el sistema
    la cortó por falta de memoria en el caso 31 de 60 y se retomó con `--seguir` (los casos hechos no se repiten ni se pagan otra vez).
    Gasto de T15: 1,61 de 2,7 USD. 
  - **Pasada 3 (17-dic): no llega.** Nota 0,98, orden 1,0, equidad 1,0, revisor 0,988, citas 0,983 (exigido, 1,0); 0,825 USD. Gasto de
    T15: 2,44 de 2,7 USD. Un rechazo confirmado (caso 04, la misma explicación de la pasada 1), no grave por RF-12.21 (D-115). Lo que
    no llega es `citas`, por el caso 40 (explicación retirada con la cita «Graduado/a en ESO» / «ESO», que sí existe). **Causa
    probable, no probada:** `comprobar_motivos` rechaza como `pedido` motivos con negación («no pide experiencia en almacén»),
    porque `_lo_pedido` no mira la negación; la traza solo guarda las citas, no el motivo rechazado. Por la regla de parada, no se
    lanzan más pasadas ni se toca nada: T15 queda «medida» y el examen se hace igual. Mar (17-dic, ~13:00) decide arreglar la negación sin más gasto ni otra pasada (D-379):
    `_lo_pedido` ignora lo negado («no pide», «no exige», «no requiere», «no se pide», «sin pedir») y la traza guarda el motivo
    rechazado y su razón. Las 1026 explicaciones guardadas se rechazan igual que antes. Con ello, los tres tests de puntuación
    (T35, D-378) pasan a 10 + 30 + …
  - **Para seguir:** desde el worktree `carril-b`, en primer plano (en segundo plano el sistema lo corta si falta memoria):
    `python -c "from horma.cli import app; app()" eval correr recomendacion --tope-coste 1.0` (con `PYTHONIOENCODING=utf-8`); si se
    corta, el mismo con `--seguir evals/resultados/<fecha>-recomendacion-casos.jsonl`. Capturas: `CAPTURAS_PUERTO=8111`. Mi base,
    en el puerto 5436 y en la migración 0067; el entorno, parado (`docker compose stop`): para tests de BD o capturas, `docker compose up -d --build`.
  - **Pasa cada una:** nota ≥ 0,90, orden 100 %, equidad 100 %, revisor ≥ 0,95 y 0 graves. Los rechazos confirmados, a Mar
    después de cada pasada; sin su respuesta no se lanza la siguiente.
  - **Gasto:** ~0,8 USD por pasada (medido), 2,4 las tres; tope 2,7.
  - **Si pasan las tres:** `recomendacion` vuelve a `evals-reales` (RF-12.15).
- [x] T36 — Preparar el examen, con el PR fusionado y la Horma de Mar reconstruida: puntuar unas 60 ofertas nuevas del catálogo
  y sacar 20 por código (S18). ~0,2 USD; tope 0,3. La hoja 1, en `docs/plan-pruebas-manuales.md`, y la 2, en `Extra Horma jobs\Horma-archivo\limpieza-20dic\examen-matcher-hoja-2-1300.md` (las dos fuera del repo):
  la 1, con puesto, empresa y requisitos; la 2, con nota, franja y explicación, solo cuando la 1 esté rellena. No se le dice
  cuántas hay de cada franja y ese día no abre Ofertas hasta acabar.
  - **Hecho (17-dic):** solo 33 ofertas nuevas cumplían S18 (107 candidatas sin nota; el resto, repetidas por empresa y puesto), no 60:
    se puntuaron las 33 (0,18 USD de 0,3) y por código salieron 20, repartidas entre las franjas. Las dos hojas, preparadas.
- **T21** (su casilla, en el bloque V) — 🛑 Revisión a ciegas de Mar (~1,5 h). Aprueba con D-116: 17 de 20 en su franja, ninguna a dos
  y 0 datos inventados. En cada fallo, una línea con el porqué. Después, spec, `specs/index.md` y PRD al día.
  - **Resultado (20-dic): 14 de 20 en su franja (pide 17); no aprueba.** La 3 y la 14 caen a dos franjas; 0 datos inventados (revisión
    contra el perfil). Paso «medido, sin aprobar», sin más cambios, examen ni gasto (regla de parada). Mar contestó en botones con el
    resumen del perfil delante, no con el perfil entero; la 3 y la 5 las puso las últimas al ordenar las cinco y las subió después de
    saber lo marcado en «Qué buscas». Con las anteriores tampoco aprobaba.
  - **Fallos y porqué (confirmados por Mar):** 3 (Horma 35, Mar «muy compatible»): «no pide experiencia y la usuaria ha seleccionado
    puestos como jefa de partida» · 7 y 10 (30 y 40, Mar «no te la recomendamos»): limpiar habitaciones es otro oficio y no tiene
    experiencia · 9 y 13 (70 y 82, Mar «compatible»): sabe de sala, pero no constan copas ni coctelería · 14 (50, Mar «no te la
    recomendamos»): le faltan el título de limpieza y la experiencia en cocina.
  - **Diagnóstico de la 3 (solo lectura, sin arreglar):** RF-12.37 no se aplicó porque no le tocaba. `relacion_que_cuenta`
    (`horma/tools/acotar_nota.py`) solo convierte `otro_oficio` en `buscada`; el modelo marcó esta oferta `afin`, sin marcas de requisitos
    (no lista ninguno). La nota 35 es la del modelo (`nota_modelo` 35), sin acotar. «Jefe de partida de cocina» sí está marcado, con
    «Jefe de partida» entre sus sinónimos; la explicación dice «no consta puesto de cocina». Es decir, el fallo es de la nota del modelo
    para una oferta afín de otro puesto sin requisitos, no del comprobador de RF-12.37; arreglarlo es cambiar el prompt o la regla
    (D-113: no se toca). **La 5** (80): no hay fila con ese título en la base de `main` para la usuaria 100; sin comprobar.
  - **Tanda de 10 (D-378), de lo guardado:** el puntaje del 17-dic quedó en `matches` en dos tandas (10 filas a las 15:04:54 y 21 a las
    15:06:00; la diferencia, ~65 s). **La espera real y el coste por tanda no constan:** `llm_llamadas` no guarda las llamadas del
    `matcher` de esa pasada (solo `analizador-oferta`) y la hora de inicio no se registró. Lo único medido es el total de T36: 0,18 USD
    por 33 ofertas.

**Regla de parada**
- **Tiempo:** lo que no esté el 18-dic por la noche, no entra. Ceden, por orden, T35, T34 y T33; nunca T32, T15 ni T36.
- **T15:** si una pasada no llega o trae un grave, no se lanzan más ni se toca nada: T15 sigue «medida». El examen se hace igual.
- **T21:** si no aprueba, el paso sigue «medido, sin aprobar», sin más cambios ni otro examen con esas ofertas. Los fallos quedan
  con su porqué y se diagnostican antes de abrir a usuarias.
- **Si T21 aprueba y T15 no,** decide Mar con las cifras: T21 es lo que ve una usuaria.
- **Gasto:** al llegar a un tope se para; no se sube solo. El sobre (D-363): 2,6 USD estimados, tope 3,0. T35 lleva el suyo (D-364): 0,6, tope 0,8.

### Cambios pequeños
- [x] Arreglos de Ofertas: «Mi valoración» y «Quitar mi valoración» (D-128), y los datos de cada oferta ordenados,
  con la misma letra y alineados (D-130; spec 006, RF-6.5c y 6.5e).
  Test: `tests/test_s12_ofertas_arreglos.py`.
- [x] Explicación en 2 o 3 motivos cortos, en lista (D-133 a D-135; RF-12.18).
  Test: `tests/test_s12_motivos_y_todas.py`.
- [x] 390 px: botones de la portada a todo el ancho, sin «Calificar todas» cuando no hay CV, y `tests/capturas.js` para
  comprobar pantallas. Test: `tests/test_s12_portada_movil_calificar.py`.
- [x] `/favicon.ico` con el cuadrado de la marca. Test: `tests/test_s12_favicon.py`.
- [x] «Ver» un PDF en el móvil: cada página como imagen (`pypdfium2`). Test:
  `tests/test_s12_visor_pdf_movil.py`.
- [x] Simetría a 390 px: paneles de Perfil a todo el ancho, ventanas con «Cerrar» junto al título, filas de
  botones en columnas iguales y sin la caja vacía en Candidatura. Test: `tests/test_s12_simetria_movil.py`.
- [x] Iconos de la app instalable (192, 512 y maskable) con el cuadrado de la marca sobre fondo oscuro.
- [x] Nota más baja cuando falta la experiencia central (D-386): regla en código, sin migración ni gasto; medida sobre
  las notas grabadas del examen de T21. Test: `tests/test_s12_experiencia_central.py`.
  - Cuatro reglas (RF-12.35, 2 y 8 a 10; D-386 y D-402), medidas a 0 USD (23-dic): examen de T21, de 14 a 18 de 20 y
    ninguna a dos franjas (siguen la 3 y la 10, a una; 19 notas grabadas, la 5 no se conserva y por código no cambia).
    Los 60 casos, tres pasadas del 17-dic: nota 0,96 y orden 1,0, como antes. **Las reglas salen de esas mismas 20:**
    lo que vale es el examen nuevo. RF-12.35 pasa de siete reglas como mucho a diez. El PR sigue en borrador.
- [x] Examen nuevo de 20, a ciegas (D-386; como T36 y T21; aprueba con D-116). Gasto, 0,3 USD como máximo, con el
  «adelante» de la coordinadora; Mar, ~1,5 h.
  - **Base:** la de `main` del PC (contenedor `horma-jobs-postgres-1`, solo él; `docker start` y `docker stop`), solo en
    transacciones `BEGIN READ ONLY`. Sin api ni worker. Es la copia de antes de la mudanza: ofertas hasta esa fecha.
  - **Qué entra (S18):** ofertas del catálogo que pasan «Qué buscas», sin las añadidas a mano, sin nota en `matches`
    para el usuario, un anuncio por empresa y puesto, tres sin requisitos como mucho. Fuera las 20 de T21 y cualquiera
    con su mismo puesto y empresa (hoja 2 en `Extra Horma jobs\Horma-archivo\docs\plan-pruebas-manuales-20dic-examen-matcher.md`).
  - **Origen (23-dic):** las ofertas salen del catálogo del servidor (solo lectura, `ofertas` y `fuentes`; vigentes,
    analizadas, de España), porque en el PC solo quedaban 7 utilizables. «Qué buscas», perfil y notas, del PC.
    Como alguna pudo verse en el servidor, la hoja 1 lleva la casilla «ya la había visto» y hay 5 de reserva,
    puntuadas igual y dentro del gasto, que la sustituyen en orden sin mirar la nota.
  - **Cambio de criterio (S18, 23-dic):** se admiten ofertas ya puntuadas, porque sin nota solo salían 10 utilizables.
    Fuera las de T21 y T36, las de los evals y las ya tratadas; entran primero las que no tienen nota y las que la
    app no enseñaba. Límite: no son ofertas nuevas del todo (casilla «ya la había visto, o su nota»; si tras las
    reservas quedan menos de 20 válidas, ni aprueba ni suspende: se completa).
  - **Preparado (23-dic):** 28 puntuadas (0,197 USD de 0,3); 20 y 5 de reserva.
  - **Resultado (24-dic): 14 de 20 en su franja (pide 17) y tres a dos franjas (la 8, la 10 y la 20); no aprueba.** Sin las
    cuatro reglas de D-386 y D-402 habrían sido 13, con las mismas tres. Los seis fallos (3, 8, 10, 14, 17 y 20) puntúan
    por encima de Mar. Ninguna vista antes; la 16 y la 9, con duda, salen como aciertos (12 de 18 sin ellas).
  - **Puntuar sin escribir en ninguna base:** con el código de la rama, `horma.flows.recomendar.crear().run(...)` con el
    perfil vigente, las preferencias y las candidatas leídas de la base; la salida, a un fichero fuera del repositorio.
    La base guarda `contratos` de antes de separar la jornada: quitarlos antes de validar `Preferencias`. Unas 33
    ofertas costaron 0,18 USD (T36); de ahí salen las 20 por código, al azar y repartidas entre franjas.
  - **Hojas:** la 1 (puesto, empresa, requisitos y franja en blanco), sección nueva de `docs/plan-pruebas-manuales.md`
    de la carpeta principal; la 2 (nota, franja y explicación), en `Extra Horma jobs`, y no se abre hasta acabar la 1.
    No se dice cuántas hay de cada franja y ese día no se abre Ofertas. Ninguna va a git.
- [x] Permiso de conducir exigido que no se tiene entero, máximo 29; en un puesto afín, los estudios exigidos ya no
  suben a 90 (D-407; RF-12.35, 1 y 10). Test: `tests/test_s12_experiencia_central.py`. Medido a 0 USD: examen del 24-dic
  con el criterio corregido, de 16 a 17 de 20 y ninguna a dos franjas; el del 20-dic, 18 de 20, igual; 60 casos, 0,963, igual.
- [ ] Otro examen de 20 con 5 de reserva (D-407), con las reglas congeladas: ofertas que no hayan salido en ninguno,
  variadas (recepción, jefe de sala y cocina, si las hay, y puestos no marcados), sorteadas por código y con «Qué buscas»
  al principio del perfil. Tope 0,3 USD; aprueba con D-116.
  - **Preparado (24-dic):** reglas congeladas en `0e8efd03`; 24 puntuadas (0,088 USD de 0,3): 20 y 4 de reserva (camarero 7,
    recepción 3, jefe de sala 3, cocina 3, no marcados 4; ninguna de reserva de recepción). Para llegar a esa variedad:
    9 de las 20 sin requisitos (S18 ponía tres) y 11 ya puntuadas con 40 o más, que pudieron verse (casilla «ya la había
    visto»). Falta el examen de Mar.

- [x] El tope de «tu puesto y algo más» no se aplica si otra parte del título es un puesto que busca (D-410; RF-12.35, 9).
  Test: `tests/test_s12_experiencia_central.py`. Sobre lo grabado del 24-dic (0 USD), de las 24 solo cambia la 14068
  (29 → 50); la 16085 sigue en 29. No vale como medida: la regla nace de ese caso.

- [x] Cinco reglas más en código tras la revisión de 23 casos (D-413; RF-12.35, 9 a 12). Test:
  `tests/test_s12_experiencia_central.py`. A 0 USD: revisión, 19 de 20 (falla el 12, sin regla) y ninguna a dos
  franjas; 60 casos, igual que antes.
- [ ] Examen a ciegas de 30 ofertas nuevas y 5 de reserva (D-411; sustituye al de 20), reglas congeladas en `0ce1854f`;
  aprueba con 26 de 30, ninguna a dos franjas y 0 datos inventados. Gasto con la revisión: 0,45 USD de 1.
  - **Preparado (24-dic):** `Extra Horma jobs\examen-matcher\examen-30-hoja-1.md` y `-2.md`. **Medido el 26-dic, sin aprobar:** 19 de 30 en
    su franja, 7 a dos o más y 0 datos inventados. Con las mismas notas, `main` da 17 y 9. Se publica como mejora (D-414).
  - Arreglado antes de publicar: el recálculo sin modelo no aplicaba las reglas 11 y 12 de RF-12.35. Test:
    `tests/test_s12_recalcular_reglas.py`.

## Bloque S · Títulos y tareas del anuncio (D-415)

Parte del examen de 30 (19 de 30). Detalle y costes, fuera del repo: `Extra Horma jobs\examen-matcher\`,
`examen-30-resultado.md` y `plan-matcher.md`.

**Parte 1 · solo código, 0 USD, rama `matcher-titulos` desde `main` con el #42 ya dentro.** Primero la spec (RF-12.35) y
el test que falla (`tests/test_s12_experiencia_central.py`); `acotar_nota.py` y también `recalcular_notas.py`.
- [x] Profesión que exige título (enfermero, fisioterapeuta, médico, farmacéutico, psicólogo, abogado, veterinario,
  maestro…) sin ese título en el perfil: máximo 29, lo pida o no la oferta. No cuentan «auxiliar de», «técnico en» ni
  «ayudante de». Caso 26 (oferta 19868).
- [x] «Tu puesto y algo más» en puesto afín cumpliendo solo estudios: máximo 29, sin el mínimo 50 (D-407). Caso 6 (21402).
- [x] Comprobar los 60 casos y las 30 (0 USD): los 60, iguales (nota 0,963); las 30, de 19 a 21 en su franja y de 7 a 5 a
  dos o más; los casos 25 y 30 no bajan.

**Parte 2 · el 28 y 29-dic, rama `matcher-tareas`, migración 0073, tope 5 USD.**
- [x] Spec, plan y tareas: RF-12.43 a 12.47; [plan](./plan.md), T.
- [x] Campo `tareas` (frases literales del anuncio), migración 0073 y definición de «requisito» en `analizador-oferta`
  (equipamiento y reconocimiento médico no lo son).
- [x] Las antiguas se releen solo al puntuarlas, tanda a tanda (RF-12.45).
- [x] Prompt del `matcher`: las tareas cuentan cuando no hay requisitos; otro oficio si no se parecen a su experiencia;
  sin el título obligatorio no es «afín»; los carnés y cursos citados en las tareas pesan.
- [x] «Técnico en…» exigido cuenta como título (caso 29, oferta 34207), sin que empeore el caso 09 de los 60: una
  enfermera con grado que mira «Auxiliar de enfermería» bajaba a «No te la recomendamos». Fuera de la parte 1 (D-415).
- [x] Medir: una pasada de 60 (hecha) y una prueba pequeña con ofertas con y sin tareas en la misma tanda; sin la puerta
  de 3 (D-431). Si cambia lo que se pide al modelo sin tareas, las tres pasadas vuelven a ser obligatorias (D-077,
  D-100). Las 30 del 26-dic solo para ajustar y comprobar que nada empeora.
  - **Límite:** solo 2 de los 39 casos de `ofertas` miden las tareas y `hay_tareas` mira si salen, no si son ciertas;
    ninguno de los 60 del `matcher` trae tareas (su petición es la misma que en `main`).
  - **Estado (28-dic):** `ofertas` aprobado (39 de 39). Una pasada de 60 (nota 0,93) con el apartado de tareas dentro
    del prompt; después pasó a `prompt_tareas.md`, solo si hay tareas: el 37 volvió a 80 en 3 de 3. Las 30 del 26-dic
    con tareas (28 aún con texto): en su franja de 21 a 20 y a dos o más, 4 y 4. Tareas revisadas a mano en 65 ofertas
    (258 tareas): 0 inventadas y 0 requisitos colados. Hojas del examen preparadas. Las tres pasadas no se hacen (D-431).
  - **Tandas mezcladas (28-dic):** 10 casos de los 60 cerca de un cambio de franja, con ofertas con tareas en la misma
    tanda, tres veces: ninguno baja de franja en dos de las tres (el 37 baja en una; el 14 sube en dos). Referencia, las
    tres pasadas grabadas de `main`, que las puntuó de una en una. Gasto medido: 2,69 de 5 USD.
  - **Sin nota:** el 14 quedó sin ella en una de las tres (el motivo no se guarda). En todo lo grabado desde el último
    cambio de `prompt.md`: con tareas en la tanda, 1 de 147; con `main`, 0 de 413.
- [ ] Examen de Mar: 30 ofertas nuevas y 5 de reserva, en dos tandas de 15; aprueba con 26, ninguna a dos y 0 inventados.
  La hoja enseña requisitos y tareas. Por hojas (D-431): la primera se corrige con tareas y sin ellas (`main`); si ya no
  puede aprobar (5 fallos, o uno a dos franjas), no se hace la segunda; se publica la versión que gane.
