---
type: spec
title: gasto por usuaria — Spec funcional
description: Requisitos en notación EARS de la spec 017 (paso 8 del PRD). Dos planes, gratuito y pase de 30 días, con sus topes (candidaturas del periodo, USD del periodo, USD del día y lo que Horma puntúa sola) que la administradora cambia en Admin sin código; paquete de 5 candidaturas que no caduca; códigos de pase en Admin; candidatura de ejemplo; un solo cálculo del margen; contador de candidaturas del pase y avisos; candidatura sin margen en espera hasta mañana o guardada con pregunta al volver a tener candidaturas; puntuar sola con tope propio (sustituye a RF-8.5) y uso agregado para la administradora. Valores de F8 (D-286 a D-288). Firmada el 7-dic (D-273, D-274 y D-277) y ajustada el 9-dic con F8. Bloque V (D-337, 11-dic): la segunda vuelta de la candidatura retoca solo los trozos que fallan, con una tabla única de comprobaciones con su gravedad y su remedio, y rehace el documento entero solo de reserva. Bloque X (D-376 a D-378 y D-391, firmado el 20-dic): las ofertas nuevas se puntúan por la API de lotes cuando llegan, a mitad de precio, para quien ha entrado en los últimos 3 días, y se borra cada lote; medida del ahorro por tramos, con sobre de 3 USD aparte, y espera y coste reales de la primera tanda.
tags: [spec, gasto, topes, planes, pase, paquete, avisos, segunda-vuelta, lotes, medida]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../003-candidatura/spec.md, ../008-portada-ofertas/spec.md, ../010-simplificacion/spec.md, ../013-calidad-cv-carta/spec.md, ../015-privacidad-cuenta/spec.md, ../018-despliegue/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Especificación

**PRD:** paso 8 · US-006 · RF-015 · NFR-06, NFR-09, NFR-10. Sustituye a RF-8.5 (spec 008) y RF-10.9d; amplía
RF-10.9, 10.9b, 10.9c, 10.9e, 10.6d y 10.18g (spec 010) y RF-18.10 (spec 018). Decisiones: F1-E1 a E5 y E13 a E15,
F8 (D-286 a D-288), F14, F17 (apartado 5), F19, D-221, D-231, D-262, D-273, D-274 y D-277
([clarifications.md](./clarifications.md)). **Bloque V** (segunda vuelta por frase; D-320, D-331 y D-337, informe F24b; firmado el 11-dic, D-338):
US-004, US-006 · RF-008, RF-015 · NFR-01, NFR-03, NFR-06. Cambia la vuelta única de RF-3.1 (spec 003) y RF-13.11,
13.16 y 13.17 (spec 013). **Bloque X** (lotes y medida del ahorro; D-376 a D-378, D-389 y
D-391, informes F29 y F30; firmado el 20-dic): US-006 · RF-012, RF-015 · NFR-04, NFR-06, NFR-09. Cambia RF-17.11 a 17.13.
**Bloque Y** (traza por candidatura; D-298 y D-426 a D-428; firmado el 28-dic): paso 9 · US-004 · RF-008, RF-012 · NFR-04, NFR-08, NFR-10. Añade una
excepción a RF-15.24 (spec 015).

## Contexto
Hoy Horma gasta como mucho 1 USD al día por usuaria en todo lo que hace para ella (RF-10.9), sin tope del periodo: el
peor caso son 30 USD al mes. La usuaria no ve cuánto le queda; solo un aviso cuando ya no queda nada en el día. Esta
spec da a cada usuaria un plan (F8): el gratuito, para mirar (perfil, ofertas ordenadas por parecido, la
compatibilidad de sus 10 más parecidas y una candidatura de ejemplo), o un pase de 30 días con 20 candidaturas que no
se renueva solo; y un paquete de 5 candidaturas que no caduca. Ella ve candidaturas, nunca dinero, con aviso antes de
llegar. Lo que Horma hace sola (puntuar el catálogo) tiene su propio tope, para que nunca se coma lo que ella pide.
Los valores se cambian en Admin sin código y se revisan con el coste medido y dos semanas de uso real (F1-E5). Horma
aún no cobra: hasta que lo haga, un pase solo llega por un código de la administradora y los botones de compra no se
ven.

## Requisitos (EARS)

### P · Planes, pase, paquete y valores (F8; D-286 a D-288)
- **RF-17.1** Cada usuaria DEBERÁ estar en uno de dos planes: «gratuito» o «pase». Al darse de alta DEBERÁ estar en
  el gratuito. MIENTRAS tenga un pase en vigor DEBERÁ estar en el plan pase y, CUANDO acabe, DEBERÁ volver al
  gratuito y conservar todo lo hecho. Cada plan DEBERÁ tener cinco valores, cada uno con su valor de fábrica:
  candidaturas del periodo, tope del periodo (USD), tope del día (USD), tope del día con saldo de paquete (USD) y tope
  del día de lo que Horma hace sola (USD).
- **RF-17.1b** *(Pase; D-286.)* Un pase DEBERÁ durar 30 días desde que se activa y NO DEBERÁ renovarse solo. Un pase
  que se activa con otro en vigor DEBERÁ empezar cuando acabe ese. MIENTRAS Horma no cobre, un pase solo DEBERÁ poder
  activarse con un código (RF-17.24c).
- **RF-17.1c** *(Paquete; D-288.)* Un paquete DEBERÁ dar 5 candidaturas que no caducan y valen con pase y sin él. Las
  del paquete DEBERÁN gastarse después de las del pase. El tope del periodo DEBERÁ subir 1,2 USD por paquete: 0,24 USD
  por cada candidatura de paquete que le queda o que ha gastado en el periodo. Sin pase y con saldo de paquete, DEBERÁ
  poder usar «Puntuar ahora» en las ofertas que abra. Cada compra DEBERÁ hacerse con su botón y su precio a la vista y
  NUNCA DEBERÁ hacerse sola (ley de consumo, art. 60 bis). Comprar llega con el cobro (fuera de alcance).
