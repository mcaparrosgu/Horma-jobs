---
type: plan
title: gasto por usuaria — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 017 (paso 8 del PRD). Dos ramas — topes y pantallas —, una tabla de planes con valores de fábrica que se cambian en Admin, un contador de candidaturas, un solo cálculo del margen al encolar y al empezar, agregados para la administradora y, para la candidatura sin margen, una espera hasta mañana o guardada con pregunta el día 1, con el hueco oculto de «Añadir 5 candidaturas» (D-277). Sin agente nuevo, 0 € al mes y un sobre de 1 USD. Firmado el 7-dic (D-273, D-274 y D-277).
tags: [plan, gasto, topes, planes, avisos]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md, ../015-privacidad-cuenta/plan.md, ../018-despliegue/plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Plan

Rutas relativas a `horma/`, del 7-dic (`cf3eafe`). La 015 crea antes el registro de tablas con dueña y deja `/costes`
y las alertas con agregados sin identificadores; la 018, el gasto de cada llamada al terminarla, una tarea por usuaria
a la vez y `worker.periodica`: aquí se usan, no se rehacen. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** valores en `.env` (con varios planes no encaja y en el servidor obliga a reiniciar),
un presupuesto aparte para cada cosa (E13 se cumple con un solo tope extra para lo que Horma hace sola), una pantalla
nueva para el uso (va arriba en Candidaturas), una barra de consumo (texto, sin componente nuevo), contar por filas de
`candidaturas` (borrar devolvería la unidad: no vale al cobrar, D-221) y avisos por correo. Lo nuevo: una tabla de
planes, un contador, un estado de preparación (`en_espera`), un cálculo del margen, una ruta para la usuaria y dos
bloques de Admin.

## Arquitectura
```
Admin › Costes «Topes por usuaria» ─PUT─> planes (valor y fábrica)
Encolar (API) ─┐
Empezar tarea (worker) ─┴─> presupuesto.margen(usuaria, tipo, sola)
      = min(día − gasto_hoy, mes − gasto_mes, [sola] puntuar_dia − gasto_sola_hoy)  y, en candidatura, cupo
      ├─ hay margen ─> la tarea corre con ese tope (RT-14)
      └─ sin margen ─> candidatura: en_espera (día: «mañana»; mes o cupo: «guardada») · propias y perfil aplazados
                       · lo demás, SinPresupuesto con fecha
Candidatura preparada por primera vez ─> consumo +1 y contada_en (misma transacción)
comprobar_aplazadas (cada 5 min) ─> propias, perfil y candidaturas «mañana», si hay margen; las «guardadas», nunca
GET /api/uso ─> el día 1, las guardadas del mes anterior para la pregunta (ella confirma)
GET /api/uso ─> contador, avisos y fecha (sin importes)
comprobar_alertas ─> «Hoy N usuarias han llegado a su tope…» (sin identificadores)
```

## Datos (migración `s17_gasto`; número, al fusionar)
- **`planes`** (sin dueña): `clave` (PK), `nombre`, `candidaturas_mes`, `tope_dia_usd`, `tope_mes_usd`,
  `puntuar_dia_usd`, `fabrica` jsonb (los cuatro de fábrica). `CHECK` ≥ 0. Semilla: `base` con 30, 2,00, 10,00 y
  0,10 (RF-17.3, D-273). Lectura para `horma_app`; escritura, solo en modo sistema (Admin).
- **`usuarias.plan`**: `text NOT NULL DEFAULT 'base' REFERENCES planes(clave)`.
- **`consumo`** (con dueña): `usuaria_id`, `mes` (date, día 1 del mes de Madrid), `candidaturas` int; PK
  (`usuaria_id`, `mes`). RLS por usuaria; en el registro de tablas con dueña de la 015 (`web/privacidad/registro.py`).
