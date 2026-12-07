---
type: spec
title: gasto por usuaria — Spec funcional
description: Requisitos en notación EARS de la spec 017 (paso 8 del PRD). Topes por plan (candidaturas al mes, USD al día, USD al mes y lo que Horma puntúa sola) que la administradora cambia en Admin sin código, un solo cálculo del margen, contador de candidaturas del mes, avisos al 80 % y al llegar, candidatura sin margen en espera hasta mañana o guardada con pregunta el día 1 (con el hueco de «Añadir 5 candidaturas», oculto hasta F8), puntuar sola al abrir Ofertas con tope propio (sustituye a RF-8.5) y uso agregado para la administradora. Valores provisionales hasta F8. Firmada el 7-dic (D-273, D-274 y D-277).
tags: [spec, gasto, topes, planes, avisos]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../008-portada-ofertas/spec.md, ../010-simplificacion/spec.md, ../015-privacidad-cuenta/spec.md, ../018-despliegue/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# gasto por usuaria — Especificación

**PRD:** paso 8 · US-006 · RF-015 · NFR-06, NFR-09, NFR-10. Sustituye a RF-8.5 (spec 008) y RF-10.9d; amplía
RF-10.9, 10.9b, 10.9c, 10.9e, 10.6d y 10.18g (spec 010) y RF-18.10 (spec 018). Decisiones: F1-E1 a E5 y E13 a E15,
F14, F17 (apartado 5), F19, D-221, D-231, D-262, D-273, D-274 y D-277 ([clarifications.md](./clarifications.md)).

## Contexto
Hoy Horma gasta como mucho 1 USD al día por usuaria en todo lo que hace para ella (RF-10.9), sin tope mensual: el peor
caso son 30 USD al mes. La usuaria no ve cuánto le queda; solo un aviso cuando ya no queda nada en el día. Esta spec
añade el tope del mes y lo traduce a la unidad que ella entiende, candidaturas del mes, con aviso antes de llegar y
fecha de vuelta. Lo que Horma hace sola (puntuar el catálogo) tiene su propio tope, para que nunca se coma lo que ella
pide. Los valores son provisionales y se cambian en Admin sin código: los definitivos llegan con el estudio de precio
(F8) y con dos semanas de uso real (F1-E5).

## Requisitos (EARS)

### P · Planes y valores (topes por plan)
- **RF-17.1** Cada usuaria DEBERÁ tener un plan. Cada plan DEBERÁ tener cuatro valores, cada uno con su valor de
  fábrica: candidaturas al mes, tope del día (USD), tope del mes (USD) y tope del día de lo que Horma hace sola (USD).
  Al empezar hay un solo plan, «base», para todas.
- **RF-17.2** La administradora DEBERÁ poder cambiar cada valor en Admin › Costes, bloque «Topes por usuaria», y
  volver al de fábrica, sin código ni reinicio. El cambio DEBERÁ valer al momento, también para el mes en curso.
- **RF-17.3** *(Sustituye a RF-10.9d.)* Valores de fábrica, provisionales hasta F8 (D-273): 30 candidaturas al mes;
  2 USD al día (era 1, RF-10.9); 10 USD al mes (F1-E1); 0,10 USD al día para lo que Horma hace sola.
- **RF-17.4** El mes DEBERÁ ser el natural, en hora de Madrid, y el día, el natural (RF-10.9). Lo no usado NO DEBERÁ
  pasar al mes siguiente (F1-E14).

### M · Margen: un solo cálculo (RF-10.9b, RF-18.10)
- **RF-17.5** El gasto del día y del mes de una usuaria DEBERÁ sumar todo lo que Horma hace para ella, como RF-10.9:
  perfil, puntuar, ofertas propias y las de sus alertas, candidaturas, estilo, lectura de URL, entrevista y envío. La
  ingesta del catálogo NO DEBERÁ contar (D-231).
- **RF-17.6** El margen DEBERÁ calcularse en un solo sitio y comprobarse al encolar y al empezar cada tarea. Es el
  menor de: lo que queda del día, lo que queda del mes y, en lo que Horma hace sola, lo que queda de su tope del día.
  Cada tarea DEBERÁ tomar como tope ese margen, sin pasar del tope de su tipo (RT-14).
- **RF-17.7** En una candidatura, el margen DEBERÁ exigir además que le queden candidaturas del mes, contando las que
  se están preparando.
- **RF-17.8** Con varios `worker`, ningún tope DEBERÁ pasarse en más de una llamada al modelo (RF-18.10).

### C · Contador de candidaturas (F1-E4)
- **RF-17.9** Una candidatura DEBERÁ contar una sola vez, la primera vez que queda preparada (lista o pendiente de
  ella). NO DEBERÁN contar las que acaban en error, los reintentos internos ni «Volver a preparar».
- **RF-17.10** Borrar una candidatura NO DEBERÁ devolver la que gastó.