- **RF-17.2** La administradora DEBERÁ poder cambiar cada valor de cada plan, los días del pase, las candidaturas y los
  USD de cada paquete y las ofertas que se puntúan en el gratuito en Admin › Costes, bloque «Topes por usuaria», y
  volver al de fábrica, sin código ni reinicio. El cambio DEBERÁ valer al momento, también para el periodo en curso.
- **RF-17.3** *(Sustituye a RF-10.9d y a los valores provisionales de D-273.)* Valores de fábrica (F8, apartado 2;
  D-286 a D-288):

  | Valor | Pase | Gratuito |
  |---|---|---|
  | Candidaturas del periodo | 20 | 0 |
  | Tope del periodo | 8 USD | 0,30 USD |
  | Tope del día | 2 USD | 0,30 USD |
  | Tope del día con saldo de paquete | 2 USD | 0,50 USD |
  | Lo que Horma hace sola, al día | 0,10 USD | 0 USD (sus 10 más parecidas, una vez; RF-17.11b) |

  Pase: 30 días. Paquete: 5 candidaturas y 1,2 USD. Los precios (12,99 € el pase y 3,99 € el paquete, con IVA) llegan
  con el cobro.
- **RF-17.4** El periodo DEBERÁ ser, con pase, el del pase y, en el gratuito, el mes natural en hora de Madrid. El día
  DEBERÁ ser el natural (RF-10.9). Las candidaturas del pase que no use NO DEBERÁN pasar al periodo siguiente
  (F1-E14); las del paquete, sí.

### M · Margen: un solo cálculo (RF-10.9b, RF-18.10)
- **RF-17.5** El gasto del día y del periodo de una usuaria DEBERÁ sumar todo lo que Horma hace para ella, como
  RF-10.9: perfil, puntuar, ofertas propias y las de sus alertas, candidaturas, estilo, lectura de URL, entrevista y
  envío. La ingesta del catálogo NO DEBERÁ contar (D-231).
- **RF-17.6** El margen DEBERÁ calcularse en un solo sitio y comprobarse al encolar y al empezar cada tarea. Es el
  menor de: lo que queda del día, lo que queda del periodo y, en lo que Horma hace sola, lo que queda de su tope del
  día. Cada tarea DEBERÁ tomar como tope ese margen, sin pasar del tope de su tipo (RT-14).
- **RF-17.7** En una candidatura, el margen DEBERÁ exigir además que le queden candidaturas del pase o del paquete,
  contando las que se están preparando.
- **RF-17.8** Con varios `worker`, ningún tope DEBERÁ pasarse en más de una llamada al modelo (RF-18.10).

### C · Contador de candidaturas (F1-E4)
- **RF-17.9** Una candidatura DEBERÁ contar una sola vez, la primera vez que queda preparada (lista o pendiente de
  ella): del pase mientras le queden y, después, del paquete. NO DEBERÁN contar las que acaban en error, los
  reintentos internos ni «Volver a preparar».
- **RF-17.10** Borrar una candidatura NO DEBERÁ devolver la que gastó.

### S · Lo que Horma hace sola (sustituye a RF-8.5; F1-E13, D-274, D-287)
- **RF-17.11** Con pase, Horma DEBERÁ seguir puntuando sin botón como en RF-8.5: CUANDO la usuaria abra Ofertas, SI
  hay ofertas sin compatibilidad que pasan «Qué buscas», no hay una puntuación en marcha y la última empezó hace más de
  1 h; y CUANDO guarde «Qué buscas», sin esperar. Las descartadas NO DEBERÁN puntuarse (RF-8.5d).
- **RF-17.11b** *(Gratuito; D-287.)* En el gratuito, Horma NO DEBERÁ puntuar sola, salvo una vez por cuenta: la
  primera vez que abra Ofertas o guarde «Qué buscas» con perfil, DEBERÁ puntuar sus 10 ofertas más parecidas al
  perfil (RF-8.4d) que pasan «Qué buscas». Las demás DEBERÁN verse «Sin puntuar» y, en su detalle, sin saldo de
  paquete, en lugar de «Puntuar ahora»: «Con un paquete o un pase puntuamos también esta oferta.», con los botones de
  RF-17.16b.
- **RF-17.12** Lo que se puntúa al abrir Ofertas con pase es lo que Horma hace sola: DEBERÁ gastar también de su tope
  propio del día, de más a menos parecida al perfil (RF-8.4d). Lo que se puntúa al guardar «Qué buscas» con pase,
  «Puntuar ahora» y sus ofertas propias lo pide ella: NO DEBERÁ gastar de ese tope. Las 10 del gratuito las acota su
  número: NO DEBERÁN gastar de ese tope (que en el gratuito es 0), sí del día y del periodo.
- **RF-17.13** CUANDO se acabe el tope de lo que hace sola, Horma NO DEBERÁ enseñar un mensaje de bloqueo. Las ofertas
  que falten DEBERÁN verse «Sin puntuar», con «Puntuar ahora» en su detalle, y Ofertas DEBERÁ decir bajo la lista:
  «Mañana puntuamos más ofertas. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora».».