- **`candidaturas`**: `contada_en` timestamptz (nula hasta que cuenta). `preparacion` admite `en_espera`, con
  `espera` (`manana` o `guardada`, nula fuera de la espera; `CHECK`) y `espera_desde` timestamptz (de qué mes es,
  para la pregunta del día 1 y para no cruzar de mes, RF-17.20). Una en espera ocupa el sitio de la oferta (el índice
  único parcial de las vivas): no se pide dos veces.
- **`tareas.sola`**: boolean, por defecto `false`; `true` solo en lo que se puntúa al abrir Ofertas.
- **Funciones** (como `gasto_hoy_usuaria`, migración 0022: `SECURITY DEFINER`, solo para ella o en modo sistema):
  `gasto_mes_usuaria(u, desde)` y `gasto_sola_hoy(u)`. Para Admin, `uso_por_usuaria()` devuelve una fila de agregados
  (medias, p90, máximos y recuentos de RF-17.24), sin identificadores (RF-15.24). Las tareas terminadas duran 90 días
  (RF-15.26): el mes cabe.

## Rama `gasto-topes` (P, M, C, S, E y la alerta; RF-17.1 a 17.13, 17.20 a 17.23, 17.26 a 17.28)
- **Margen (`web/services/presupuesto.py`):** `ciclo(hoy)` (inicio del mes y fecha de renovación; un solo sitio para
  el mes, RF-17.4); `plan_de(s, usuaria)`; `margen(s, usuaria, tipo, sola)` devuelve el USD que queda y, si no queda,
  el motivo (`dia`, `mes`, `cupo`) y la fecha de vuelta. `encolar` y `encolar_oferta_propia` lo usan; `SinPresupuesto`
  lleva motivo y fecha. `restante_hoy` se retira.
- **Worker (`web/queue/worker.py`):** `_restante_del_dia` se sustituye por `presupuesto.margen` (un solo cálculo,
  RF-10.9b). Una candidatura que empieza sin margen no llama al modelo: pasa a `en_espera`, «mañana» si falta el día
  y «guardada» si falta el mes o el cupo. `_Candidatura.guardar` cuenta la
  candidatura (`consumo` +1 y `contada_en`) en la misma transacción, solo si `contada_en` es nula y queda `lista` o
  `pendiente_de_ti`.
- **Puntuar sola (`web/services/recomendaciones.py`):** `recomendar(..., motivo_pedido)` encola con `sola = True` si el
  motivo es `abrir`; guardar «Qué buscas» y `puntuar_ahora`, con `sola = False`. El flujo `recomendar` no cambia: su
  tope de coste ya corta las tandas.
- **Candidatura sin margen (`web/services/candidaturas.py`, D-277):** `crear(..., esperar)` sin margen no encola:
  con `esperar` («Preparar mañana» o «Guardar para enero») la crea en `en_espera` con su motivo y devuelve la fecha;
  sin él, responde 409 con motivo y fecha, para que la pantalla ofrezca el botón (nunca se guarda sin que ella pulse).
  `preparar_en_espera(engine)`, desde `comprobar_aplazadas`, encola las «mañana» por `espera_desde` mientras haya
  margen; si `espera_desde` es de un mes anterior, la pasa a «guardada» (RF-17.20). Antes de encolar mira que la
  oferta siga abierta (RF-011); si no, la cierra con el texto de RF-17.21b. Rutas nuevas, con `exigir_csrf`:
  `POST /api/candidaturas/{id}/preparar` (una guardada; con margen, encola; sin él, 409 con fecha),
  `POST /api/candidaturas/guardadas/preparar` («Preparar las N», hasta donde llegue el margen) y
  `DELETE /api/candidaturas/{id}` («Quitar», solo si está en espera; no gasta).
- **Configuración:** `presupuesto_diario_usd` sale de `config.py` y de `.env.example` (lo sustituye `planes`).
  `intervalo_recomendar_min` y los topes por tipo (RT-14) se quedan.