### S · Lo que Horma hace sola (sustituye a RF-8.5; F1-E13, D-274)
- **RF-17.11** Horma DEBERÁ seguir puntuando sin botón como en RF-8.5: CUANDO la usuaria abra Ofertas, SI hay ofertas
  sin compatibilidad que pasan «Qué buscas», no hay una puntuación en marcha y la última empezó hace más de 1 h; y
  CUANDO guarde «Qué buscas», sin esperar. Las descartadas NO DEBERÁN puntuarse (RF-8.5d).
- **RF-17.12** Lo que se puntúa al abrir Ofertas es lo que Horma hace sola: DEBERÁ gastar también de su tope propio del
  día, de más a menos parecida al perfil (RF-8.4d). Lo que se puntúa al guardar «Qué buscas», «Puntuar ahora» y sus
  ofertas propias lo pide ella: NO DEBERÁ gastar de ese tope.
- **RF-17.13** CUANDO se acabe el tope de lo que hace sola, Horma NO DEBERÁ enseñar un mensaje de bloqueo. Las ofertas
  que falten DEBERÁN verse «Sin puntuar», con «Puntuar ahora» en su detalle, y Ofertas DEBERÁ decir bajo la lista:
  «Mañana puntuamos más ofertas. Para ver ya la compatibilidad de una, ábrela y pulsa «Puntuar ahora».».

### U · Lo que ve la usuaria (RF-015; F1-E2, E3)
- **RF-17.14** La usuaria DEBERÁ ver su uso en candidaturas, nunca en dinero. Arriba en Candidaturas: «Candidaturas
  de diciembre: 12 de 30. Se renuevan el 1 de enero.» y, debajo: «Solo cuentan las candidaturas que preparamos.
  Puntuar ofertas, tu perfil y tu entrevista no las gastan.».
- **RF-17.15** CUANDO le queden el 20 % o menos, el contador y el detalle de la oferta, junto a «Preparar
  candidatura», DEBERÁN decir: «Te quedan 6 candidaturas este mes. Se renuevan el 1 de enero.».
- **RF-17.16** CUANDO no le queden, DEBERÁN decir: «Has usado tus 30 candidaturas de diciembre. Vuelves a tener 30
  el 1 de enero. Todo lo que has hecho sigue aquí.», y «Preparar candidatura» DEBERÁ pasar a «Guardar para enero»
  (RF-17.21). El aviso DEBERÁ dejar el primer sitio para «Añadir 5 candidaturas», que NO DEBERÁ verse MIENTRAS F8 no
  fije su precio y Horma no cobre; entonces DEBERÁ salir el primero, antes de «Guardar para enero» (D-277).
- **RF-17.17** *(Amplía RF-10.9c.)* SI no queda margen del día, Horma DEBERÁ decir: «Hoy ya hemos trabajado todo lo
  posible para ti. Mañana seguimos.» y, junto a «Preparar candidatura», que pasa a «Preparar mañana»: «Hoy ya hemos
  trabajado todo lo posible para ti. Si la pides ahora, la preparamos mañana.» (RF-17.20). SI no queda margen del mes,
  DEBERÁ decir: «Este mes ya hemos trabajado todo lo posible para ti. Seguimos el 1 de enero. Todo lo que has hecho
  sigue aquí.», y la candidatura DEBERÁ tratarse como sin candidaturas: «Guardar para enero» (RF-17.21).
- **RF-17.18** *(Corrige L2 y L3; cambia RF-10.6d.)* Esos mensajes DEBERÁN verse en Ofertas, Candidaturas y Perfil en
  cuanto valgan, aunque no haya ofertas por puntuar. «Puntuar ahora» DEBERÁ estar desactivado, con su mensaje, desde
  que se abre la oferta.
- **RF-17.19** Ninguna pantalla de la usuaria DEBERÁ decir «presupuesto», «gasto», «USD» ni un importe, y su API NO
  DEBERÁ devolver importes.

### E · Sin margen (F1-E3, F19, D-277; amplía RF-10.9e y RF-10.18g)
- **RF-17.20** *(Sin margen del día.)* CUANDO pulse «Preparar mañana», la candidatura DEBERÁ quedar «En espera» con
  «En espera. La preparamos mañana.» y «Quitar de la espera». Horma DEBERÁ prepararla sola en cuanto vuelva a haber
  margen (al día siguiente, o antes si la administradora sube el tope), por orden de llegada. SI al llegar su turno
  ha empezado un mes nuevo, NO DEBERÁ prepararla sola: pasa a guardada (RF-17.21), para no gastar el mes nuevo sin
  que ella lo diga.
- **RF-17.21** *(Sin candidaturas o sin margen del mes.)* CUANDO pulse «Guardar para enero», la oferta DEBERÁ quedar
  guardada, con «Guardada para enero. El día 1 te preguntamos antes de prepararla: no usamos ninguna candidatura sin
  que tú lo digas.» y «Quitar». Horma NUNCA DEBERÁ preparar sola una guardada. CUANDO empiece el mes, arriba en
  Candidaturas DEBERÁ decir: «Guardaste 4 ofertas en diciembre; 3 siguen abiertas. ¿Las preparamos? Usarán 3 de tus
  30 candidaturas de enero.», con «Preparar las 3» y, en cada una, «Preparar» y «Quitar». Las guardadas no caducan
  solas.