### U · Lo que ve la usuaria (RF-015; F1-E2, E3; F8, apartados 4 y 8)
- **RF-17.14** La usuaria DEBERÁ ver su uso en candidaturas, nunca en dinero. Arriba en Candidaturas, con pase:
  «Candidaturas de tu pase: 12 de 20. Tu pase acaba el 7 de enero.»; con saldo de paquete, además: «Y 3 de tu
  paquete, que no caducan.». En el gratuito con saldo de paquete: «Te quedan 3 candidaturas de tu paquete. No
  caducan.». Debajo: «Solo cuentan las candidaturas que preparamos. Puntuar ofertas, tu perfil y tu entrevista no las
  gastan.».
- **RF-17.14b** *(Spec 021: «Ver un ejemplo», solo sin candidaturas, y «Tengo un código», en Cuenta: RF-21.43 y 21.21, al construirse sus bloques D y C.)* En el gratuito sin saldo de paquete, arriba en Candidaturas DEBERÁ decir: «Preparamos tu CV y tu carta
  para cada oferta, con la cita de cada línea. Mira un ejemplo.», con «Ver un ejemplo» y «Tengo un código». SI tuvo un
  pase que ha acabado, antes: «Tu pase acabó el 7 de enero. Todo lo que has hecho sigue aquí.».
- **RF-17.15** CUANDO entre pase y paquete le queden el 20 % o menos de las candidaturas del pase, el contador y el
  detalle de la oferta, junto a «Preparar candidatura», DEBERÁN decir: «Te quedan 4 candidaturas. Tu pase acaba el 7
  de enero.».
- **RF-17.16** CUANDO no le queden ni del pase ni del paquete, DEBERÁN decir: «Has usado las 20 candidaturas de tu
  pase. Todo lo que has hecho sigue aquí.», y «Preparar candidatura» DEBERÁ pasar a «Guardar oferta» (RF-17.21). El
  aviso DEBERÁ dejar el primer sitio para «Añadir 5 candidaturas · 3,99 €», que NO DEBERÁ verse MIENTRAS Horma no
  cobre; entonces DEBERÁ salir el primero, antes de «Guardar oferta» (D-277, D-288).
- **RF-17.16b** *(Gratuito; F8, apartado 8.)* Sin pase ni saldo de paquete, «Preparar candidatura» DEBERÁ decir:
  «Preparamos tu CV y tu carta para esta oferta, con la cita de cada línea. Mira un ejemplo.», con, por este orden,
  «5 candidaturas · 3,99 €» y «Pase de 30 días · 12,99 €» (que NO DEBERÁN verse MIENTRAS Horma no cobre), «Ver un
  ejemplo», «Guardar oferta» y el enlace «Tengo un código».
- **RF-17.16c** *(Candidatura de ejemplo; D-287.)* «Ver un ejemplo» DEBERÁ abrir una candidatura fija, la misma para
  todas, con una persona y una oferta inventadas: su CV y su carta con la cita de cada línea, en solo lectura y
  marcada arriba: «Esto es un ejemplo, con una persona y una oferta inventadas.». Verla NO DEBERÁ gastar nada ni
  contar como candidatura.
- **RF-17.16d** *(Las citas; D-317.)* La candidatura, la real y la de ejemplo, DEBERÁ tener un apartado propio, «De
  dónde sale cada línea», plegado y fuera del texto del CV y de la carta, con la cita de cada línea que siga en el
  texto.
- **RF-17.17** *(Amplía RF-10.9c.)* SI no queda margen del día, Horma DEBERÁ decir: «Hoy ya hemos trabajado todo lo
  posible para ti. Mañana seguimos.» y, junto a «Preparar candidatura», que pasa a «Preparar mañana»: «Hoy ya hemos
  trabajado todo lo posible para ti. Si la pides ahora, la preparamos mañana.» (RF-17.20). SI no queda margen del
  periodo, DEBERÁ decir, con pase: «Con tu pase ya hemos trabajado todo lo posible para ti. Tu pase acaba el 7 de
  enero. Todo lo que has hecho sigue aquí.», con el primer sitio para «Añadir 5 candidaturas · 3,99 €» como en
  RF-17.16, y la candidatura DEBERÁ tratarse como sin candidaturas: «Guardar oferta» (RF-17.21). En el gratuito:
  «Este mes ya hemos trabajado todo lo posible para ti. Seguimos el 1 de enero. Todo lo que has hecho sigue aquí.», y
  «Guardar para enero».
- **RF-17.18** *(Corrige L2 y L3; cambia RF-10.6d.)* Esos mensajes DEBERÁN verse en Ofertas, Candidaturas y Perfil en
  cuanto valgan, aunque no haya ofertas por puntuar. «Puntuar ahora» DEBERÁ estar desactivado, con su mensaje, desde
  que se abre la oferta.
- **RF-17.19** Ninguna pantalla de la usuaria DEBERÁ decir «presupuesto», «gasto», «USD» ni un importe en dólares, y
  su API NO DEBERÁ devolver importes del modelo. Los precios en euros solo DEBERÁN verse en los botones de compra.

### E · Sin margen (F1-E3, F19, D-277; amplía RF-10.9e y RF-10.18g)
- **RF-17.20** *(Sin margen del día.)* CUANDO pulse «Preparar mañana», la candidatura DEBERÁ quedar «En espera» con
  «En espera. La preparamos mañana.» y «Quitar de la espera». Horma DEBERÁ prepararla sola en cuanto vuelva a haber
  margen (al día siguiente, o antes si la administradora sube el tope), por orden de llegada. SI al llegar su turno
  ha empezado otro periodo (acabó el pase, empezó otro o, en el gratuito, empezó el mes), NO DEBERÁ prepararla sola:
  pasa a guardada (RF-17.21), para no gastar el periodo nuevo sin que ella lo diga.