- **Alerta (`web/alertas.py`):** tipo `tope_usuarias`, una al día, con el recuento de usuarias en su tope del día y
  del mes, por una función de agregados.

## Rama `gasto-pantallas` (U, A, L; RF-17.14 a 17.19, 17.22, 17.24, 17.25, 17.27)
- **Ruta de la usuaria (`web/routers/uso.py`, `web/services/uso.py`):** `GET /api/uso` →
  `{candidaturas: {usadas, total, mes, renuevan}, aviso: null | "quedan_pocas" | "agotadas" | "dia" | "mes", vuelve,
  puntuar_sola_agotado, guardadas: null | {mes, total, abiertas}, paquete: null}`. Sin importes (RF-17.19).
  `guardadas` sale cuando hay guardadas de un mes anterior (la pregunta del día 1, RF-17.21). `paquete` es el hueco
  de «Añadir 5 candidaturas» (D-277): hoy siempre nulo; con el cobro llevará precio y enlace, sin tocar la pantalla.
- **Pantallas:** `static/candidaturas.js` (contador y avisos arriba); `static/ofertas.js` («Preparar candidatura»
  pasa a «Preparar mañana» o «Guardar para enero», con sus textos; línea de RF-17.13; L2: el aviso sale al cargar
  con `/api/uso`; L3: «Puntuar ahora» desactivado al abrir); `static/candidaturas.js` (además, la pregunta del día 1
  con «Preparar las N», y cada una en espera o guardada con su texto y «Quitar»); `static/candidatura.js` (el estado
  `en_espera`). El aviso de «agotadas» lleva el hueco de `paquete`, primero y sin pintar mientras sea nulo;
  `static/perfil.js` (aviso del perfil con fecha). Textos en `static/textos.js`; se retiran «presupuesto» y «límite de
  gasto». `tests/test_textos_usuaria.py` añade «presupuesto», «gasto» e importes en USD a `PROHIBIDAS`.
- **Admin (`static/costes.html` y `costes.js`, `web/services/costes.py`, `web/routers/costes.py`):** «Topes por
  usuaria» con los cuatro valores, su fábrica, «Volver al de fábrica» y el aviso de RF-17.25; `PUT
  /api/costes/planes/{clave}` y `POST /api/costes/planes/{clave}/fabrica`, con `exigir_admin_con_csrf`. «Uso por
  usuaria», de `uso_por_usuaria()`.
- **Documentación:** `specs/system.md` (tablas nuevas y presupuesto por plan), README (la línea del 1 USD al día),
  RF-8.5 y RF-10.9d marcados como sustituidos, y la landing, si habla de límites.

## Costes
| Qué | Cuánto |
|---|---|
| Infraestructura y proveedores | 0 € al mes: todo en la base y el servidor que ya hay |
| Por usuaria | Nada más: menos, porque se acota lo que Horma puntúa sola (peor caso del mes, 10 USD en vez de 30) |
| Tests | 0 USD: proveedor simulado |
| Coste medio de una candidatura (T11) | 0 USD: se lee de `llm_llamadas` |
| Pruebas de Mar en el servidor (unas pocas candidaturas reales con los topes bajados) | ≤ 1 USD |
| **Sobre del paso** | **1 USD**; el agente para si va a pasarlo |

## Orden y cruces
1. Carril A, tras el paso 7 (semanas 4 y 5, F17). Necesita en `main` la 015 (registro de tablas, `/costes` sin
   identificadores) y la 018, parte 1 (ya fusionada, #82).
2. `gasto-topes` primero; `gasto-pantallas`, con la primera fusionada.
3. Cruces: `web/queue/worker.py` (018, 015, 016, 011), `web/services/presupuesto.py` (018),
   `web/services/candidaturas.py` (013, 016), `static/ofertas.js`, `candidaturas.js` y `textos.js` (013, 015, 016,
   011), `web/alertas.py` y `/costes` (015). La segunda en fusionar trae `main`; la migración se numera al fusionar.
