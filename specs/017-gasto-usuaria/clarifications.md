---
type: clarifications
title: gasto por usuaria — Aclaraciones
description: Decisiones que sostienen la spec 017 (paso 8 del PRD, gasto por usuaria) — F1 (apartados 4 y 12: E1 a E5 y E13 a E15), F14 (apartado 5 y conclusión 5), F17 (apartado 5: mecanismo ya, valores después), D-221, D-231, D-262, RF-15.24 y RF-18.10 —, el inventario comprobado en el código, las decisiones de Mar (D-273, D-274 y D-277, con F19; D-286 a D-288, con F8; D-320, D-331 y D-337, con F24 y F24b) y los supuestos de Opus. Firmada el 7-dic; ajustada el 9-dic con F8; bloque V (segunda vuelta por frase) el 11-dic; bloque X (lotes y medida del ahorro, D-376 a D-378, D-389 y D-391), firmado el 20-dic.
tags: [clarify, gasto, topes, planes, avisos, lotes]
status: active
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
| F17, apartado 5 | Se construye ya el mecanismo con valores provisionales (1 USD al día, que D-273 sube a 2; 10 USD al mes, F1-E1); el precio y los topes finales entran después como configuración, sin código. No espera a F8 |
| F1, apartado 12 (E1 a E5, E13 a E15) | Propuestas de Fable que Mar firma con el resumen de esta spec (F17, apartado 5). Se aplican tal cual salvo lo que dicen sus decisiones, la pregunta abierta y los supuestos de abajo |
| F1-E1 | El tope mensual es el límite real; el diario, solo red contra el abuso. Provisional: 10 USD al mes |
| F1-E2 | Se enseñan candidaturas del mes, nunca dinero. Perfil, puntuar, estilo y leer una URL no descuentan ni se anuncian como límite |
| F1-E3 | Contador a la vista, aviso al 80 % y fecha al llegar; lo que pide con el cupo agotado se guarda y se hace solo al volver (la candidatura, según D-277: sola al día siguiente si falta el día; si falta el mes, guardada y con pregunta el día 1) |
| F1-E4 | Solo cuenta lo que termina bien; los reintentos internos nunca cuentan |
| F1-E5 | Medir dos semanas de uso real antes de fijar el cupo definitivo: gasto del primer día, días en el tope diario, perfiles rehechos y ofertas puntuadas al día |
| F1-E13 | Lo que Horma hace sola (puntuar el catálogo) no puede gastar la parte del día que queda para lo que pide ella |
| F1-E14 | Lo no usado no pasa al mes siguiente |
| F1-E15 | Plan gratuito y paquetes extra: a F8 (decididos el 8-dic: D-287 y D-288) |
| F8 (`docs/investigacion/f8-precio.md`, fuera del repo) | Precio, plan gratuito y paquete, decididos por Mar (D-286 a D-288, abajo). Los topes de cada plan los trae resueltos Fable (apartado 2) y los textos de pantalla, los apartados 4 y 8. El cobro, la ley de consumo al pagar y el correo antes de acabar el pase, en sus apartados 7 y 8: fuera de esta spec |
| F1, 12.4 | Un presupuesto, una comprobación (RF-10.9b); la alerta de más de 5 USD al día no cambia |
| F14, conclusión 5 | El riesgo está en puntuar: una pasada completa al día serían ~6,3 USD al mes por usuaria. Mes tipo: ~5,5 USD |
| D-221 | Todo vale con usuarias reales y cobrando |
| D-231 | La ingesta tiene su propio tope (30 USD al mes) y no cuenta para ninguna usuaria |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto; un sobre de gasto por paso |
| Spec 015 | Registro de tablas con dueña y RLS (RT-22); `/costes` y las alertas leen solo agregados sin identificadores (RF-15.24); tareas terminadas, 90 días (RF-15.26) |
| Spec 018 | Gasto de cada llamada guardado al terminarla (RF-18.9); el tope del día se mira al empezar cada tarea (RF-18.10); una sola tarea por usuaria a la vez y periódicas que no se repiten |
| Pasada del 22-nov, L2 y L3 | L2: el aviso de presupuesto solo sale si hay ofertas sin puntuar. L3: «Puntuar ahora» se desactiva al pulsarlo, no al abrir la oferta |