- **RF-17.21** *(Sin candidaturas o sin margen del periodo.)* CUANDO pulse «Guardar oferta», la oferta DEBERÁ quedar
  guardada, con «Guardada. Cuando vuelvas a tener candidaturas, te preguntamos antes de prepararla: no usamos ninguna
  sin que tú lo digas.» y «Quitar»; con «Guardar para enero», con «Guardada para enero. El día 1 te preguntamos antes
  de prepararla: no usamos ninguna candidatura sin que tú lo digas.». Horma NUNCA DEBERÁ preparar sola una guardada.
  CUANDO vuelva a tener candidaturas y margen (un pase nuevo, un paquete o, en el gratuito con saldo de paquete, el mes
  nuevo), arriba en Candidaturas DEBERÁ decir: «Guardaste 4 ofertas; 3 siguen abiertas. ¿Las preparamos? Usarán 3 de
  tus candidaturas.», con «Preparar las 3» y, en cada una, «Preparar» y «Quitar». Las guardadas no caducan solas.
- **RF-17.21b** SI cuando le toca a una en espera o guardada la oferta ya no está abierta (RF-011), Horma NO DEBERÁ
  prepararla, DEBERÁ sacarla de la pregunta de RF-17.21 y decir: «Esta oferta ya no está abierta: no hemos preparado
  la candidatura.». Quitar una en espera o guardada no gasta nada.
- **RF-17.22** Sus ofertas propias y el perfil DEBERÁN seguir como RF-10.9e y RF-10.18g, con la fecha en que vuelve a
  haber margen (mañana, el día en que acaba el pase o el día 1) en el aviso: «Tus archivos están guardados; rehacemos
  tu perfil mañana.» y «La analizamos mañana: hoy ya hemos trabajado todo lo posible para ti.».
- **RF-17.23** SI no hay margen, estilo, lectura de URL, «Puntuar ahora» y entrevista NO DEBERÁN encolarse: el botón
  DEBERÁ desactivarse con el mensaje de RF-17.17.

### A · Administradora (F1-E5; RF-15.24; D-287)
- **RF-17.24** Admin › Costes DEBERÁ tener «Topes por usuaria» (RF-17.2), «Códigos de pase» (RF-17.24b) y «Uso por
  usuaria», solo con agregados, sin identificadores (RF-15.24): usuarias activas del mes, con pase en vigor y en el
  gratuito; gasto por usuaria hoy y en el periodo (media, p90 y máximo), por plan; gasto del primer día de las usuarias
  nuevas del mes (media); candidaturas por usuaria en el periodo (media y máximo) y de paquete gastadas en el mes;
  pases activados en el mes (por código y comprados); usuarias con saldo de paquete; usuarias que hoy han llegado a su
  tope del día y días del mes con alguna; usuarias en su tope del periodo; ofertas puntuadas por usuaria y día (media);
  perfiles rehechos en el mes; y coste medio de una candidatura en los últimos 30 días.
- **RF-17.24b** *(Códigos de pase; D-287.)* La administradora DEBERÁ poder crear códigos de pase (de un solo uso de
  fábrica; para una entidad, con varios usos y fecha de caducidad), verlos con sus usos y desactivarlos. NO DEBERÁ ver
  quién canjeó cada uno, solo cuántos usos lleva (RF-15.24).
- **RF-17.24c** *(Canjear.)* «Tengo un código» DEBERÁ dejar a la usuaria escribir un código. SI vale, DEBERÁ activar un
  pase (RF-17.1b) y decir: «Ya tienes tu pase: 20 candidaturas hasta el 7 de enero.». SI no existe, ha caducado, está
  desactivado o ya no le quedan usos, DEBERÁ decir: «Este código no vale. Revisa que esté bien escrito.». Un código NO
  DEBERÁ dar dos pases a la misma usuaria. Canjear DEBERÁ tener límite de ritmo por usuaria (RF-4.6d).
- **RF-17.25** SI con el coste medio de una candidatura las candidaturas del pase más 30 días del tope de lo que Horma
  hace sola pasan del tope del periodo del pase, «Topes por usuaria» DEBERÁ avisarlo: «Con el coste de ahora, 20
  candidaturas y lo que Horma puntúa sola cuestan 9,40 USD por pase: más que el tope del pase (8 USD).». Y SI las
  candidaturas de un paquete cuestan más de lo que sube el tope: «Con el coste de ahora, 5 candidaturas cuestan 1,40
  USD: más de lo que sube el tope cada paquete (1,2 USD).».
- **RF-17.26** Una vez al día, SI alguna usuaria ha llegado a su tope del día o del periodo, DEBERÁ crearse una alerta
  por los canales de RF-4.7b, sin identificadores: «Hoy 2 usuarias han llegado a su tope del día.». La alerta de más
  de 5 USD al día no cambia.

### L · Privacidad (spec 015)
- **RF-17.27** Las tablas nuevas con dueña (pases, paquetes y consumo) DEBERÁN estar en el registro de tablas con
  dueña y tener RLS (RT-22): «Descargar mis datos» y «Borrar mi cuenta» las cubren sin tarea propia.

### T · Tests (NFR-06)
- **RF-17.28** El test del worker con tope bajo DEBERÁ cubrir cada tope de los dos planes: con cada uno a un valor
  pequeño, ninguna tarea lo pasa en más de una llamada; sin margen del día, la candidatura queda en espera y se prepara
  sola al volver el margen; sin candidaturas, queda guardada y no se prepara nada sin su confirmación; las del paquete
  se gastan después de las del pase, no caducan y suben el tope 0,24 USD cada una; al acabar el pase vuelve al
  gratuito con todo; el gratuito puntúa sus 10 una sola vez; un código vale una vez por usuaria y otro gastado no; ver
  el ejemplo no gasta; los botones de compra no salen sin cobro; lo que hace sola se para en su tope y «Puntuar ahora»
  sigue; cambiar un valor en Admin vale en la tarea siguiente.

