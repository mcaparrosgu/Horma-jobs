---
type: plan
title: gasto por usuaria — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 017 (paso 8 del PRD). Dos ramas — topes y pantallas —, una tabla de planes (gratuito y pase) con valores de fábrica que se cambian en Admin, pases de 30 días y códigos para activarlos, saldo de paquetes, un contador de candidaturas, un solo cálculo del margen al encolar y al empezar, una candidatura de ejemplo fija, agregados para la administradora y, para la candidatura sin margen, una espera hasta mañana o guardada con pregunta, con los botones de compra ocultos hasta el cobro (D-277, D-286 a D-288). 0 € al mes. Firmado el 7-dic (D-273, D-274 y D-277) y ajustado el 9-dic con F8. Bloque V (D-337, 11-dic): tabla única de comprobaciones, agente `retocador` y relectura de lo tocado, para bajar la candidatura de 0,348 a ~0,16-0,19 USD; firmado el 11-dic (D-338). Sobre del paso, ~11,6 USD como máximo (D-331, D-337, D-338, D-345 y D-352). Bloque X (firmado el 20-dic, D-391): lotes para puntuar las ofertas nuevas cuando llegan y medida del ahorro por tramos, con su sobre aparte de 3 USD (D-376).
tags: [plan, gasto, topes, planes, avisos]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md, ../015-privacidad-cuenta/plan.md, ../018-despliegue/plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Plan

Rutas relativas a `horma/`, del 7-dic (`07f245d`). La 015 crea antes el registro de tablas con dueña y deja `/costes`
y las alertas con agregados sin identificadores; la 018, el gasto de cada llamada al terminarla, una tarea por usuaria
a la vez y `worker.periodica`: aquí se usan, no se rehacen. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** valores en `.env` (con varios planes no encaja y en el servidor obliga a reiniciar),
un presupuesto aparte para cada cosa (E13 se cumple con un solo tope extra para lo que Horma hace sola), una pantalla
nueva para el uso (va arriba en Candidaturas), una barra de consumo (texto, sin componente nuevo), contar por filas de
`candidaturas` (borrar devolvería la unidad: no vale al cobrar, D-221), avisos por correo, guardar el plan en
`usuarias` (sale de los pases), una pantalla para la candidatura de ejemplo (la de candidatura, en solo lectura) y una
para los códigos (un bloque de Admin › Costes). Lo nuevo: una tabla de planes, pases, paquetes y códigos, un contador,
un estado de preparación (`en_espera`), un cálculo del margen, dos rutas para la usuaria (uso y canje), un archivo
estático con el ejemplo y tres bloques de Admin.

## Arquitectura
```
Admin › Costes «Topes por usuaria» ─PUT─> planes y ajustes (valor y fábrica)
Admin › Costes «Códigos de pase» ─POST─> codigos_pase
«Tengo un código» ─POST /api/pase/codigo─> canjear_codigo() ─> pases (+30 días, encadenado)
periodo(usuaria, ahora) = pase en vigor → plan «pase» y sus fechas · si no → «gratuito» y el mes de Madrid
Encolar (API) ─┐
Empezar tarea (worker) ─┴─> presupuesto.margen(usuaria, tipo, sola)
      = min(día − gasto_hoy, periodo + extra_paquete − gasto_periodo, [sola] puntuar_dia − gasto_sola_hoy)
        extra_paquete = paquete_usd / paquete_candidaturas × (saldo + gastadas de paquete en el periodo)
        y, en candidatura, cupo = lo que queda del pase + saldo de paquete
      ├─ hay margen ─> la tarea corre con ese tope (RT-14)
      └─ sin margen ─> candidatura: en_espera (día: «mañana»; periodo o cupo: «guardada») · propias y perfil
                       aplazados · lo demás, SinPresupuesto con fecha
Candidatura preparada por primera vez ─> consumo +1 (del pase o del paquete) y contada_en (misma transacción)
comprobar_aplazadas (cada 5 min) ─> propias, perfil y candidaturas «mañana», si hay margen; las «guardadas», nunca
GET /api/uso ─> plan, contador, avisos y fecha (sin importes); guardadas, si vuelve a tener candidaturas; compra: null
candidatura.html?ejemplo ─> static/ejemplo/candidatura.json (fija, sin gasto)
comprobar_alertas ─> «Hoy N usuarias han llegado a su tope…» (sin identificadores)
```

## Datos (migración `s17_gasto`; número, al fusionar)
- **`planes`** (sin dueña): `clave` (PK: `gratuito` y `pase`), `nombre`, `candidaturas_periodo`, `tope_periodo_usd`,
  `tope_dia_usd`, `tope_dia_paquete_usd`, `puntuar_dia_usd`, `fabrica` jsonb (los cinco de fábrica). `CHECK` ≥ 0.
  Semilla (RF-17.3; D-286 a D-288): `pase` con 20, 8,00, 2,00, 2,00 y 0,10; `gratuito` con 0, 0,30, 0,30, 0,50 y 0.
  Lectura para `horma_app`; escritura, solo en modo sistema (Admin).
