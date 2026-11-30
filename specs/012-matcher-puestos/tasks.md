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
- [ ] T15 — 🛑 Puerta: 3 ejecuciones seguidas con el modelo mayor. Valen las tres pasadas de T14t y T14u si pasan todos
  los umbrales (D-086, D-113).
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
- [ ] T21 — Cierre del paso. 🛑 Revisión de Mar sobre 20 recomendaciones (a ciegas si T14 se cierra como «medida»:
  apunta la franja antes de ver la nota; D-113; aprueba con 17 de 20 en su franja, ninguna a dos y 0 datos
  inventados, D-116) y prueba manual (lote 2, con B4, D-124; la espera del modelo al puntuar sube a 240 s, D-126);
  `specs/index.md`, PRD y `docs/decisiones.md` al día; PR.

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