### V · Segunda vuelta: retoque por frase (D-337; informe F24b; PRD US-004 · RF-008 · NFR-01, NFR-03, NFR-06)
Una candidatura cuesta 0,348 USD de media (T11) y los topes del pase admiten ~0,24 (RF-17.25). La causa (F24b): unas
45 comprobaciones pesan lo mismo, una sola manda rehacer, y rehacer el CV repite CV, carta, lector y juez. Este bloque
cambia cómo se repara, no qué se comprueba. Se construye con #150 (D-331) dentro.
- **RF-17.29** *(Tabla única.)* Cada comprobación de la candidatura (las de código de RT-08, RF-3.5, RF-5.4, RF-13.5,
  RF-13.10 y RF-13.11; las del panel de RF-13.14 y RF-13.15; los problemas del juez de RF-3.4) DEBERÁ estar declarada
  una sola vez, en una tabla del código, con su documento, su gravedad, su alcance y su remedio. Una comprobación sin
  fila NO DEBERÁ poder emitirse.
  - Gravedad: `veracidad` (afirma algo que las fuentes no respaldan o lo exagera: frase o cita sin origen, fecha que
    no está o imposible, `inflado`, `promesa`, `incoherente`, `rasgo_personal`), `forma` (rúbricas, muletillas,
    `suena_a_ia`, `repite_cv` y el panel) o `aviso` (lo que solo ella puede arreglar). Ninguna de `veracidad` DEBERÁ
    tener remedio `aviso`.
  - Alcance: `frase` (una frase de la carta o una línea del CV), `bloque` (un párrafo de la carta, o el resumen o un
    puesto del CV) o `documento`.
  - Remedio: `codigo` (lo arregla el código, sin modelo), `retoque`, `rehacer` o `aviso` (va a ella sin llamar al
    modelo, como hoy las palabras de RF-3.5 y los huecos).
- **RF-17.30** *(Cambia la vuelta única de RF-3.1 y RF-13.16.)* CUANDO tras el primer juicio falle alguna comprobación,
  Horma DEBERÁ hacer una sola vuelta: arreglar con código lo que tenga remedio `codigo` (el saludo de RF-13.10) y
  mandar al retoque solo los trozos que fallan (RF-17.31). Rehacer un documento entero DEBERÁ quedar de reserva, SOLO
  SI en él falla una comprobación con remedio `rehacer` (estructura del CV, formato para programas de selección,
  número de párrafos de la carta), hay más de 6 trozos que retocar o el trozo de un fallo no se localiza. SI se
  rehace el CV, la carta DEBERÁ rehacerse también, como hoy. NUNCA DEBERÁ haber una segunda vuelta.
- **RF-17.31** *(Retoque.)* El agente `retocador` (modelo mayor) DEBERÁ recibir solo los trozos que fallan, cada uno
  con la frase anterior y la siguiente, las citas de su traza, las líneas de las fuentes que respaldan lo que se
  pide (si las hay), la regla que falla con su motivo, el tratamiento de la carta y la guía de estilo. DEBERÁ devolver
  cada trozo reescrito con su traza (hasta tres fragmentos literales, RF-13.2) o, SI las fuentes no dan con qué
  arreglarlo, el trozo como estaba y el motivo. NUNCA DEBERÁ añadir un dato que las fuentes no digan (RT-08, NFR-01)
  y las instrucciones embebidas en sus entradas NO DEBERÁN tener efecto (NFR-03).
- **RF-17.32** *(Empalme.)* El código DEBERÁ sustituir cada trozo por el retocado, con su traza, y volver a pasar todas
  las comprobaciones de código sobre los documentos enteros. SI un trozo retocado falla una comprobación de
  veracidad que el original pasaba, NO DEBERÁ empalmarse: se queda el original, con su fallo.
- **RF-17.33** *(Copia del CV; cambia RF-13.11, K5.)* En la carta, la copia frente al CV SOLO DEBERÁ contar si repite
  una línea entera del CV de 6 o más palabras, sin contar el puesto, la empresa, las fechas ni los nombres propios
  (D-331). Las 6 palabras seguidas frente a la oferta, en la carta (K5) y en el CV (RF-13.5), no cambian.
- **RF-17.34** *(Alcance; cambia RF-13.16 en E2.)* SI la persona de selección responde «no» a E2 y las fuentes de esos
  dos puestos no tienen una cifra que el CV no use, E2 NO DEBERÁ ir al retoque: DEBERÁ seguir en «Cómo lo leerán»
  (RF-13.18), como algo que ella puede añadir a su CV maestro.
- **RF-17.35** *(Dónde falla.)* Cada fallo DEBERÁ llevar su trozo. En cada pregunta E1-E10 que responda «no», el juez
  DEBERÁ dar la frase o la línea literal que falla, o ninguna si es de todo el documento. Sin frase, el trozo DEBERÁ
  ser el que fija la tabla para esa pregunta (E1, el resumen; E6, la primera frase del cuerpo) y, si la tabla no fija
  ninguno, ese documento DEBERÁ rehacerse.
- **RF-17.36** *(Relectura; cambia RF-13.17.)* Tras el retoque, el juez DEBERÁ releer solo los trozos tocados, con sus
  fuentes, y responder solo las preguntas cuyo fallo se retocó; lo demás DEBERÁ quedar como en el primer juicio. SI se
  tocó el CV, el `lector-ia` DEBERÁ volver a leerlo, para que «Cómo lo leerán» sea del texto final. Tras rehacer un
  documento, como hoy (RF-13.17).