- **`ajustes_sistema`** (migración 0035, D-169), cuatro claves nuevas con su fábrica: `pase_dias` (30),
  `paquete_candidaturas` (5), `paquete_usd` (1,20) y `gratuito_puntuar` (10).
- **`pases`** (con dueña): `id`, `usuaria_id`, `desde`, `hasta` (timestamptz), `origen` (`codigo`, `compra` o
  `migracion`; `CHECK`), `codigo` (nulo o el canjeado), `creado_en`. Índice por (`usuaria_id`, `hasta`).
- **`paquetes`** (con dueña): `id`, `usuaria_id`, `candidaturas` (5), `origen` (`compra`), `creado_en`. Sin filas
  hasta el cobro, salvo en los tests.
- **`codigos_pase`** (sin dueña): `codigo` (PK), `usos_max` (1 de fábrica), `usos`, `caduca_en` (nula), `activo`,
  `creado_en`. Escritura solo en modo sistema. `canjear_codigo(u, codigo)` (`SECURITY DEFINER`) comprueba, suma el uso
  y crea el pase en una transacción; un mismo código no da dos pases a la misma usuaria.
- **`consumo`** (con dueña): `usuaria_id`, `periodo_desde` (timestamptz: inicio del pase o día 1 del mes de Madrid),
  `del_pase` y `de_paquete` int; PK (`usuaria_id`, `periodo_desde`). El saldo de paquete es la suma de `paquetes`
  menos la de `de_paquete`.
- **`usuarias.puntuadas_gratis_en`**: timestamptz, nula hasta que el gratuito puntúa sus 10 (RF-17.11b).
- **`candidaturas`**: `contada_en` timestamptz (nula hasta que cuenta) y `contada_de` (`pase` o `paquete`).
  `preparacion` admite `en_espera`, con `espera` (`manana` o `guardada`, nula fuera de la espera; `CHECK`) y
  `espera_desde` timestamptz (de qué periodo es, para la pregunta de RF-17.21 y para no cruzar de periodo, RF-17.20).
  Una en espera ocupa el sitio de la oferta (el índice único parcial de las vivas): no se pide dos veces.
- **`tareas.sola`**: boolean, por defecto `false`; `true` solo en lo que se puntúa al abrir Ofertas y en las 10 del
  gratuito.
- **Pases, paquetes y consumo, en el registro de tablas con dueña** de la 015 (`web/privacidad/registro.py`), con RLS.
- **Datos:** cada usuaria que ya existe recibe un pase de 30 días desde el día de la migración (`origen = migracion`).
- **Funciones** (como `gasto_hoy_usuaria`, migración 0022: `SECURITY DEFINER`, solo para ella o en modo sistema):
  `gasto_periodo_usuaria(u, desde)`, `gasto_sola_hoy(u)` y `saldo_paquete(u)`. Para Admin, `uso_por_usuaria()`
  devuelve una fila de agregados (medias, p90, máximos y recuentos de RF-17.24), sin identificadores (RF-15.24). Las
  tareas terminadas duran 90 días (RF-15.26): el periodo cabe.

## Rama `gasto-topes` (P, M, C, S, E, códigos y la alerta; RF-17.1 a 17.13, 17.20 a 17.24c, 17.26 a 17.28)
- **Margen (`web/services/presupuesto.py`):** `periodo(s, usuaria, ahora)` (plan, inicio y fin: el pase en vigor o el
  mes de Madrid; un solo sitio, RF-17.4); `margen(s, usuaria, tipo, sola)` devuelve el USD que queda, con el extra del
  paquete (RF-17.1c), y, si no queda, el motivo (`dia`, `periodo`, `cupo`) y la fecha de vuelta. `encolar` y
  `encolar_oferta_propia` lo usan; `SinPresupuesto` lleva motivo y fecha. `restante_hoy` se retira.
- **Pases y códigos (`web/services/pases.py`, `web/routers/pase.py`):** `activar_pase` (30 días; encadena si hay otro
  en vigor), `canjear(s, usuaria, codigo)` con límite de ritmo (RF-4.6d) y `POST /api/pase/codigo` con `exigir_csrf`.
  Admin: `GET` y `POST /api/costes/codigos` y `POST /api/costes/codigos/{codigo}/desactivar`, con
  `exigir_admin_con_csrf`; la respuesta lleva usos, nunca quién canjeó.
- **Worker (`web/queue/worker.py`):** `_restante_del_dia` se sustituye por `presupuesto.margen` (un solo cálculo,
  RF-10.9b). Una candidatura que empieza sin margen no llama al modelo: pasa a `en_espera`, «mañana» si falta el día
  y «guardada» si falta el periodo o el cupo. `_Candidatura.guardar` cuenta la
  candidatura (`consumo` +1, del pase mientras le queden y después del paquete, y `contada_en`) en la misma
  transacción, solo si `contada_en` es nula y queda `lista` o `pendiente_de_ti`.