## Inventario comprobado en el código
Sobre `main` del 7-dic (`07f245d`). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| El presupuesto del día se comprueba al encolar | `web/services/presupuesto.py` (`encolar`, `restante_hoy`, `MIN_USD` = 0,01, texto de RF-10.9c) | Ahí va el único cálculo del margen |
| Un segundo cálculo del día, al empezar cada tarea | `web/queue/worker.py:485` (`_restante_del_dia`, RF-18.10) | Dos cálculos de lo mismo: se juntan en uno (RF-10.9b) |
| La cifra es un ajuste de `.env` | `config.py:60` (`presupuesto_diario_usd = 1.0`) | Pasa a la tabla de planes; el ajuste de `.env` se retira |
| Gasto del día por usuaria | Función `gasto_hoy_usuaria` (migración 0022): tareas del día de Madrid y análisis de sus ofertas propias | El del mes se hace con la misma forma |
| Ajustes con valor de fábrica que cambia la administradora | Tabla `ajustes_sistema` (migración 0035) y `PUT /api/ingesta/ajustes/{clave}` (D-169) | Mismo patrón para los planes, en Admin › Costes |
| Puntuar sin botón | `web/services/recomendaciones.py:46` (`recomendar`, motivo `abrir` con 60 min entre dos; guardar «Qué buscas» sin esperar); `flows/recomendar.py` (tandas de 30, 5 como mucho) | Se distingue lo que hace sola (al abrir) de lo que pide ella |
| Aplazadas | `web/queue/worker.py:624` (`comprobar_aplazadas`, cada 5 min, con `periodica` de la 018): ofertas propias y perfil | Las candidaturas en espera del día se preparan desde aquí (D-277); las guardadas para el mes siguiente, nunca solas |
| Estados de preparación | `candidaturas.preparacion`: `en_curso`, `lista`, `pendiente_de_ti`, `error` (migración 0006); `repositories/candidaturas.py:140` (`guardar_preparacion`) | Se añaden la marca de «ya contada» y el estado `en_espera`, con motivo «mañana» o «guardada» (D-277) |
| Alertas | `web/alertas.py`: gasto del día de `llm_llamadas` por encima de 5 USD y tasa de errores | Se añade la de usuarias en su tope, sin identificadores |
| `/costes` | `web/services/costes.py`: por día, agente y modelo, tareas en error y alertas; nada por usuaria | Dos bloques nuevos, solo agregados |
| Textos con dinero | `static/textos.js:65` («cuando haya presupuesto»), `:109` y `:112` («límite de gasto») | Cambian: sin dinero y con fecha |
| L2 y L3 | `static/ofertas.js:344-351` («Puntuar ahora») y `:589` (aviso solo tras intentar puntuar) | Se arreglan aquí |
| Palabras prohibidas | `tests/test_textos_usuaria.py` (`PROHIBIDAS`) | Se añaden «presupuesto», «gasto» e importes en USD |

## Decisiones de Mar del 7-dic (por la coordinadora, ~20:10)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-273 | Firma y valores de fábrica (P1). Firma: «Firmo (Recomendado)» | **A** («A: 2 USD al día (Recomendado)»): 30 candidaturas al mes, 10 USD al mes, **2 USD al día** y 0,10 USD al día para puntuar sola. Con ~0,18 USD por candidatura, 1 USD al día cortaba a partir de unas 5 en un día; el peor caso del mes sigue en 10 USD. Cambia NFR-06 y RES-06 del PRD y RF-17.3. *Valores sustituidos el 8-dic por D-286 y D-287 (F8)* | B · lo mismo con 1 USD al día (el del PRD hasta ahora); C · prudente: 20 candidaturas, 6 USD al mes, 1 USD al día y 0,05 para puntuar sola |
| D-274 | Puntuar sola, sustituye a RF-8.5 (P2) | **A** («A: al abrir, con tope (Recomendado)»): como hoy, al abrir Ofertas y una vez por hora como mucho, con un tope propio de 0,10 USD al día (~70 ofertas, las más parecidas primero); el resto, «Sin puntuar» con «Puntuar ahora», sin mensaje de bloqueo | B · una tanda al día a hora fija, nada al abrir; C · sin tope propio (~6,3 USD al mes por usuaria solo en puntuar, F14) |

## Decisión de Mar del 7-dic, con el informe F19 (por la coordinadora, ~20:33)
P3, qué pasa al pedir una candidatura sin margen. Primera respuesta de Mar: «pide a fable que investigue como lo hace
la competencia? quiero la opción más profesional y experta». Con el informe F19 (`docs/investigacion/f19-sin-margen.md`,
fuera del repo), a la opción C: «posibilidad de añadir por x cantidad 5 candidaturas mas, como pasa con claude code?».
Comprar necesita el cobro (precio de F8, proveedor de pago y consentimiento expreso de la ley de consumo), y eligió:
«C ahora + paquete de 5 con el cobro (Recomendado)».

| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-277 | Candidatura sin margen (P3; F19) | **C** con el paquete de 5 al cobrar: sin margen del día, «Preparar mañana»: queda en espera y Horma la prepara sola mañana. Sin candidaturas o sin margen del mes, «Guardar para enero»: queda guardada y el día 1 Horma pregunta antes de preparar nada. La 017 deja el hueco de «Añadir 5 candidaturas», oculto hasta que F8 fije el precio; al cobrar, sale el primero en el aviso. Textos de pantalla, de F19 (apartado 2). 0 USD ahora. *Con F8 (9-dic): «Guardar oferta» donde no hay fecha de vuelta y la pregunta, al volver a tener candidaturas; el paquete cuesta 3,99 € (D-288)* | A · en espera y sola también de un mes a otro, con un máximo de 5 (gasta el mes nuevo en decisiones viejas y sin que ella esté delante); B · botón apagado con la fecha y «Guardar oferta» al lado (callejón sin salida: ella tiene que volver) |

## Decisiones de Mar del 8-dic, con el informe F8 (por la coordinadora)
Informe: `docs/investigacion/f8-precio.md` (fuera del repo). Cambian los valores de D-273 y el hueco de D-277.

| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| D-286 | F8-D1, plan de pago (~16:22) | «A · Pase 30 días, 9,99 €, 20 cand. (Recomendado)»: **pase de 30 días que no se renueva solo, 9,99 € con IVA, con 20 candidaturas.** Topes del pase, internos y cambiables en Admin: 8 USD por pase (era 10), 2 USD al día y 0,10 al día para lo que Horma puntúa sola. Cobro con Stripe directo, pago único, solo España | B · suscripción mensual que se renueva, 9,99 €, 20; C · pase de 12,99 € con 30 → D-406 (pase, 12,99 €) |
| D-287 | F8-D2, plan gratuito y entrada (~16:36) | «A · Mirar gratis, probar con el paquete (Recomendado)»: **gratis, perfil, todas las ofertas ordenadas por parecido (código), compatibilidad del modelo en sus 10 más parecidas, una vez, y una candidatura de ejemplo, marcada como tal; ninguna candidatura propia gratis. Para probar con su CV, el paquete de 5, sin pase. Códigos de pase en Admin.** Topes del gratuito: 0,30 USD al mes y al día; no puntúa sola. Al abogado antes de cobrar: la compatibilidad completa pasa a ser de pago | 3 candidaturas una vez, 1 una vez o 3 al mes («no me satisface ninguna»); prueba inversa de 7 días; que pague otra entidad como única entrada; candidaturas ganadas por invitar |
| D-288 | F8-D3, paquete de 5 candidaturas (~16:45) | «A · 3,99 € (Recomendado)»: **3,99 € con IVA; no caduca, vale con pase y sin él, se gasta después del cupo del pase, sube 1,2 USD el tope del periodo y, sin pase, incluye «Puntuar ahora» en las ofertas que abra. Cada compra, con su botón y su precio; nunca automática** | B · 2,99 €; C · 4,99 € |

## Supuestos de Opus (sin pregunta; corrígelos al leer el resumen)
Consecuencias técnicas con una sola salida razonable (D-262). Todas valen con usuarias y cobrando (D-221).

### Del 7-dic (siguen; los que F8 cambió, ya ajustados)
- **Los planes viven en la base, en una tabla `planes`,** y se cambian en Admin › Costes con su valor de fábrica, como
  los ajustes de la ingesta (D-169). Descartado `.env`: con varios planes no encaja y en el servidor obliga a entrar
  por SSH y reiniciar.
- **El periodo se calcula en una sola función:** el del pase en vigor o, en el gratuito, el mes natural de Madrid.
- **Una candidatura cuenta una vez,** la primera vez que queda preparada (`lista` o `pendiente_de_ti`). No cuentan las
  que acaban en error, los reintentos ni «Volver a preparar», ninguna vez (E4 contaba a partir del segundo rehacer: lo
  acotan ya los topes en USD). Borrarla no devuelve la candidatura: el contador vive en su propia tabla, `consumo`.
- **El tope del periodo en USD es la red contra el abuso.** Con los valores de fábrica, quien solo usa sus candidaturas
  no lo alcanza; Admin avisa si el coste medio de una candidatura lo hace imposible (RF-17.25).
- **Qué es «sola»:** solo la puntuación del catálogo al abrir Ofertas con pase (y las 10 del gratuito, que acota su
  número). Lo demás lo pide ella: guardar «Qué buscas», «Puntuar ahora», sus ofertas propias y las de sus alertas
  (tras la prueba con las cinco personas, D-355), perfil, estilo, URL, entrevista, candidatura y envío. Todo gasta de su día y su periodo; solo lo «sola»
  con pase gasta además de su tope propio.
- **Guardar «Qué buscas» con pase no gasta del tope de puntuar sola:** quien cambia su búsqueda espera ver notas al
  momento. Lo acota el tope del día.
- **Aviso al 80 %, fijo en el código** (le quedan el 20 % o menos de las del pase). No es un valor de gasto.
- **Dónde se ve el contador:** arriba en Candidaturas y junto a «Preparar candidatura» cuando quedan pocas o ninguna.
  No en la cabecera (demasiado ruido) ni en Configuración (la 015 la deja para preferencias y consentimientos). Solo
  texto, sin barra: no hace falta un componente nuevo.
- **Nada de dinero del modelo ante la usuaria:** ni «presupuesto», ni «gasto», ni USD; la API de la usuaria no
  devuelve importes. Los euros, solo en los botones de compra, cuando Horma cobre.
- **Estilo, lectura de URL, «Puntuar ahora» y entrevista no se dejan para luego:** el botón se desactiva con la fecha.
  Las ofertas propias y el perfil quedan para luego, como hoy; la candidatura, según D-277.
- **La espera del día va por orden de llegada** y la prepara el mismo `comprobar_aplazadas` de las ofertas propias.
  Si llega su turno ya en otro periodo, pasa a guardada: el periodo nuevo no se gasta sin que ella lo diga (F19,
  conclusión 2).
- **Una en espera o guardada no cuenta** hasta quedar preparada, en el periodo en que se prepara; quitarla no gasta
  nada.
- **Sin margen, nada se guarda sin que ella pulse:** la petición responde con el motivo y la fecha, y la pantalla
  ofrece «Preparar mañana», «Guardar oferta» o «Guardar para enero». «Quitar» borra la candidatura en espera (nunca
  contó).
- **Avisos solo en pantalla.** Por correo, con los ajustes de Configuración de `mejoras-futuras.md`.
- **La administradora ve agregados, nunca filas por usuaria** (RF-15.24): medias, p90, máximos y recuentos, leídos por
  funciones de la base. Sirven para E5.
- **La alerta nueva es una al día** («Hoy 2 usuarias han llegado a su tope del día»), sin identificadores, por los
  canales de RF-4.7b. La de más de 5 USD al día no cambia (F1, 12.4).
- **Sin agente nuevo y sin eval:** todo es código; los tests usan el proveedor simulado. *(Salvo el bloque V, que
  añade `retocador` con su eval: abajo.)*

### Del 9-dic, con F8 (D-286 a D-288)
**Aceptados por Mar el 9-dic a las 10:25 (D-296),** por la coordinadora, a «un "sí" o un cambio a los siete
supuestos»: «si». Los siete que cambian lo que ve: el pase solo por código hasta cobrar, el pase de 30 días para las
cuentas que ya existen, dónde se canjea el código, lo que sigue en el gratuito, la candidatura de ejemplo, el correo de
tres días antes con el cobro y los textos que F8 no traía. Los demás son técnicos, sin efecto a la vista.