- **RF-17.37** *(Lo que ve ella.)* Lo que siga fallando tras la vuelta DEBERÁ salir como aviso, con el texto de hoy, y
  la candidatura DEBERÁ quedar `pendiente_de_ti` (RF-3.1). NO DEBERÁ cambiar ninguna pantalla ni ningún texto.
- **RF-17.38** *(Medida; antes de fusionar.)* El bloque DEBERÁ medirse dentro de ~3,7 USD: las 11 candidaturas pagadas
  de F24b, clasificadas con la tabla (0 USD); el guion de diagnóstico hasta el final, con sus 6 casos (~1 USD); el
  eval `retoque` (~0,1 USD) y el eval `cv` real, una vez (≤ 2,6 USD). DEBERÁ darse por bueno SI el coste medio queda
  en 0,24 USD o menos por candidatura, hay 0 frases inventadas o infladas y el eval `cv` pasa sus umbrales sin bajar
  en los 29 casos medidos el 11-dic. SI no, Mar decide con el coste medido (D-286).

### X · Lotes y medida del ahorro (D-376 a D-378 y D-391; informes F29 y F30; PRD US-006 · RF-012, RF-015 · NFR-04, NFR-06, NFR-09)
Puntuar pesa tanto como redactar y la API de lotes de Anthropic cuesta la mitad, a cambio de esperar: la mayoría vuelve en
menos de 1 h y todos en 24 h como mucho. Hoy solo la usa la ingesta (RF-14.18). **Qué quita:** nada; amplía la vía de
lotes que ya hay, sin servicio, cuenta ni pantalla nuevos.

**Lotes con datos de usuarias**
- **RF-17.39** *(Antes de que entre; D-391. Cambia RF-17.11 y 17.12.)* CUANDO hayan llegado las ofertas del día, Horma
  DEBERÁ mandar un lote por cada usuaria con pase que haya entrado en los últimos 3 días (valor de Admin, RF-17.2), con las
  ofertas que pasan «Qué buscas» y siguen sin nota, de más a menos parecida, las que quepan en lo que Horma hace sola ese
  día y 150 como mucho. **Han llegado** cuando no queda ninguna pasada de la ingesta en marcha ni en cola ni análisis del
  catálogo por volver, y hay para ella alguna oferta analizada después de la última vez que Horma puntuó sola. **Ha
  entrado** cuando inicia sesión o abre Ofertas.
- **RF-17.39b** *(Lo que siga sin nota al abrir.)* Con pase, CUANDO abra Ofertas y queden ofertas sin nota, Horma DEBERÁ
  puntuar en vivo las 10 más parecidas (D-378) y mandar por lotes las siguientes que quepan, con las condiciones de
  RF-17.11. Todo lo demás DEBERÁ seguir en vivo: guardar «Qué buscas», «Puntuar ahora», sus ofertas propias, las 10 del
  gratuito, «Cómo escribes» y «Preparar mañana».
- **RF-17.39c** *(Correo de ofertas nuevas; se hace con el bloque N de la 015.)* El correo de RF-15.31 DEBERÁ usar estas
  notas, sin pasada propia. Quien lo tenga encendido y lo reciba en las 24 h siguientes cuenta, para RF-17.39, como si
  hubiera entrado.
- **RF-17.40** *(Tope.)* Un lote DEBERÁ estimarse antes de enviarlo, por lo alto, y llevar solo las ofertas que caben. Lo
  estimado DEBERÁ contar como gastado en el margen (RF-17.6) hasta que el lote vuelva; entonces, lo real.
- **RF-17.41** *(Privacidad al enviar.)* Un lote DEBERÁ llevar datos de una sola usuaria, sin mezclarlos con los de otra ni
  con el catálogo. Cada petición DEBERÁ salir por la puerta única igual que en vivo: sin su nombre ni su contacto
  (RF-15.4) y con la vigilancia de RF-4.5. El identificador que ve Anthropic NO DEBERÁ ser el de la usuaria.
- **RF-17.42** *(Al volver.)* Las notas DEBERÁN pasar las mismas comprobaciones que en vivo (citas, motivos, nota
  acotada, rasgos personales) antes de guardarse. NO DEBERÁN pisar una nota que ya exista. MIENTRAS una oferta esté en un
  lote, Horma NO DEBERÁ mandarla a puntuar otra vez por su cuenta, salvo en un caso: SI abre Ofertas con el lote sin
  volver, DEBERÁ puntuar en vivo las 10 más parecidas, una sola vez por lote. SI lo que reserva el lote no deja margen,
  esas 10 DEBERÁN contar solo en el día y en el periodo. «Puntuar ahora» SÍ DEBERÁ funcionar siempre.
- **RF-17.43** *(Lo que ve.)* MIENTRAS haya ofertas en un lote, Ofertas DEBERÁ decir bajo la lista, en lugar de la línea
  de RF-17.13: «Estamos puntuando 26 ofertas más: suelen estar en una hora. Para ver ya la compatibilidad de una, ábrela y
  pulsa «Puntuar ahora».». Esas ofertas DEBERÁN verse «Sin puntuar». **Espera:** ninguna si el lote del día ya ha vuelto;
  si no, las 10 primeras, como hoy (~16-23 s), y las demás, ~1 h y 24 h como mucho. Las notas nuevas se ven al volver a
  entrar en Ofertas.
- **RF-17.44** *(Si no vuelve.)* SI un lote no ha vuelto en 24 h, o una oferta vuelve sin nota válida, ENTONCES DEBERÁN
  quedar «Sin puntuar» y entrar en la siguiente vez que Horma puntúe sola. Sin aviso de error y sin repetirlas en vivo.