- **RF-17.21b** SI cuando le toca a una en espera o guardada la oferta ya no está abierta (RF-011), Horma NO DEBERÁ
  prepararla, DEBERÁ sacarla de la pregunta del día 1 y decir: «Esta oferta ya no está abierta: no hemos preparado la
  candidatura.». Quitar una en espera o guardada no gasta nada.
- **RF-17.22** Sus ofertas propias y el perfil DEBERÁN seguir como RF-10.9e y RF-10.18g, con la fecha en el aviso:
  «Tus archivos están guardados; rehacemos tu perfil mañana.» (o «el 1 de enero») y «La analizamos mañana: hoy ya
  hemos trabajado todo lo posible para ti.» (o «el 1 de enero: este mes…»).
- **RF-17.23** SI no hay margen, estilo, lectura de URL, «Puntuar ahora» y entrevista NO DEBERÁN encolarse: el botón
  DEBERÁ desactivarse con el mensaje de RF-17.17.

### A · Administradora (F1-E5; RF-15.24)
- **RF-17.24** Admin › Costes DEBERÁ tener «Topes por usuaria» (RF-17.2) y «Uso por usuaria», solo con agregados, sin
  identificadores (RF-15.24): usuarias activas del mes; gasto por usuaria hoy y en el mes (media, p90 y máximo); gasto
  del primer día de las usuarias nuevas del mes (media); candidaturas por usuaria en el mes (media y máximo); usuarias
  que hoy han llegado a su tope del día y días del mes con alguna; usuarias en su tope del mes; ofertas puntuadas por
  usuaria y día (media); perfiles rehechos en el mes; y coste medio de una candidatura en los últimos 30 días.
- **RF-17.25** SI con el coste medio de una candidatura, las candidaturas del mes más 30 días del tope de lo que Horma
  hace sola pasan del tope del mes, «Topes por usuaria» DEBERÁ avisarlo: «Con el coste de ahora, 30 candidaturas y lo
  que Horma puntúa sola cuestan 11,40 USD al mes: más que el tope del mes (10 USD).».
- **RF-17.26** Una vez al día, SI alguna usuaria ha llegado a su tope del día o del mes, DEBERÁ crearse una alerta por
  los canales de RF-4.7b, sin identificadores: «Hoy 2 usuarias han llegado a su tope del día.». La alerta de más de 5
  USD al día no cambia.

### L · Privacidad (spec 015)
- **RF-17.27** Las tablas nuevas con dueña DEBERÁN estar en el registro de tablas con dueña y tener RLS (RT-22):
  «Descargar mis datos» y «Borrar mi cuenta» las cubren sin tarea propia.

### T · Tests (NFR-06)
- **RF-17.28** El test del worker con tope bajo DEBERÁ cubrir cada tope: con cada uno a un valor pequeño, ninguna tarea
  lo pasa en más de una llamada; sin margen del día, la candidatura queda en espera y se prepara sola al volver el margen;
  sin candidaturas del mes, queda guardada y el día 1 no se prepara nada sin su confirmación; «Añadir 5 candidaturas»
  no sale sin precio; lo que hace sola se para en su tope y «Puntuar ahora» sigue; cambiar un valor en Admin vale en la
  tarea siguiente.

## Fuera de alcance
- Precio, planes de pago, plan gratuito, cobro y asignar un plan a una usuaria (F8, F1-E15, F7-D9). Comprar el
  paquete de 5 candidaturas: aquí solo queda su hueco, oculto; su precio es parte de F8 y comprarlo pide el cobro y un
  sí expreso cada vez (art. 60 bis de la ley de consumo, a confirmar con la asesoría; F19, apartado 3).
- Los valores definitivos: con F8 y dos semanas de uso real (F1-E5), tras el paso 9.
- Avisos por correo y el consumo en Configuración (`mejoras-futuras.md`, Configuración).
- Ahorros del modelo (`matcher` en el modelo pequeño, F1-E6; caché; lotes): no cambian el mecanismo, solo lo que cabe
  en cada tope.
- El tope de la ingesta (D-231) y los de cada tipo de tarea (RT-14), que siguen como están.

## Puerta del paso 8
1. Tests de RF-17.28 y suite en verde.
2. Coste medio de una candidatura tras el paso 3, medido en `llm_llamadas` y anotado en el PRD; valores de fábrica
   revisados con él (si hay que cambiarlos, con el OK de Mar).
3. Lote de pruebas de Mar en el servidor, con los topes bajados en Admin: contador y aviso de «te quedan», una
   candidatura en espera que sale sola al subir el tope, una guardada y «Quitar» (la pregunta del día 1 solo se ve al
   cambiar de mes: va en las capturas de T08), Ofertas sin bloqueo al acabarse lo que hace sola, tope del día y
   valores devueltos a fábrica. A 1280 y 390 px, en claro y en oscuro.
4. Landing revisada: solo promete lo que funciona.