- **El plan no se guarda: sale de los pases.** Una usuaria está en el plan pase si tiene uno en vigor (tabla `pases`) y
  en el gratuito si no. Descartado `usuarias.plan`: serían dos fuentes para lo mismo y habría que cambiarla al acabar
  cada pase.
- **Un pase dura 30 días desde que se activa** (la fecha y la hora en que se canjea o, con el cobro, se paga). Si se
  activa con otro en vigor, empieza cuando acaba ese: no se pierde ningún día.
- **El periodo del gratuito es el mes natural** (D-287: 0,30 USD al mes).
- **Los 1,2 USD del paquete van con sus candidaturas:** el tope del periodo sube 0,24 USD por cada candidatura de
  paquete que le queda o que ha gastado en el periodo. Así, un paquete que pasa de un periodo a otro lleva su margen y
  nunca choca con el tope (F8, apartado 2: «sin esto, el paquete chocaría con el tope»).
- **El gratuito con saldo de paquete tiene 0,50 USD al día** (F8, apartado 2), como quinto valor de cada plan; en el
  pase es igual al tope del día.
- **Las 10 del gratuito, una vez por cuenta:** la primera vez que abre Ofertas o guarda «Qué buscas» con perfil. Una
  usuaria a la que se le acaba el pase no las vuelve a tener.
- **En el gratuito sigue lo que no es candidatura ni puntuar** (perfil, entrevista, estilo, lectura de URL y sus ofertas
  propias y de alertas, que se leen y se guardan; su compatibilidad, como la de cualquier oferta: con paquete o pase),
  acotado por sus topes en USD. F8 cobra redactar y la compatibilidad completa, nada más (apartado 1, conclusión 4).
- **Códigos:** aleatorios, de 12 caracteres sin letras que se confunden; de un solo uso de fábrica; varios usos y
  caducidad, solo si la administradora los pone (para una entidad). El canje, en una transacción y con límite de ritmo.
  Admin ve cuántos usos lleva cada código, nunca quién lo canjeó.
- **Dónde se canjea:** «Tengo un código», arriba en Candidaturas sin pase y en el aviso de «Preparar candidatura» del
  gratuito. No en Configuración (la 015 la deja para preferencias y consentimientos).
- **La candidatura de ejemplo se hace una vez, con el flujo real,** sobre una persona y una oferta inventadas (~0,2 USD,
  dentro del sobre), y se guarda como archivo estático. Se ve con la pantalla de candidatura en solo lectura: no es
  pantalla nueva. Con el flujo real y no a mano, para que enseñe lo que Horma hace de verdad (información veraz, ley de
  consumo, art. 60; F8, 5.1).
- **Las cuentas que ya existen al migrar** (hoy, Mar y las de prueba) reciben un pase de 30 días desde ese día, para que
  nada se corte al publicar. Después, el pase llega por código.
- **Los precios no viven en la 017:** sin cobro no se enseñan. Los guarda el cobro, con su valor en Admin (D-288: «baja
  a 2,99 € desde Admin»). `/api/uso` deja el hueco `compra`, hoy nulo, para los botones de compra.
- **El correo de tres días antes de acabar el pase va con el cobro:** necesita el correo del paso 7 e invita a comprar
  otro.
- **«Te quedan» cuenta pase y paquete juntos;** el aviso sale al quedar el 20 % o menos de las del pase (4 de 20).
- **Textos.** Los de F8 (apartados 4 y 8) donde los hay. Los que F8 no trae se escriben con su mismo tono: pase
  acabado, sin margen del pase, guardada sin fecha, pregunta al volver a tener candidaturas, canje del código,
  candidatura de ejemplo y paquete en el contador. Se cambian sin tocar nada más.
- **«Guardar para enero» queda solo donde hay fecha de vuelta** (el gratuito con saldo de paquete, sin margen del mes);
  en lo demás, «Guardar oferta» (F8, apartado 8).

### Del 10-dic, al construir `gasto-topes` (técnicos, D-262)
- **Las candidaturas ya preparadas al migrar** quedan como contadas, sin gastar cupo: rehacerlas no cuenta (RF-17.9).
- **Llegar al tope de lo que Horma hace sola** deja la tarea como hecha, sin error ni aviso (RF-17.13).
- **Si las 10 del gratuito fallan sin guardar ninguna nota,** se vuelven a intentar la próxima vez.
- **El periodo se calcula en la base** (`periodo_usuaria`), para que el margen, el canje y los agregados de Admin usen
  el mismo.
- **Una oferta sin texto completo guardada sin margen** se prepara con el texto que hay, con su aviso: sin margen no
  se puede leer la original. Aceptado por Mar el 10-dic, 15:52 (D-316).
- **Una candidatura ya preparada que se rehace y empieza sin margen** se queda como estaba, no en espera: «Quitar» la
  borraría.
- **`activar_pase` no se escribe todavía:** el único modo de activar un pase es el código, y `canjear_codigo` lo hace
  entero en la base. Llega con el cobro.
- **Los códigos** los genera Horma (10 letras y cifras sin 0, O, 1 ni I); se escriben sin mirar mayúsculas y hay 5
  intentos por minuto (`LIMITE_CODIGOS_POR_MINUTO`).
- **`espera_desde` es el inicio del periodo en que se pidió;** el orden de llegada lo da `actualizado_en`.