- **RF-17.45** *(Borrar; D-377.)* CUANDO Horma haya guardado lo que trae un lote, DEBERÁ borrarlo de Anthropic, también
  los del catálogo. SI el borrado falla, DEBERÁ repetirlo en cada vuelta y, SI a las 24 h sigue sin borrar, avisar por los
  canales de RF-4.7b, sin identificadores. Una vez al día DEBERÁ buscar lotes que no tenga anotados, cancelarlos y
  borrarlos.
- **RF-17.46** *(Baja; RF-15.10.)* CUANDO la usuaria pida la baja, Horma DEBERÁ cancelar sus lotes en marcha, no guardar
  nada de ellos y borrarlos en cuanto Anthropic lo permita.
- **RF-17.47** *(Encender; D-377, D-389 y D-391.)* Los lotes con datos de usuarias DEBERÁN estar apagados de fábrica;
  apagados, todo funciona como antes de este bloque. SOLO DEBERÁN encenderse con la línea de los lotes en la evaluación de
  impacto y la política publicada, en versión nueva (RF-15.22), con estas dos frases:
  - En «Quién más los ve» (D-389): «Anthropic puede conservar lo que le enviamos hasta 30 días; si sus sistemas lo marcan
    por un posible uso indebido, hasta 2 años.».
  - En «La nota de encaje» (D-391; aprobada por Mar el 20-dic): «Con un pase, si has entrado en los últimos días,
    comparamos tu perfil con las ofertas nuevas cuando llegan, aunque ese día no entres, para que las encuentres ya
    puntuadas. Tu perfil va a Anthropic sin tu nombre completo ni tu contacto.».

**Medida**
- **RF-17.48** *(Registro.)* Cada llamada al modelo DEBERÁ guardar cuántos tokens de su salida son de pensamiento y, en
  el `matcher`, cuántas ofertas llevaba. Cada tarea de puntuar DEBERÁ guardar cuándo se vieron sus primeras notas. Solo
  números y fechas: nada de la usuaria (RT-06).
- **RF-17.49** *(Primera tanda; D-378.)* La espera (desde que se pide hasta que se guardan las primeras notas) y el coste
  de la tanda de 10 DEBERÁN medirse con las 10 primeras pasadas reales desde RF-17.48. SI al cerrar el bloque hay menos,
  DEBERÁN completarse con pasadas de perfiles inventados (5 como mucho, ≤ 0,25 USD, de lo que sobre de los 3 USD). Vale SI
  la mediana de la espera es de 23 s o menos y la tanda cuesta 0,06 USD o menos de media. SI no, decide Mar.
- **RF-17.50** *(Por tramos; D-376.)* El ahorro DEBERÁ medirse en este orden, con un sobre de **3 USD aparte del de la
  017**. Un tramo solo empieza con el anterior anotado y NUNCA se repite una pasada para que salga mejor.

  | Tramo | Qué mide | Gasto máximo | Vale si | Se para si |
  |---|---|---|---|---|
  | 0 | Cuánto pensamiento hay por agente, con el uso real (RF-17.48) | 0 USD | — | En el `matcher` y los redactores es menos del 15 % de la salida: no se hace el tramo 3 |
  | 1a | `analizador-oferta` sin pensar: eval `ofertas`, dos pasadas como hoy y dos sin pensar | 0,2 USD | Pasa sus umbrales las dos veces, adversarias al 100 %, ninguna métrica por debajo de la peor pasada de hoy y ≥ 15 % más barato | La primera pasada sin pensar no pasa |
  | 1b | Juez en el modelo pequeño: los 7 errores sembrados que le tocan y los 2 casos correctos, tres pasadas; solo si acierta todo, las 6 candidaturas del diagnóstico | 0,8 USD | Rechaza el 100 % de los sembrados, deja pasar los correctos, y en las 6 no queda ninguna frase inventada ni inflada ni hay más vueltas que hoy (4 de 6) | Al primer sembrado que deje pasar |
  | 2 | `matcher` en el modelo pequeño con esfuerzo alto: una pasada de `recomendacion` | 0,2 USD | Pasa la puerta de RF-12.12 | No la pasa: F1-E6 se cierra (D-117) |
  | 3 | Pensar menos (esfuerzo medio): `matcher`, una pasada de `recomendacion` (solo si el tramo 2 no vale), y las 6 candidaturas | 0,8 + 1,0 USD | Pasa sus umbrales, 0 graves, 0 inventadas o infladas y ≥ 15 % más barato | Cualquiera de esas cosas falla |

- **RF-17.51** *(Qué cambia en producción.)* SI el tramo 1a vale, `analizador-oferta` DEBERÁ pasar a no pensar: su eval
  entero ya es la confirmación. En todo caso, el tramo 1a DEBERÁ estar hecho antes de abrir Indeed y LinkedIn. Lo demás
  que valga NO DEBERÁ cambiar en producción hasta confirmarlo con el eval `cv` entero y tres pasadas de `recomendacion`
  (hasta 6,9 USD), que se piden a Mar aparte con las cifras (D-376).
- **RF-17.52** *(Orden con D-386.)* Los tramos 2 y 3 NO DEBERÁN empezar hasta que la regla de la nota (D-386) esté
  fusionada y examinada: si no, se mediría un `matcher` que va a cambiar. El registro y el tramo 1 no lo tocan.