- **Puntuar sola (`web/services/recomendaciones.py`):** con pase, `recomendar(..., motivo_pedido)` encola con
  `sola = True` si el motivo es `abrir`; guardar «Qué buscas» y `puntuar_ahora`, con `sola = False`. En el gratuito,
  `abrir` o guardar «Qué buscas» encolan una sola vez las `gratuito_puntuar` más parecidas, con `sola = True` y sin el
  tope propio, y marcan `puntuadas_gratis_en`; después, nada. `puntuar_ahora` en el gratuito, solo con saldo de
  paquete (si no, 409 con el motivo). El flujo `recomendar` no cambia: su tope de coste ya corta las tandas.
- **Candidatura sin margen (`web/services/candidaturas.py`, D-277):** `crear(..., esperar)` sin margen no encola:
  con `esperar` («Preparar mañana», «Guardar oferta» o «Guardar para enero») la crea en `en_espera` con su motivo y devuelve la fecha;
  sin él, responde 409 con motivo y fecha, para que la pantalla ofrezca el botón (nunca se guarda sin que ella pulse).
  `preparar_en_espera(engine)`, desde `comprobar_aplazadas`, encola las «mañana» por `espera_desde` mientras haya
  margen; si `espera_desde` es de un periodo anterior, la pasa a «guardada» (RF-17.20). Antes de encolar mira que la
  oferta siga abierta (RF-011); si no, la cierra con el texto de RF-17.21b. Rutas nuevas, con `exigir_csrf`:
  `POST /api/candidaturas/{id}/preparar` (una guardada; con margen, encola; sin él, 409 con fecha),
  `POST /api/candidaturas/guardadas/preparar` («Preparar las N», hasta donde llegue el margen) y
  `DELETE /api/candidaturas/{id}` («Quitar», solo si está en espera; no gasta).
- **Configuración:** `presupuesto_diario_usd` sale de `config.py` y de `.env.example` (lo sustituye `planes`).
  `intervalo_recomendar_min` y los topes por tipo (RT-14) se quedan.
- **Alerta (`web/alertas.py`):** tipo `tope_usuarias`, una al día, con el recuento de usuarias en su tope del día y
  del periodo, por una función de agregados.

## Rama `gasto-pantallas` (U, A, L; RF-17.14 a 17.19, 17.22, 17.24, 17.24b, 17.25, 17.27)
- **Ruta de la usuaria (`web/routers/uso.py`, `web/services/uso.py`):** `GET /api/uso` →
  `{plan: "gratuito" | "pase", candidaturas: {usadas, total, paquete, pase_hasta, pase_acabo}, aviso: null |
  "quedan_pocas" | "agotadas" | "sin_plan" | "dia" | "periodo", vuelve, puntuar_sola_agotado, puntuar_ahora,
  guardadas: null | {total, abiertas}, compra: null}`. Sin importes (RF-17.19). `guardadas` sale cuando vuelve a tener
  candidaturas y margen (RF-17.21). `compra` es el hueco de los botones de compra (D-277, D-288): hoy siempre nulo;
  con el cobro llevará precios y enlaces, sin tocar la pantalla.
- **Candidatura de ejemplo (RF-17.16c):** `static/ejemplo/candidatura.json`, generado una vez con el flujo real sobre
  una persona y una oferta inventadas (`scripts/ejemplo_candidatura.py`, ~0,2 USD) y revisado a mano antes de
  guardarlo; `static/candidatura.js` lo pinta con `?ejemplo`, en solo lectura y con el aviso de RF-17.16c.
- **Pantallas:** `static/candidaturas.js` (contador y avisos arriba, el texto del gratuito con «Ver un ejemplo» y
  «Tengo un código», y el canje); `static/ofertas.js` («Preparar candidatura» pasa a «Preparar mañana», «Guardar
  oferta» o «Guardar para enero», o abre el aviso del gratuito, con sus textos; «Con un paquete o un pase…» en las
  ofertas sin puntuar del gratuito; línea de RF-17.13; L2: el aviso sale al cargar con `/api/uso`; L3: «Puntuar
  ahora» desactivado al abrir); `static/candidaturas.js` (además, la pregunta al volver a tener candidaturas con
  «Preparar las N», y cada una en espera o guardada con su texto y «Quitar»); `static/candidatura.js` (el estado
  `en_espera` y el ejemplo). Los avisos de «agotadas», «periodo» y «sin_plan» llevan el hueco de `compra`, primero y
  sin pintar mientras sea nulo;
  `static/perfil.js` (aviso del perfil con fecha). Textos en `static/textos.js`; se retiran «presupuesto» y «límite de
  gasto». `tests/test_textos_usuaria.py` añade «presupuesto», «gasto» e importes en USD a `PROHIBIDAS`.