### Del 10-dic, al construir `gasto-pantallas` (técnicos, D-262)
- **`/api/uso` lleva además `margen` (`dia` o `periodo`) y `candidaturas.quedan`:** sin candidaturas y sin margen del
  día a la vez, el botón de la oferta dice «Guardar oferta» y «Puntuar ahora», el mensaje del día.
- **En Candidaturas hay dos columnas más, «En espera» y «Guardada»,** que solo salen si hay alguna.
- **«12 de 20» cuenta las usadas;** «Te quedan N» suma pase y paquete.
- **La candidatura de ejemplo se abre en `/candidaturas/ejemplo?ejemplo`.**
- **«Oferta guardada. La analizamos el 7 de enero.»** cuando falta margen del periodo, no del día.
- **Las citas (D-317; Mar, 10-dic, 16:15,** por la coordinadora, a «Bloque plegado (Recomendado) / Solo en el ejemplo /
  Quitar la promesa»): «la 1 pero en un apartado aparte para no saturar de información al usuario ni ensucie el cv o la
  carta». Hasta hoy la pantalla no enseñaba ninguna cita, aunque los textos la prometían.

## Sin comprobar
- El coste de una candidatura tras el paso 3 (tres lectores y PDF comprobado): se mide en T11 con `llm_llamadas`.
- Cuántas ofertas nuevas casan cada día con «Qué buscas» con el catálogo cargado (F14, «medir», punto 3): fija si 0,10
  USD al día para puntuar sola se queda corto.
- El coste de una alta gratuita (~0,13 USD) y cuántas pasan a pagar: estimaciones de F8, sin dato público.
- Los valores definitivos: con el coste medido, dos semanas de uso real (E5) y las cinco personas del paso 9.

## Del 10-dic, al medir (T11)

- **D-320 (Mar, 17:33):** «Atacar la 2.ª vuelta (Recomendado)». Los topes, como están; se mira por qué el juez rechaza
  la primera versión (candidaturas inventadas, ≤ 0,7 USD) y se propone el arreglo con su eval. El modelo de la carta no
  se toca. Más gasto, u otro modelo o prompt, se pregunta antes.

