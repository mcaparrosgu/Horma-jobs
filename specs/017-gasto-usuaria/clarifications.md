---
type: clarifications
title: gasto por usuaria — Aclaraciones
description: Decisiones que sostienen la spec 017 (paso 8 del PRD, gasto por usuaria) — F1 (apartados 4 y 12: E1 a E5 y E13 a E15), F14 (apartado 5 y conclusión 5), F17 (apartado 5: mecanismo ya, valores después), D-221, D-231, D-262, RF-15.24 y RF-18.10 —, el inventario comprobado en el código, las tres preguntas para Mar y los supuestos de Opus. Escrita el 7-dic; pendiente de la firma de Mar.
tags: [clarify, gasto, topes, planes, avisos]
status: draft
sources: [../prd.md, ../constitution.md, ../system.md, ../008-portada-ofertas/spec.md, ../010-simplificacion/spec.md, ../015-privacidad-cuenta/spec.md, ../018-despliegue/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md`, en los informes F1, F14 y F17 (`docs/investigacion/`, documentos de trabajo fuera
del repo) y en specs firmadas. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| PRD, paso 8 (US-006, RF-015) | La usuaria ve cuánto puede usar este mes y recibe un aviso antes del límite. Contador por usuaria, topes por plan, avisos y unidades. Sustituye a RF-8.5 y RF-10.9d |
| F17, apartado 5 | Se construye ya el mecanismo con valores provisionales (1 USD al día; 10 USD al mes, F1-E1); el precio y los topes finales entran después como configuración, sin código. No espera a F8 |
| F1, apartado 12 (E1 a E5, E13 a E15) | Propuestas de Fable que Mar firma con el resumen de esta spec (F17, apartado 5). Se aplican tal cual salvo lo que dicen las preguntas y los supuestos de abajo |
| F1-E1 | El tope mensual es el límite real; el diario, solo red contra el abuso. Provisional: 10 USD al mes |
| F1-E2 | Se enseñan candidaturas del mes, nunca dinero. Perfil, puntuar, estilo y leer una URL no descuentan ni se anuncian como límite |
| F1-E3 | Contador a la vista, aviso al 80 % y fecha al llegar; lo que pide con el cupo agotado se guarda y se hace solo al volver |
| F1-E4 | Solo cuenta lo que termina bien; los reintentos internos nunca cuentan |
| F1-E5 | Medir dos semanas de uso real antes de fijar el cupo definitivo: gasto del primer día, días en el tope diario, perfiles rehechos y ofertas puntuadas al día |
| F1-E13 | Lo que Horma hace sola (puntuar el catálogo) no puede gastar la parte del día que queda para lo que pide ella |
| F1-E14 | Lo no usado no pasa al mes siguiente |
| F1-E15 | Plan gratuito y paquetes extra: a F8 |
| F1, 12.4 | Un presupuesto, una comprobación (RF-10.9b); la alerta de más de 5 USD al día no cambia |
| F14, conclusión 5 | El riesgo está en puntuar: una pasada completa al día serían ~6,3 USD al mes por usuaria. Mes tipo: ~5,5 USD |
| D-221 | Todo vale con usuarias reales y cobrando |
| D-231 | La ingesta tiene su propio tope (30 USD al mes) y no cuenta para ninguna usuaria |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto; un sobre de gasto por paso |
| Spec 015 | Registro de tablas con dueña y RLS (RT-22); `/costes` y las alertas leen solo agregados sin identificadores (RF-15.24); tareas terminadas, 90 días (RF-15.26) |
| Spec 018 | Gasto de cada llamada guardado al terminarla (RF-18.9); el tope del día se mira al empezar cada tarea (RF-18.10); una sola tarea por usuaria a la vez y periódicas que no se repiten |
| Pasada del 22-nov, L2 y L3 | L2: el aviso de presupuesto solo sale si hay ofertas sin puntuar. L3: «Puntuar ahora» se desactiva al pulsarlo, no al abrir la oferta |

## Inventario comprobado en el código
Sobre `main` del 7-dic (`cf3eafe`). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| El presupuesto del día se comprueba al encolar | `web/services/presupuesto.py` (`encolar`, `restante_hoy`, `MIN_USD` = 0,01, texto de RF-10.9c) | Ahí va el único cálculo del margen |
| Un segundo cálculo del día, al empezar cada tarea | `web/queue/worker.py:485` (`_restante_del_dia`, RF-18.10) | Dos cálculos de lo mismo: se juntan en uno (RF-10.9b) |
| La cifra es un ajuste de `.env` | `config.py:60` (`presupuesto_diario_usd = 1.0`) | Pasa a la tabla de planes; el ajuste de `.env` se retira |
| Gasto del día por usuaria | Función `gasto_hoy_usuaria` (migración 0022): tareas del día de Madrid y análisis de sus ofertas propias | El del mes se hace con la misma forma |
| Ajustes con valor de fábrica que cambia la administradora | Tabla `ajustes_sistema` (migración 0035) y `PUT /api/ingesta/ajustes/{clave}` (D-169) | Mismo patrón para los planes, en Admin › Costes |
| Puntuar sin botón | `web/services/recomendaciones.py:46` (`recomendar`, motivo `abrir` con 60 min entre dos; guardar «Qué buscas» sin esperar); `flows/recomendar.py` (tandas de 30, 5 como mucho) | Se distingue lo que hace sola (al abrir) de lo que pide ella |
| Aplazadas | `web/queue/worker.py:624` (`comprobar_aplazadas`, cada 5 min, con `periodica` de la 018): ofertas propias y perfil | Las candidaturas en espera se preparan desde aquí |
| Estados de preparación | `candidaturas.preparacion`: `en_curso`, `lista`, `pendiente_de_ti`, `error` (migración 0006); `repositories/candidaturas.py:140` (`guardar_preparacion`) | Se añade `en_espera` y la marca de «ya contada» |
| Alertas | `web/alertas.py`: gasto del día de `llm_llamadas` por encima de 5 USD y tasa de errores | Se añade la de usuarias en su tope, sin identificadores |
| `/costes` | `web/services/costes.py`: por día, agente y modelo, tareas en error y alertas; nada por usuaria | Dos bloques nuevos, solo agregados |
| Textos con dinero | `static/textos.js:65` («cuando haya presupuesto»), `:109` y `:112` («límite de gasto») | Cambian: sin dinero y con fecha |
| L2 y L3 | `static/ofertas.js:344-351` («Puntuar ahora») y `:589` (aviso solo tras intentar puntuar) | Se arreglan aquí |
| Palabras prohibidas | `tests/test_textos_usuaria.py` (`PROHIBIDAS`) | Se añaden «presupuesto», «gasto» e importes en USD |

## Preguntas para Mar (pendientes de la firma)
La spec está escrita con la opción recomendada, salvo donde se dice. Si Mar elige otra, se cambia antes de construir.

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| P1 | Valores de fábrica (cambiables en Admin sin código) | **A** · 30 candidaturas al mes, 10 USD al mes, **2 USD al día**, 0,10 USD al día para puntuar sola · **B** · lo mismo con **1 USD al día** (el del PRD hoy) · **C** · prudente: 20 candidaturas, 6 USD al mes, 1 USD al día, 0,05 para puntuar sola | **A.** Con ~0,18 USD por candidatura, 1 USD al día corta a partir de unas 5 en un día y contradice E1 (la usuaria normal no ve el aviso diario). El peor caso del mes no cambia: 10 USD. **La spec está escrita con B** para no contradecir NFR-06 y RES-06 del PRD; con A cambian esos dos y RF-17.3 |
| P2 | Puntuar sola (sustituye a RF-8.5) | **A** · como hoy (al abrir Ofertas, cada hora como mucho), con un tope propio de 0,10 USD al día (~70 ofertas, las más parecidas primero); el resto, «Sin puntuar» con «Puntuar ahora», sin mensaje de bloqueo · **B** · una tanda al día a hora fija, nada al abrir · **C** · sin tope propio, como hoy | **A.** Cumple E13 con una sola cifra y evita los ~6,3 USD al mes de C (F14). B es más previsible, pero lo nuevo tarda hasta un día en tener compatibilidad |
| P3 | Qué pasa al pedir una candidatura sin margen | **A** · se guarda «En espera» y Horma la prepara sola en cuanto hay margen (mañana o el 1 del mes), con la fecha en el aviso; cuenta en el mes en que se prepara · **B** · el botón se desactiva con la fecha de vuelta; lo hecho se conserva | **A.** Es E3 y lo que ya hacen las ofertas propias y el perfil (RF-10.9e, RF-10.18g). Pega: las que deja en espera a fin de mes gastan candidaturas del mes siguiente; el aviso lo dice |

Las tres siguen valiendo al cobrar: los valores son configuración y F8 añadirá «comprar más» o «subir de plan» al aviso.

## Supuestos de Opus (sin pregunta; corrígelos al firmar)
Consecuencias técnicas con una sola salida razonable (D-262). Todas valen con usuarias y cobrando (D-221).
- **Los planes viven en la base, en una tabla `planes`,** y se cambian en Admin › Costes con su valor de fábrica, como
  los ajustes de la ingesta (D-169). Descartado `.env`: con varios planes no encaja y en el servidor obliga a entrar
  por SSH y reiniciar.
- **Un solo plan, `base`, para todas.** Cada usuaria lleva su plan en `usuarias.plan`; asignar otro llega con el
  cobro (F8). La cuenta de la administradora usa `base`; para probar, Mar baja o sube los valores en Admin (antes del
  paso 9 solo entran ella y las cuentas de prueba).
- **El mes es el natural, en hora de Madrid,** calculado en una sola función. Si F8 elige un día de renovación por
  usuaria, solo cambia esa función.
- **Una candidatura cuenta una vez,** la primera vez que queda preparada (`lista` o `pendiente_de_ti`). No cuentan las
  que acaban en error, los reintentos ni «Volver a preparar», ninguna vez (E4 contaba a partir del segundo rehacer: lo
  acotan ya los topes en USD). Borrarla no devuelve la candidatura: el contador vive en su propia tabla, `consumo`.
- **El tope del mes en USD es la red contra el abuso.** Con los valores de fábrica, quien solo usa sus candidaturas no
  lo alcanza; Admin avisa si el coste medio de una candidatura lo hace imposible (RF-17.21).
- **Qué es «sola»:** solo la puntuación del catálogo al abrir Ofertas. Lo demás lo pide ella: guardar «Qué buscas»,
  «Puntuar ahora», sus ofertas propias y las de sus alertas (paso 7), perfil, estilo, URL, entrevista, candidatura y
  envío. Todo gasta de su día y su mes; solo lo «sola» gasta además de su tope propio.
- **Guardar «Qué buscas» no gasta del tope de puntuar sola:** quien cambia su búsqueda espera ver notas al momento. Lo
  acota el tope del día.
- **Aviso al 80 %, fijo en el código** (le quedan el 20 % o menos). No es un valor de gasto.
- **Dónde se ve el contador:** arriba en Candidaturas y junto a «Preparar candidatura» cuando quedan pocas o ninguna.
  No en la cabecera (demasiado ruido) ni en Configuración (la 015 la deja para preferencias y consentimientos). Solo
  texto, sin barra: no hace falta un componente nuevo.
- **Nada de dinero ante la usuaria:** ni «presupuesto», ni «gasto», ni USD; la API de la usuaria no devuelve importes.
- **Estilo, lectura de URL, «Puntuar ahora» y entrevista no se dejan en espera:** el botón se desactiva con la fecha.
  En espera solo quedan la candidatura, las ofertas propias y el perfil (los dos últimos, como hoy).
- **Avisos solo en pantalla.** Por correo, con los ajustes de Configuración de `mejoras-futuras.md`.
- **La administradora ve agregados, nunca filas por usuaria** (RF-15.24): medias, p90, máximos y recuentos, leídos por
  funciones de la base. Sirven para E5.
- **La alerta nueva es una al día** («Hoy 2 usuarias han llegado a su tope del día»), sin identificadores, por los
  canales de RF-4.7b. La de más de 5 USD al día no cambia (F1, 12.4).
- **Sin agente nuevo y sin eval:** todo es código; los tests usan el proveedor simulado.

## Sin comprobar
- El coste de una candidatura tras el paso 3 (tres lectores y PDF comprobado): se mide en T11 con `llm_llamadas`.
- Cuántas ofertas nuevas casan cada día con «Qué buscas» con el catálogo cargado (F14, «medir», punto 3): fija si 0,10
  USD al día para puntuar sola se queda corto.
- Los valores definitivos: con F8 y con dos semanas de uso real (E5), tras el paso 9.