- **Admin (`static/costes.html` y `costes.js`, `web/services/costes.py`, `web/routers/costes.py`):** «Topes por
  usuaria» con los cinco valores de cada plan y los cuatro ajustes del pase, el paquete y el gratuito, su fábrica,
  «Volver al de fábrica» y los avisos de RF-17.25; `PUT /api/costes/planes/{clave}` y `POST
  /api/costes/planes/{clave}/fabrica`, con `exigir_admin_con_csrf`. «Códigos de pase»: crear, lista con usos y
  desactivar (rutas de la primera rama). «Uso por usuaria», de `uso_por_usuaria()`.
- **Documentación:** `specs/system.md` (tablas nuevas y presupuesto por plan), README (la línea del 1 USD al día),
  RF-8.5 y RF-10.9d marcados como sustituidos, y la landing, si habla de límites.

## Bloque V · Segunda vuelta: retoque por frase (RF-17.29 a 17.38; D-337)
Rutas de la rama `segunda-vuelta` (#150, D-331), sobre la que se construye. Sin migración ni pantalla.

**Simple primero. Descartado:** reutilizar los redactores para el retoque (devuelven el documento entero: el coste no
baja), arreglar las frases solo con código (no sabe reescribir sin inventar), rebajar comprobaciones (D-337: ninguna de
veracidad), citas por número de línea (B, mejora) y dar la forma como sugerencia (C). Lo nuevo: una tabla, un agente
pequeño en salida, un paso del flujo y una entrada opcional del juez.

```
redactar_cv → redactar_carta → comprobar → leer → juzgar
juzgar ─> decidir_vuelta(fallos, COMPROBACIONES) por documento:
   nada ─────────────> componer
   retoque ──────────> retocar: código (saludo) + retocador(trozos de los dos) → empalmar → comprobar
                        → leer (si se tocó el CV) → juzgar(relectura: solo lo tocado) → componer
   rehacer ──────────> redactar_cv → redactar_carta (o solo la carta, con el retoque del CV antes) → como hoy
```

**Piezas:**
- **`horma/tools/comprobaciones.py` (nuevo):** `Comprobacion` (`clave`, `documento`, `origen`, `gravedad`, `alcance`,
  `remedio`, `instruccion` para el retocador y `trozo_fijo` para las preguntas sin frase), `COMPROBACIONES` (la tabla de
  abajo), `Fallo` (`clave`, `documento`, `trozo`, `motivo`: el texto del aviso de hoy), `localizar(fallos, cv, carta)` y
  `decidir_vuelta(...)` → `{"cv": None | "retoque" | "rehacer", "carta": …}` con los trozos (RF-17.30, 17.35). Un test
  recorre todas las claves que emiten las comprobaciones y exige su fila.
- **Comprobaciones existentes:** devuelven `Fallo` en lugar de texto; quien hoy espera texto (componer, la recomprobación
  al editar de RF-13.19) usa `motivo`, igual que ahora. `rubrica_carta`: la copia frente al CV pasa a «línea entera de 6
  o más palabras» (RF-17.33). `panel.pistas`: E2 sin cifra en las fuentes va a «Cómo lo leerán» y no al retoque
  (RF-17.34).
- **`horma/agents/retocador/` (nuevo; RT-01):** `prompt.md` (reglas de veracidad de los redactores, citar literal, una
  idea por frase, no cambiar lo que no se pide, mismo registro que las frases vecinas; sin rúbricas enteras: cada trozo
  trae la suya), `schemas.py` (`EntradaRetocador`: `trozos` [{`id`, `documento`, `alcance`, `texto`, `anterior`,
  `siguiente`, `citas`, `respaldo`, `reglas`}], `tratamiento`, `guia_estilo`; `SalidaRetocador`: `trozos` [{`id`,
  `texto`, `traza`, `sin_arreglo`}], `instrucciones_embebidas`), `agent.py` (`modelo = "mayor"`).
- **`horma/agents/juez_candidatura/`:** `PreguntaPersona.frase` opcional (RF-17.35) y `EntradaJuezCandidatura.relectura`
  opcional: con ella, `cv` y `carta` llevan solo los trozos tocados, `cv_maestro` solo sus fragmentos citados y
  `preguntas` las que se repiten (RF-17.36). El código descarta lo que llegue fuera de eso.
- **`horma/flows/candidatura.py`:** paso `retocar` (código, `retocador`, empalme con RF-17.32 y `comprobar`);
  `juzgar` usa `decidir_vuelta`; `tras_juzgar` → `retocar` | `redactar_cv` | `redactar_carta` | `componer`;
  `tras_comprobar` → `leer` si cambió el CV. `vuelta` (`retoque` o `rehacer`) y `trozos`, claves internas del estado.
  Plain y LangGraph comparten la definición (RT-12).
- **Evals:** `evals/retoque/` (casos de las 11 trazas pagadas de F24b, personas inventadas) con `veracidad` ≥ 1,00 y
  `arreglados` ≥ 0,80 en `evals/umbrales.json`. En `cv`, el proveedor simulado responde también al `retocador`.
- **`scripts/diagnostico_segunda_vuelta.py`:** hasta `componer`; por caso, coste por agente, vuelta, trozos y lo que
  queda; para antes de pasar de `--tope`.
- **Documentación, al cerrar:** `specs/system.md` (el agente y la vuelta), PRD paso 8 (coste medido) y
  `specs/index.md`.

**Tabla de partida** (`COMPROBACIONES`; se ajusta con la clasificación de las 11 candidaturas, T18):

| Comprobación | Doc. | Gravedad | Alcance (trozo) | Remedio |
|---|---|---|---|---|
| Trazabilidad (RT-08): frase sin cita, fragmento que no está, término sin respaldo, fecha que no está | los dos | veracidad | frase | retoque |
| Rasgo personal (RT-09) | los dos | veracidad | frase | retoque |
| Muletilla de IA (RF-5.4) | los dos | forma | frase | retoque |
| Resumen de más de 80 palabras (RF-13.5) | CV | forma | bloque: resumen | retoque |
| Más de 5 líneas o verbo inicial repetido en un puesto (RF-13.5) | CV | forma | bloque: puesto | retoque |
| Línea de más de 30 palabras; 6 palabras copiadas de la oferta (RF-13.5) | CV | forma | frase | retoque |
| Fecha imposible o periodo al revés (`validar_cv`) | CV | veracidad | frase | retoque |
| CV largo o corto, falta Experiencia o Formación (`validar_cv`); formato para programas (`medir_ats`) | CV | forma | documento | rehacer |
| Palabra de la oferta con origen (RF-3.5, D-331) | CV | aviso | — | aviso (sugerencia) |
| Requisito sin origen (RF-3.5) | CV | aviso | — | aviso (hueco) |
| Saludo distinto del de RF-13.10 | carta | forma | frase: saludo | código |
| Longitud fuera de 120-250 (K1) | carta | forma | bloque: párrafo más largo o más corto | retoque |
| Párrafos fuera de 3-4 (K1) | carta | forma | documento | rehacer |
| Párrafo de más de 90 (K2) | carta | forma | bloque: ese párrafo | retoque |
| Frase media de 25 o más (K2) | carta | forma | frase: las de más de 25 | retoque |
| No nombra la empresa o el puesto (K3) | carta | forma | bloque: primer párrafo | retoque |
| Copia de la oferta (K5) o de una línea entera del CV (RF-17.33) | carta | forma | frase | retoque |
| Tratamientos mezclados (K7) | carta | forma | frase: las del otro tratamiento | retoque |
| Todos los párrafos empiezan igual (K9) | carta | forma | frase: primeras de los párrafos 2.º y siguientes | retoque |
| Cierre con condiciones (K10) | carta | forma | bloque: último párrafo | retoque |
| Lista negra (K12) | carta | forma | frase | retoque |
| Criterio del lector con respaldo (RF-13.16) | CV | forma | frase: la línea que cita su respaldo, o el resumen | retoque |
| E1 · E5 | CV | forma | frase del juez, o resumen (E5, con el titular) | retoque |
| E2 (RF-17.34) | CV | forma | frase del juez, o los dos puestos más recientes | retoque con cifra en las fuentes; si no, aviso |
| E3 · E4 | CV | forma | frase del juez; sin ella, documento | retoque o rehacer |
| E6 · E7 · E8 · E9 | carta | forma | frase del juez, o primera frase, 2.º párrafo, primer párrafo y penúltimo párrafo | retoque |
| E10 | carta | forma | frase: las del otro tratamiento | retoque |
| Juez: `sin_origen`, `inflado`, `promesa`, `incoherente`, `rasgo_personal` | los dos | veracidad | frase del juez | retoque |
| Juez: `repite_cv`, `suena_a_ia` | carta; los dos | forma | frase del juez | retoque |

Reglas comunes (RF-17.30): más de 6 trozos en un documento o un trozo que no se localiza, a rehacer; CV rehecho, carta
rehecha; una sola vuelta. Las instrucciones embebidas siguen sumándose como hoy (NFR-03).

## Bloque X · Lotes y medida del ahorro (RF-17.39 a 17.52; D-376 a D-378 y D-391)
**Simple primero. Descartado:** una tabla de lotes con sus datos (basta una columna en `tareas`; sí hay una
tabla mínima, `lotes_por_borrar`, solo con el identificador de lo que falta borrar: T22, 0080), otra cola (sirve la periódica
`lotes`, cada 5 min), una barra de avance (no hay avance que enseñar: el lote vuelve entero), guardar el mapa de
marcadores (se recalcula al volver) y una pantalla para la medida (se lee por SQL). Lo nuevo: un estado y dos columnas en
`tareas`, dos en `llm_llamadas`, un tipo de tarea, borrar y cancelar lotes, un valor de Admin y un ajuste apagado. También
descartado: una hora fija para puntuar (la ingesta no tiene hora: cada fuente vuelve a las ~23 h de su pasada anterior).

```
periódica `lotes`, catálogo en calma ─> por cada usuaria con pase, ultima_entrada < 3 días y ofertas recién analizadas
                                         └─> puntuar_lote (sola)
Abrir Ofertas (pase) ─> ultima_entrada = ahora ─> recomendar (sola) ─> 10 en vivo ─> quedan ofertas y margen, y LOTES_USUARIAS encendido
                                                             └─> puntuar_lote (sola): estimar ─> enviar ─> en_lote
periódica `lotes` (5 min) ─> recoger catálogo (como hoy) + en_lote de cada usuaria
      volvió ──> recomendar con YaRespondida ─> guardar (sin pisar) ─> hecha ─> borrar el lote
      24 h ────> cancelar ─> hecha, ofertas sin puntuar ─> borrar al terminar
      baja ────> cancelar ─> no guardar nada ─> borrar al terminar
periódica diaria ─> lotes del espacio sin anotar y de más de 1 h ─> cancelar y borrar
```

**Datos (una migración; número, al fusionar):**
- `tareas`: estado `en_lote` (amplía el `CHECK`), `lote` jsonb (`id`, `enviado_en`, `estimado`, `ofertas`,
  `recogido_en`, `cancelar`, `borrado_en`) y `primeras_notas_en` timestamptz. `reclamar_tarea` solo mira `en_curso`: una
  tarea en lote no para las demás de la usuaria.
- `llm_llamadas`: `tokens_pensamiento` int y `ofertas` smallint, nulas en lo anterior.
- `ajustes_sistema`: `puntuar_dias_activa`, 3 de fábrica (0: solo al abrir Ofertas). `GRANT UPDATE (ultima_entrada)` en
  `usuarias` para `horma_app`, como el de `puntuadas_gratis_en` (0064).
- `gasto_hoy_usuaria`, `gasto_periodo_usuaria` y `gasto_sola_hoy` suman además `lote->>'estimado'` de las `en_lote`
  (RF-17.40). `pedir_baja_cuenta` marca `cancelar` en las `en_lote` en vez de cerrarlas a secas (RF-17.46).

**Piezas:**
- **`horma/llm/gateway.py`:** se saca de `completar` la preparación de la entrada (tapar y señales) a una función que usan
  los dos caminos: `completar` y `lotes.peticion` (hoy `peticion` manda `entrada.model_dump_json()` sin tapar: vale para el
  catálogo, no para usuarias). `completar` guarda `tokens_pensamiento` y `ofertas`; este lo da el agente (`unidades(entrada)`,
  nulo salvo en `matcher`).
- **`horma/llm/lotes.py`:** `ClienteLotes` gana `cancelar`, `borrar` y `listar`; `estimar` recibe la salida esperada (hoy
  1.600 tokens fijos, los del analizador; el `matcher`, 320 por oferta: medido 8,3-9,2k por 30, T35).
- **`horma/llm/anthropic_proveedor.py`:** los tres métodos nuevos, `thinking_tokens` (`usage.output_tokens_details`; el SDK
  2.8.0 ya lo trae) y, para medir, `esfuerzo` y `sin_pensar`. La marca de caché de 1 h, solo en los lotes del catálogo: en
  los de una usuaria, con una o dos peticiones, escribirla (2 veces la entrada) cuesta más de lo que ahorra leerla.
- **`horma/agents/base.py`:** `esfuerzo` y `sin_pensar`, opcionales, como `modelo`. Solo cambian en un agente cuando su
  tramo vale (RF-17.51). Para medir sin tocar el agente, `horma eval correr` y el guion de diagnóstico ganan
  `--agente <nombre> --modelo … --esfuerzo … --sin-pensar`, y `eval correr`, varios `--solo`.
- **`horma/flows/recomendar.py`:** `crear(..., primera=PRIMERA)`: al recoger, la tanda entera del lote de una vez. El
  reintento de citas, en vivo, como en la ingesta, dentro del margen.
- **`horma/web/queue/`:** manejador `puntuar_lote`, que deja la tarea `en_lote`; `lotes.py` recoge los de usuarias con
  `sesion_de` de cada una y `contexto.de_usuaria`. `custom_id`, un número al azar, no el de la usuaria.
- **Disparador (`web/queue/lotes.py`, al final de la periódica):** `catalogo_en_calma(s)` (ninguna `ejecuciones_ingesta`
  `pendiente` o `en_curso` y ninguna oferta del catálogo `en_lote`; las que esperan al tope de mañana no cuentan) y
  `usuarias_para_puntuar(s)` (pase, perfil, cuenta abierta, `ultima_entrada` reciente, sin otro lote en marcha y con alguna
  candidata cuyo `procesada_en` sea posterior a su última tarea `sola`). Encola un `puntuar_lote` por usuaria.
- **`horma/web/services/recomendaciones.py`:** `recomendar` con motivo `abrir` apunta `ultima_entrada` antes de nada (hoy
  solo se apunta al iniciar sesión, que dura 7 días). Con los lotes encendidos, al abrir se limita a 10 y el resto excluye
  lo que ya está en un lote; con un lote sin volver, las 10 en vivo salen una vez (marca en `lote`). `/api/uso` lleva
  `en_lote` (cuántas) para el texto de `static/textos.js`.
- **`horma/config.py`:** `LOTES_USUARIAS`, apagado. El barrido diario solo corre con él encendido: cuenta con que el
  espacio de Anthropic es solo de ese Horma («Horma producción» lo es).

**Coste por usuaria de lo que Horma puntúa sola** (F30 [E]; caso de 36 ofertas nuevas; «por pase», sobre los 3,0 USD de F29
para quien entra cada día):

| | Antes | Con el bloque X, si entra a menudo | El día que vuelve tras más de 3 sin entrar |
|---|---|---|---|
| 36 ofertas nuevas | ~0,13 USD | ~0,065 USD, todo listo al abrir | ~0,10 USD: 10 en ~20 s y el resto en ~1 h |
| Por pase | 3,0 USD | **1,5 USD (−1,5)** | Si fuera siempre así, −0,8 a −1,2 |
| Se paga sin que lo mire | 0 | ~0,20 USD por ausencia (3 lotes); ~0,30 con el tope agotado cada día | 0 |

El tope de 0,10 USD al día no cambia: con lotes caben unas 45-55 ofertas. Hoy se pasa en una tanda de 30, como admite RF-17.8
(un día con 40 ofertas cuesta ~0,17 USD, calculado con lo medido en T35); un lote se estima antes y no lo pasa.

## Bloque Y · Traza por candidatura (RF-17.53 a 17.59; D-298, D-426 y D-427)
**Simple primero. Descartado:** Langfuse o LangSmith (aclaraciones, Y-P1), una pantalla propia (cabe en Costes), guardar el
estado entero de cada paso (repite el CV y la oferta en los pasos de código), columnas de texto en `llm_llamadas` (rompe RT-06 y
su plazo de 12 meses) y un interruptor (la regla es ser administrador). **Lo nuevo:** una tabla, una función de lectura, dos
rutas y un apartado.

```
puerta única ─> Llamada + textos tapados (solo si se piden) ─> worker.guardar_llamada, una transacción:
                    ├─ llm_llamadas (como hoy, sin texto)
                    └─ trazas (texto; solo candidatura, releer y envio de un administrador)
Admin › Costes ─> GET /api/costes/trazas ─> GET /api/costes/trazas/{candidatura} ─> traza_de_candidatura()
```

**Datos (migración 0077, `s17_traza`; apunta a la última de `main` al fusionar):**
- `trazas`: `id`, `usuaria_id` (→ `usuarias`), `candidatura_id` (→ `candidaturas`, `ON DELETE CASCADE`), `llamada_id` (único, →
  `llm_llamadas`, `ON DELETE CASCADE`), `entrada` text, `salida` text nula y `creada_en`. RLS `propia`; `SELECT`, `INSERT` y
  `DELETE` para `horma_app`; índice por `candidatura_id`.
- `traza_de_candidatura(p_candidatura)`, `SECURITY DEFINER`: une `trazas` con `llm_llamadas` y filtra por
  `usuaria_id = app_usuaria()`. `horma_app` sigue sin `SELECT` en `llm_llamadas`.
- `borrar_vencidos` borra además las `trazas` de más de 30 días y devuelve cuántas (cambia lo que devuelve: `DROP` y `CREATE`).
- **Deshacer:** el `downgrade` borra la tabla y sus textos, y deja `borrar_vencidos` como en 0054. Nada más depende de ella.

**Piezas:**
- **`llm/metricas.py`:** `Llamada` gana `textos` (entrada y salida; nulo por defecto y fuera del `repr`). `capturar` gana
  `con_textos`. `registrar` guarda en `_registro` una copia sin textos.
- **`llm/gateway.py`:** si alguien los pide, `cerrar` adjunta `usuario` (ya tapado) y el último `r.texto` (antes de `reponer`).
- **`web/queue/worker.py`:** antes de `capturar` se calcula la candidatura que se traza: nula si el tipo no es `candidatura`,
  `releer` o `envio` (con `envios.candidatura_id`), o si el `google_sub` de su dueño no está en `ajustes().admins()`.
  `guardar_llamada` escribe la traza en la misma transacción; si falla, la llamada pasa a `sin_guardar`, que al final guarda
  solo el gasto (RF-17.59). `_plazos` anota las trazas borradas.
- **`web/repositories/trazas.py`:** `guardar`, `candidaturas` (las que tienen traza, con puesto y empresa), `una` y
  `borrar_todas`. El `llamada_id` sale de `currval('llm_llamadas_id_seq')`: `RETURNING` pediría `SELECT`.
- **`web/routers/costes.py` y `services/costes.py`:** las dos rutas, con `exigir_admin` y `sesion_de` (la RLS del propio
  administrador). Otra candidatura o una sin traza: 404.
- **`static/costes.html` y `costes.js`:** un `select` y una tabla con el estilo de `tabla-costes`; la entrada y la salida, en
  `<details>`, con el JSON sangrado y `textContent`.
- **Borrado:** `trazas` en `privacidad/registro.py`, antes de `candidaturas`; `services/cv.py` llama a `borrar_todas` al eliminar
  un CV.

## Costes
| Qué | Cuánto |
|---|---|
| Infraestructura y proveedores | 0 € al mes: todo en la base y el servidor que ya hay |
| Por usuaria | Nada más: menos, porque se acota lo que Horma puntúa sola (peor caso, 8 USD por pase en vez de 30 al mes; una alta gratuita, ~0,13 USD) |
| Tests | 0 USD: proveedor simulado |
| Coste medio de una candidatura (T11) | 0 USD: se lee de `llm_llamadas` |
| Candidatura de ejemplo, una vez con el flujo real (T08b) | ~0,2 USD |
| Pruebas de Mar en el servidor (unas pocas candidaturas reales con los topes bajados) | ≤ 0,8 USD (T12; dentro del sobre por D-338) |
| Diagnóstico de la segunda vuelta repetido y eval `cv` real, incompleto (D-331, T11b) | Gastado: el sobre lleva 4,70 USD |
| Medida del bloque V (T18): diagnóstico hasta el final (~1), eval `retoque` (~0,1) y eval `cv` real (≤ 2,6) | ~3,7 USD |
| Por candidatura, con el bloque V | De 0,348 a ~0,16-0,19 USD [E] (F24b); límite de los topes, ~0,24 |
| **Sobre del paso** | **~11,6 USD como máximo** (D-352; D-338 lo dejó en ~9,2 con T12, D-345 en ~10,6; era 1 y D-331 lo subió a 4,5); el agente para si va a pasarlo |
| Bloque X: medida por tramos, **sobre aparte** (D-376) | ≤ 3 USD; lo probable, ~1,2 [E] (F29). Construirlo, 0 USD: proveedor simulado |
| Bloque X: confirmar lo que valga (RF-17.51) | Hasta 6,9 USD; se pide aparte |
| Bloque Y: construir y probar | 0 USD (proveedor simulado) y 0 € al mes. Se mira en el servidor con la siguiente candidatura de Mar, sin gasto añadido |

## Orden y cruces
1. Carril A, tras el paso 7 (semanas 4 y 5, F17). Necesita en `main` la 015 (registro de tablas, `/costes` sin
   identificadores) y la 018, parte 1 (ya fusionada, #82).
2. `gasto-topes` primero; `gasto-pantallas` se construye sobre ella y se fusiona después (10-dic).
3. Cruces: `web/queue/worker.py` (018, 015, 016, 011), `web/services/presupuesto.py` (018),
   `web/services/candidaturas.py` (013, 016), `static/ofertas.js`, `candidaturas.js` y `textos.js` (013, 015, 016,
   011), `web/alertas.py` y `/costes` (015). La segunda en fusionar trae `main`; la migración se numera al fusionar.
4. Bloque V: carril A, 3-4 días, en la rama de #150 (`segunda-vuelta`) con `main` traído; no cruza con `gasto-topes` ni
   `gasto-pantallas` (toca `flows/`, `tools/`, `agents/` y `evals/`). Se fusiona tras su medida (T18), antes de T12.
5. Bloque X: carril B, en la rama `lotes-medida`, por este orden: registro (T21) → regla y examen del `matcher` (D-386, en la
   012) → lotes (T22 a T24) y medida (T25, T26) → encender y cerrar (T27). El registro va antes del examen para que el
   examen ya dé datos. Cruces: `web/queue/worker.py`, `web/queue/lotes.py`, `llm/gateway.py`, `static/ofertas.js` y
   `textos.js`, y `pedir_baja_cuenta` (015). La frase de la política va en la versión que toque (D-311, #27).
6. Bloque Y: carril B, ~1 día, rama `traza`, tras T21 (toca la misma puerta y el mismo `worker`; migración 0076) y sin esperar a
   T22. Cruces: `static/costes.*` (cobro, 019), `web/privacidad/registro.py` y `web/services/cv.py`.