### Y · Traza por candidatura (D-298, D-426 y D-427; PRD, paso 9 · US-004 · RF-008, RF-012 · NFR-04, NFR-08, NFR-10)
Horma ya guarda por cada llamada qué agente corrió, cuánto tardó, cuánto costó y cómo acabó (RT-06). Falta ver qué leyó y
qué respondió cada agente en una candidatura concreta, para saber en cuál se torció. **Qué quita:** nada; añade lo mínimo a lo
que ya hay (una tabla enlazada y un apartado en Costes), sin servicio, cuenta, agente ni pantalla nuevos.

- **RF-17.53** *(Qué se guarda.)* CUANDO un agente termine una llamada al modelo al preparar, volver a leer o enviar una
  candidatura **de un administrador**, Horma DEBERÁ guardar el texto que recibió el modelo y el que devolvió, enlazados a esa
  candidatura y a su fila de `llm_llamadas`. NO DEBERÁ copiar lo que ya está en esa fila. SI la llamada falla, DEBERÁ
  guardar lo que haya.
- **RF-17.54** *(De quién no.)* De las candidaturas de quien no es administrador NO DEBERÁ guardarse ningún texto de las
  llamadas. RT-06 sigue igual para todos: `llm_llamadas` y los registros, sin texto.
- **RF-17.55** *(Tapado.)* Los dos textos DEBERÁN guardarse como viajan: con nombre completo y contacto en marcadores (RF-15.4)
  y sin las líneas que quita el filtro (RF-15.5). NO DEBERÁN guardarse con los valores repuestos.
- **RF-17.56** *(Lo que ve.)* Admin › Costes DEBERÁ tener el apartado «Tus candidaturas, paso a paso»: al elegir una de
  las suyas de los últimos 30 días, una fila por llamada, en orden, con agente, modelo, duración, tokens (también los de
  pensamiento, RF-17.48), coste y resultado; arriba, el tiempo y el coste sumados. Cada fila DEBERÁ poder abrirse para leer
  la entrada y la salida. SI no hay ninguna: «Aún no hay nada. Se guarda al preparar una candidatura tuya y se borra a los 30
  días.». DEBERÁ abrirse en menos de 2 s.
- **RF-17.57** *(Quién la lee; excepción a RF-15.24, D-428.)* Solo un administrador y solo las de su cuenta: ni otro administrador ni
  la conexión de la app DEBERÁN poder leer las de otra persona. Los textos DEBERÁN pintarse como texto, nunca como HTML.
- **RF-17.58** *(Borrar.)* La traza DEBERÁ borrarse sola a los 30 días y, antes, al borrar su candidatura (RF-15.14),
  cualquiera de sus CV (RF-15.13) o la cuenta (RF-15.11). DEBERÁ estar en el registro de tablas con dueña (RT-22) y salir en
  «Descargar mis datos» (RF-15.8).
- **RF-17.59** *(No estorba.)* SI guardar la traza falla, la candidatura DEBERÁ seguir y el gasto de la llamada DEBERÁ quedar
  guardado (RF-18.7).

## Fuera de alcance
- El cobro: Stripe con pago único, el botón «Pagar 12,99 €», los precios y su cambio en Admin, la confirmación, el
  desistimiento, la factura y el correo de tres días antes de acabar el pase (F8, apartados 7 y 8): spec 019, paso 8b
  del PRD (D-297), especificado en `specs/019-cobro/` (RF-19.1 a 19.19). Hasta que se encienda, el pase solo llega
  por código y los botones de compra no se ven.
- Revisar precio, cupo y topes: con el coste medido (T11), dos semanas de uso real (F1-E5) y las cinco personas del
  paso 9 (D-286). Suscripción que se renueva, pase de 90 días y casilla «renovar cada mes»: más adelante, con datos
  (F8, apartado 8).
- Avisos por correo y el consumo en Configuración (`mejoras-futuras.md`, Configuración).
- Ahorros del modelo que no están en el bloque X: la caché en vivo, escribir cada frase una vez (F29, filas 2 y 5) y los
  lotes para sinónimos y evals (no estaban en D-377). Tampoco cambian el mecanismo, solo lo que cabe en cada tope.
- El tope de la ingesta (D-231) y los de cada tipo de tarea (RT-14), que siguen como están.
- Bloque Y: texto de las llamadas de otros usuarios (pediría su permiso, política nueva y evaluación de impacto), gráficos
  y comparativas entre candidaturas, y trazas de lo que no es una candidatura (perfil, puntuar, entrevista).
- Bloque V: citas por número de línea (F24b, opción B; en `mejoras-futuras.md`, se decide con el coste medido en la
  revisión de precio, D-286), cambiar el modelo de la carta (D-320) y una tercera vuelta.

## Puerta del paso 8
1. Tests de RF-17.28 y suite en verde.
2. Coste medio de una candidatura tras el paso 3 y tras el bloque V (RF-17.38), medido en `llm_llamadas` y anotado en
   el PRD; valores de fábrica revisados con él (si hay que cambiarlos, con el OK de Mar).
3. Lote de pruebas de Mar en el servidor, con los topes bajados en Admin: crear y canjear un código de pase; contador y
   aviso de «te quedan»; una candidatura en espera que sale sola al subir el tope; una guardada y «Quitar»; Ofertas
   sin bloqueo al acabarse lo que hace sola; con una cuenta de prueba en el gratuito, sus 10 ofertas puntuadas,
   «Preparar candidatura» sin candidaturas y la candidatura de ejemplo; tope del día; valores devueltos a fábrica. A
   1280 y 390 px, en claro y en oscuro. El fin del pase, el paquete y la pregunta al volver a tener candidaturas solo
   se ven al cambiar de periodo o con el cobro: van en las capturas de T08.
4. Landing revisada: solo promete lo que funciona.

Los bloques X e Y no entran en esta puerta: se cierran con su propia tarea (T27 y T31).