## Segunda vuelta de la carta (11-dic)
- **D-320:** los topes se quedan; se ataca la segunda vuelta.
- **D-331** (informe F24): se arreglan los 8 desajustes entre prompts y código (#150). *«La vuelta y sus
  comprobaciones no cambian» y el sobre en 4,5 USD: sustituidos por D-337.*
- **D-337** (informe F24b, `docs/investigacion/f24b-segunda-vuelta-raiz.md`, fuera del repo; 17:12): «A · Retoque por
  frase (Recomendado)». Tabla única de comprobaciones con su gravedad y su remedio; lo que falla se retoca frase a
  frase; rehacer entero, de reserva; ninguna comprobación de veracidad se quita ni se rebaja. Tres ajustes: la copia
  frente al CV solo cuenta si es una línea entera; E2 sin alcance en las fuentes no va al redactor; el juez relee solo
  lo tocado. Sobre de la 017: de 4,5 a ~8,4 USD (4,70 gastados; ~3,7 para medir el bloque). #150 se fusiona con él.
- **D-338** (11-dic, ~17:35): «Firmo y sumo T12 (Recomendado)». Bloque V firmado tal cual, con los supuestos de abajo;
  el sobre pasa a ~9,2 USD, con T12 (hasta 0,8 USD) dentro.
  Descartadas: B, citas por número de línea (mejora, con el coste medido, D-286), y C, solo gravedad (pasa trabajo a
  ella).

### Inventario del bloque V (rama `segunda-vuelta`, #150)
| Qué | En el código | Qué implica |
|---|---|---|
| Quién decide la vuelta | `flows/candidatura.py`, `_falla` y `juzgar`: cualquier error, problema del juez o pista del panel manda rehacer el documento | Pasa a decidirlo la tabla (RF-17.30) |
| Errores como texto suelto | `verificar_trazabilidad`, `rubrica_cv`, `rubrica_carta`, `validar_cv`, `medir_ats`, `muletillas_ia`, `rasgos_personales`: devuelven frases de aviso | Cada una devuelve su clave y su trozo; el texto del aviso no cambia |
| Panel | `tools/panel.py`: toda pregunta en «no» va al redactor, con «si no hay de dónde sacarlo, déjalo» | E2 sin cifra en las fuentes se queda en «Cómo lo leerán» (RF-17.34) |
| Preguntas del juez | `PreguntaPersona` (`id`, `respuesta`, `motivo`): sin frase | Se añade la frase que falla, opcional (RF-17.35) |
| Copia frente al CV | `rubrica_carta.comprobar_carta`, K5: 6 palabras frente a la oferta y a cada línea del CV | Frente al CV, solo la línea entera (RF-17.33) |
| Relectura | `juzgar` con `vuelta_hecha`: el juez relee los documentos enteros | Solo los trozos tocados (RF-17.36) |
| Diagnóstico | `scripts/diagnostico_segunda_vuelta.py` se para en el primer juicio | Se amplía hasta el final (RF-17.38) |

### Supuestos de Opus del bloque V (sin pregunta; corrígelos al leer el resumen)
Técnicos, con una sola salida razonable (D-262). Todos valen con usuarias y cobrando (D-221): bajan el coste de
cada candidatura sin tocar lo que se comprueba.
- **Un agente nuevo, `retocador`, para los dos documentos.** Descartado reutilizar los redactores: su salida es el
  documento entero con su traza y el coste está en la salida (10 USD por millón frente a 2 de la entrada); devolver
  solo los trozos es otra salida, es decir, otro agente. Modelo mayor, como los redactores (D-320: el modelo de la
  carta no se toca). Una sola llamada con los trozos de los dos documentos.
- **Su eval, `retoque`** (AGENTS.md: cada agente con su eval y su umbral): casos sacados de las 11 candidaturas
  pagadas de F24b (personas inventadas), con dos medidas: veracidad (0 trozos sin origen o inflados; umbral 1,00) y
  arreglados (el trozo pasa su regla; umbral 0,80). ~0,1 USD real, dentro del sobre.
- **Tres gravedades, cuatro remedios y tres alcances** (RF-17.29), en `tools/comprobaciones.py`. La gravedad decide qué
  no se empalma nunca (RF-17.32) y que la veracidad no puede quedar solo como aviso. La tabla de partida está en el
  plan.
- **Más de 6 trozos en un documento, a rehacer.** F24b no fija la cifra; en sus 6 casos los retoques son de 1 o 2
  frases. Constante del código, no de Admin: no es un valor de gasto.
- **El juez señala la frase de la pregunta en «no»**, opcional. Sin ella, cada pregunta tiene un trozo fijo en la tabla
  (E1 y E5, resumen; E2, los dos puestos más recientes; E6, primera frase del cuerpo; E7, segundo párrafo; E9,
  penúltimo párrafo; E8, primer párrafo; E10, las frases con el otro tratamiento) y E3 y E4 sin frase rehacen el documento.
- **«Cifra en las fuentes» de E2, por código:** un número, en cifra o escrito, en las líneas del CV maestro de ese
  puesto que no esté en las suyas del CV adaptado.
- **«Línea entera» del CV:** una línea del CV adaptado de 6 o más palabras que aparece completa en una frase de la
  carta, comparada sin tildes ni mayúsculas. Las más cortas («Inglés B2», «Manejo de TPV») nunca son copia.
- **El saludo lo pone el código** cuando no es el de RF-13.10: ya lo calcula `saludo_de_la_carta`; 0 USD.
- **Un criterio del lector con respaldo** se retoca en la línea del CV que cita la línea de las fuentes donde consta;
  si ninguna la cita, en el resumen.
- **La longitud de la carta (K1)** se retoca en un párrafo: el más largo si sobra y el más corto si falta. El número de
  párrafos (3-4) rehace la carta.
- **Si el retoque y rehacer la carta coinciden,** van en la misma vuelta: primero el retoque del CV y después la carta,
  que se apoya en él.
- **El lector IA relee el CV si se tocó** (modelo pequeño, ~0,002 USD [E]): sin eso, «Cómo lo leerán» hablaría de
  líneas que ya no están (RF-13.17).
- **Sin migración:** la vuelta hecha (`retoque` o `rehacer`) y los trozos van en el estado del flujo; el coste por
  agente ya queda en `llm_llamadas` (sale `retocador`).
- **El `Fallo` es el propio texto del aviso** (T13): lleva además su clave, documento y trozo, así que quien
  leía texto (avisos, recomprobación al editar, CV base y evals) no cambia.
- **Al construir (T16 y T17):** el reparto de trozos y el empalme van en `tools/retoque.py` (no en
  `comprobaciones.py`, que es solo la tabla). El saludo se cambia dentro de la vuelta, no al comprobar: al
  comprobar taparía el fallo «la carta no nombra la empresa». Los trozos se cuentan antes de juntar los que caen
  dentro de un mismo párrafo. Si el `retocador` no cambia nada, no hay relectura.
- **#150 entra con el bloque:** el carril A lo construye en la rama de #150 (`segunda-vuelta`), con `main` traído, y
  #150 pasa a ser el PR del bloque; se fusiona entero tras la medida (T18).

### Sin comprobar
- El coste del retoque (~0,16-0,19 USD por candidatura) sale de precios y tamaños, no de una medida [E] (F24b).
- Que el trozo retocado no desentone con el resto: se mira en el diagnóstico y en el eval `cv`.
- Cuánto rehace todavía la reserva: las trazas de F24b se paran antes de la vuelta.

## Lotes y medida del ahorro (bloque X; firmado el 20-dic, D-391)
Informes F29 y F30 (`docs/investigacion/f29-abaratar.md` y `f30-cuando-puntuar.md`, fuera del repo). Ya decidido por Mar el 17-dic: **D-376** (hasta 3 USD
para medir por tramos; confirmar, aparte), **D-377** (lotes para lo que nadie espera, borrando cada uno, con la frase en
la política) y **D-378** (primera tanda de 10, el resto de 30). **D-386** (20-dic): antes, la regla de la nota del `matcher`.

### Decisiones de Mar del 20-dic (por la coordinadora)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| X-P1 (D-391) | Cuándo puntúa Horma las ofertas nuevas, con el informe F30 (~14:50). D-377 (todo por lotes, ~1 h) chocaba con D-378 (primeras notas en ~16-23 s) | **E** («E · Antes de que entre (Recomendado)»): por lotes cuando llegan las ofertas del día, para quien ha entrado en los últimos 3 días; si lleva más sin venir, 10 en ~20 s y el resto en ~1 h. −1,5 USD por pase [E]; 1-2 días más de trabajo | A · 10 en vivo y el resto por lotes: −0,8 a −1,2 USD por pase. B · todo por lotes: −1,5, pero sin ninguna nota nueva en ~1 h. C · de madrugada, a todas: se paga por quien no entra (descartada en D-274). D · como hoy: no ahorra |
| X-P2 (D-389) | La frase de la política de D-377 («hasta 30 días») se queda corta: lo marcado por posible uso indebido, hasta 2 años (~14:20) | **Completarla** («Completarla (Recomendado)») | Dejarla como estaba |
| X-P3 (D-391) | Firma del bloque, con los supuestos de abajo (~14:50) | **Firmado** («Sí, la firmo (Recomendado)»). Condición: la frase nueva de la política por la opción E se le enseña antes de publicarla. Vista y aprobada el 20-dic por la tarde: «Sí, así (Recomendado)» (RF-17.47) | Cambios |
| X-P4 (D-391) | «Preparar mañana» y «Cómo escribes», que D-377 mandaba por lotes (20-dic, tarde) | **En vivo, sin lotes** («Al momento, como hoy (Recomendado)») | Por lotes, como en D-377 |

**Por qué «Cómo escribes» y «Preparar mañana» en vivo (X-P1).** «Cómo escribes» cuesta ~0,015 USD, una vez por usuaria: el
lote ahorra menos de un céntimo, y la primera carta podría salir sin su forma de escribir. «Preparar mañana» ahorraría ~0,08 USD
por candidatura en un caso raro (solo al agotar los 2 USD del día), pero son 3-5 llamadas encadenadas: varios lotes
seguidos, hasta un día por cada uno, y guardar a medias lo que hoy no se guarda (RF-10.19f). Recorta D-377; confirmado por Mar (X-P4).

### Comprobado (20-dic)
| Qué | Dónde | Qué implica |
|---|---|---|
| Lotes: mitad de precio; la mayoría en menos de 1 h, 24 h como mucho; petición y respuesta guardadas 29 días; se borran cuando han terminado (antes, cancelar) | Documentación oficial de Anthropic, «Batch processing» | RF-17.44 a 17.46 |
| API normal: borra entradas y salidas en 30 días; lo marcado por su política de uso, hasta 2 años | privacy.claude.com, «How long do you store my organization's data?» (fecha de la página: 1-jul-2026) | X-P2; resuelve el [FALTA] de la evaluación de impacto |
| La petición de un lote no pasa por el tapado de nombre y contacto | `llm/lotes.py` (`peticion`) | Para usuarias, sí o sí por la puerta (RF-17.41) |
| Nadie borra los lotes de la ingesta | `llm/anthropic_proveedor.py` (`LotesAnthropic`) | T22 los borra también |
| El tope de 0,10 USD al día se comprueba antes de cada llamada y la segunda tanda es de 30 | `llm/metricas.py` (`comprobar_tope`), `flows/recomendar.py` | Un día con 40 ofertas o más cuesta ~0,17 USD, no 0,10. Lo admite RF-17.8; F29 contaba 0,10 |
| Horma no guarda el pensamiento, las ofertas por llamada ni la hora de las primeras notas | `llm_llamadas`, `tareas` | RF-17.48 |
| Los dos modelos piensan por defecto (mayor, esfuerzo alto; pequeño, medio) y se cobra como salida; pedirlo en el prompt no lo quita | Documentación oficial, «Effort» | Tramos 1 a 3 |

### Supuestos de Opus del bloque X (técnicos, D-262)
- **Una tabla mínima para borrar lotes (T22, 0080).** El catálogo no tiene tarea donde anotar qué lote falta por borrar
  y `devolver` pierde el `lote_id`: `lotes_por_borrar (lote_id, cancelar, creado_en)`, solo del sistema y sin datos de nadie.
  Cambia el «descartado» del plan (una tabla de lotes con datos sigue descartada); sirve también para T23, que no necesita
  `borrado_en`. Se anota tras recoger y guardar todo un lote y al devolverlo por 24 h (con `cancelar`); el borrado corre en
  cada vuelta de `lotes`, también con la ingesta por lotes apagada; a las 24 h sin borrar, alerta `ingesta_lote_sin_borrar`.
- **«Ha entrado» es `ultima_entrada`, apuntada también al abrir Ofertas.** Hoy solo se apunta al iniciar sesión, y la sesión
  dura 7 días: quien entra a diario parecería ausente. Sin columna ni dato nuevo.
- **«Han llegado las ofertas del día» es el catálogo en calma:** ninguna pasada en cola o en marcha ni análisis por volver.
  Cada fuente tiene su hora, así que una hora fija llegaría pronto o tarde. Si las fuentes acaban en momentos separados, sale
  un lote por cada vez (~0,004 USD más cada uno [E]), siempre dentro del tope. Si una pasada se atasca, queda lo de abrir.
- **Quien recibe el correo de ofertas nuevas cuenta como si hubiera entrado,** solo para el correo que le toca: sin eso, la
  del correo semanal lo recibiría sin notas. RF-15.31 ya pagaba esa puntuación; ahora cuesta la mitad. La política del
  correo (RF-15.35) tendrá que decirlo.
- **El valor de 3 días** se cambia en Admin; por encima de 7, hay que revisar la frase de la política («en los últimos días»).
- **El tope de 0,10 USD al día no se toca.** Con lotes caben unas 45-55 ofertas, y deja de pasarse. F29 proponía bajarlo si el
  `matcher` abarataba: se mira con las cifras de T26.
- **Sin notas en directo al volver el lote:** se ven al entrar otra vez en Ofertas. Avisar o refrescar sola la pantalla
  sería otra pieza para ahorrar un clic.
- **El tramo del `matcher` pequeño va antes que el de pensar menos** (F29 los daba al revés): cuesta 0,1-0,2 USD y, si vale,
  ahorra 0,8 de medir el otro. Los límites de gasto de D-376 no cambian.
- **El juez, primero con los errores sembrados:** 9 casos, tres pasadas, ~0,05 USD en el pequeño [E]. Solo si los caza
  todos se pagan las 6 candidaturas. Son pocos casos para la última barrera: por eso no cambia sin el eval `cv` entero.
- **Sin pensar, el pequeño puede contestar sin usar la herramienta `salida`:** se mira cuántas llamadas se repiten, que se
  pagan; cuentan en el «≥ 15 % más barato».
- **Se construye apagado** (RF-17.47): código y política pueden publicarse en cualquier orden.

### Sin comprobar
- Cuánto tarda de verdad un lote de 20-40 ofertas, a qué hora acaba la ingesta y si llega antes que ella: T27.
- Cuántas ofertas nuevas casan cada día con una usuaria (F14) y cuántos días entra: de eso dependen los −1,5 USD por pase.

## Traza por candidatura (bloque Y; D-298, D-426 y D-427)
Ya decidido: la traza se construye (D-298), antes del 6-ene (D-422), en el carril B (D-424).

### Decisiones de Mar del 28-dic (por la coordinadora, 16:47-16:55)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| Y-P1 (D-426) | Con qué herramienta | **Propia** («Propia, en Horma (Recomendado)»): una tabla y un apartado en Admin › Costes; 0 € | Langfuse en el servidor: su guía pide 4 núcleos, 16 GB y 100 GB, con siete servicios, y el servidor tiene 8 GB (D-365). Langfuse o LangSmith en su nube: textos del CV a otra empresa |
| Y-P2 (D-426) | Dónde se guarda (en la misma respuesta) | **En el servidor,** 30 días; en las copias, hasta 14 más | Un subencargado: contrato, tabla de proveedores, política nueva y evaluación de impacto (015) |
| Y-P3 (D-427) | De quién se guarda el texto | **Solo de la cuenta de Mar** («Solo de tu cuenta (Recomendado)»). De los demás, nada nuevo; la política no cambia. Ampliable más adelante, con su permiso | De todos los usuarios: Mar podría leer sus CV, y pide política nueva y evaluación de impacto. De nadie: no cumple «con qué entrada y salida» |
| Y-P4 (D-428) | Firma del bloque, con los supuestos de abajo y la excepción a RF-15.24 | **Firmado** («Sí, la firmo (Recomendado)»). «Tu cuenta» es la que figura como administradora; las de otro administrador, si lo hay, se guardan y solo las ve él | Cambios |

### Comprobado en el código (28-dic, `aa23bc2f`)
| Qué | Dónde | Qué implica |
|---|---|---|
| Por llamada ya se guardan agente, modelo, tokens, coste, duración, resultado y hora, sin texto | `llm_llamadas`; `llm/metricas.py` (RT-06) | La traza enlaza a esa fila y no copia nada de ella |
| La llamada apunta a su tarea, y la tarea, a la candidatura; las tareas se borran a los 90 días | `tareas.entidad_id`; `borrar_vencidos` | Basta con anotar la candidatura junto al texto |
| Tres tipos de tarea llaman a agentes para una candidatura: `candidatura`, `releer` y `envio` (este, con el id del envío) | `web/queue/worker.py`; `envios.candidatura_id` | Se trazan los tres |
| La app añade filas a `llm_llamadas` y no las lee; Costes, solo agregados | Migración 0054 (RF-15.24) | Hace falta una función de lectura y una excepción en RF-15.24 |
| La puerta ya tapa nombre completo y contacto antes de llamar, y los repone después | `llm/gateway.py` (RF-15.4) | Se guarda el texto tapado: el que sale hacia el modelo y el que vuelve |
| De cada candidatura solo queda el resultado final: ni borradores, ni lo que leyó cada agente | `repositories/candidaturas.py` (`guardar_preparacion`) | Es lo único nuevo que se guarda |
| `--traza` guarda pasos en una carpeta, solo en la consola y para administradores con sus datos | `cli.py` (RT-05, RF-15.27) | Sigue igual; el bloque aplica la misma regla en la web |
| T21 (RF-17.48) añade tokens de pensamiento y ofertas por llamada | Este `tasks.md` | No se pisa: la traza enseña los de pensamiento. T21 va antes |

### Supuestos de Opus del bloque Y (técnicos, D-262)
- **Vive en la 017,** no en una spec nueva: amplía `llm_llamadas` y Admin › Costes, y comparte carril, puerta y `worker` con T21.
- **Sin pantalla nueva:** un apartado en Costes, que ya es solo de administradores.
- **Una fila por llamada, no por paso de código:** los pasos sin modelo (comprobar, componer) no salen.
- **Si la puerta repite una llamada** porque la respuesta no valía, sale una sola fila, con la última respuesta.
- **No se guardan ni el prompt** (está en el repo, con su historial) **ni el pensamiento del modelo** (solo cuántos tokens).
- **30 días,** como el registro de accesos (RF-15.26). Las copias de seguridad lo pierden 14 días después.
- **Al borrar un CV se borran todas sus trazas:** llevan el CV entero dentro (RF-15.13).
- **Sin interruptor:** solo guarda texto de quien está en `HORMA_ADMINS`.
- **Lo anterior no se rellena:** las candidaturas ya hechas no tienen traza.

### Sin comprobar
- Cuánto ocupa una traza: ~0,5 MB [E], de 3 a 5 llamadas con el CV y la oferta enteros. Se mira en T31.
